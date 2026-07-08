"""Stage 4 — export elements as glTF (.glb), OBJ, JSON sidecar and
optionally IFC4 via ifcopenshell.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path

import numpy as np
import trimesh

from .types import Element

log = logging.getLogger(__name__)

_COLORS = {
    "wall": [200, 60, 140, 255],
    "floor": [40, 60, 170, 255],
    "ceiling": [230, 200, 60, 255],
    "roof": [170, 90, 40, 255],
}


def elements_to_scene(elements: list[Element]) -> trimesh.Scene:
    scene = trimesh.Scene()
    counts: dict[str, int] = {}
    for e in elements:
        counts[e.kind] = counts.get(e.kind, 0) + 1
        m = trimesh.Trimesh(vertices=e.mesh_vertices, faces=e.mesh_faces,
                            process=False)
        m.visual.face_colors = _COLORS.get(e.kind, [128, 128, 128, 255])
        scene.add_geometry(m, node_name=f"{e.kind}_{counts[e.kind]}",
                           geom_name=f"{e.kind}_{counts[e.kind]}")
    return scene


def export_mesh(elements: list[Element], out_base: Path,
                formats: tuple[str, ...] = ("glb", "obj")) -> list[Path]:
    out_base.parent.mkdir(parents=True, exist_ok=True)
    scene = elements_to_scene(elements)
    written = []
    for fmt in formats:
        p = out_base.with_suffix("." + fmt)
        scene.export(str(p))
        written.append(p)
        log.info("Wrote %s", p)
    return written


def export_sidecar(elements: list[Element], out_base: Path) -> Path:
    data = []
    for i, e in enumerate(elements):
        data.append({
            "id": i,
            "type": e.kind,
            "area_m2": round(e.area, 3),
            "plane": None if e.plane is None else [round(x, 6) for x in e.plane],
            "polygon3d": None if e.polygon3d is None
            else np.round(e.polygon3d, 4).tolist(),
            "openings": e.openings,
            "meta": e.meta,
        })
    p = out_base.with_suffix(".elements.json")
    p.write_text(json.dumps(data, indent=1))
    log.info("Wrote %s", p)
    return p


def export_ifc(elements: list[Element], out_base: Path) -> Path:
    """Minimal IFC4 export: IfcProject/Site/Building/Storey with IfcWall /
    IfcSlab / IfcRoof carrying triangulated geometry."""
    import ifcopenshell
    import ifcopenshell.api.root
    import ifcopenshell.api.unit
    import ifcopenshell.api.context
    import ifcopenshell.api.aggregate
    import ifcopenshell.api.geometry
    import ifcopenshell.api.spatial
    import ifcopenshell.api.project

    model = ifcopenshell.api.project.create_file(version="IFC4")
    project = ifcopenshell.api.root.create_entity(model, ifc_class="IfcProject",
                                                  name="scan2mesh")
    ifcopenshell.api.unit.assign_unit(model)
    ctx = ifcopenshell.api.context.add_context(model, context_type="Model")
    body = ifcopenshell.api.context.add_context(
        model, context_type="Model", context_identifier="Body",
        target_view="MODEL_VIEW", parent=ctx)

    site = ifcopenshell.api.root.create_entity(model, ifc_class="IfcSite",
                                               name="Site")
    building = ifcopenshell.api.root.create_entity(model, ifc_class="IfcBuilding",
                                                   name="Building")
    storey = ifcopenshell.api.root.create_entity(
        model, ifc_class="IfcBuildingStorey", name="Floor 0")
    ifcopenshell.api.aggregate.assign_object(model, relating_object=project,
                                             products=[site])
    ifcopenshell.api.aggregate.assign_object(model, relating_object=site,
                                             products=[building])
    ifcopenshell.api.aggregate.assign_object(model, relating_object=building,
                                             products=[storey])

    kind_to_class = {"wall": "IfcWall", "floor": "IfcSlab",
                     "ceiling": "IfcSlab", "roof": "IfcRoof"}
    counts: dict[str, int] = {}
    for e in elements:
        counts[e.kind] = counts.get(e.kind, 0) + 1
        ent = ifcopenshell.api.root.create_entity(
            model, ifc_class=kind_to_class.get(e.kind, "IfcBuildingElementProxy"),
            name=f"{e.kind}_{counts[e.kind]}")
        ifcopenshell.api.spatial.assign_container(model, relating_structure=storey,
                                                  products=[ent])
        verts = e.mesh_vertices.tolist()
        faces = e.mesh_faces.tolist()
        rep = ifcopenshell.api.geometry.add_mesh_representation(
            model, context=body, vertices=[verts], faces=[faces])
        ifcopenshell.api.geometry.assign_representation(model, product=ent,
                                                        representation=rep)

    p = out_base.with_suffix(".ifc")
    model.write(str(p))
    log.info("Wrote %s", p)
    return p
