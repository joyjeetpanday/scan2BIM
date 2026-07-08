"""Stage 3 — BIM object recognition & mesh assembly (all rule-based, mirrors
ODA's fixed sequence: floors -> walls -> floor/wall linking -> roofs ->
openings -> assemble solids).
"""
from __future__ import annotations

import logging

import numpy as np
import shapely.geometry as sg
import trimesh

from .types import PointCloudData, PlanarRegion, Element, PipelineConfig

log = logging.getLogger(__name__)


def _poly_with_holes(r: PlanarRegion, include_holes: bool = True) -> sg.Polygon:
    p = sg.Polygon(r.polygon2d)
    if not p.is_valid:
        p = p.buffer(0)
    if include_holes:
        for h in r.holes2d:
            hp = sg.Polygon(h)
            if not hp.is_valid:
                hp = hp.buffer(0)
            p = p.difference(hp)   # robust even when hole touches boundary
    if p.geom_type == "MultiPolygon":
        p = max(p.geoms, key=lambda g: g.area)
    return p


def _face_mesh(r: PlanarRegion) -> tuple[np.ndarray, np.ndarray] | None:
    """Triangulated scan-visible face polygon in world coords (no thickness)."""
    poly = _poly_with_holes(r, True)
    if poly.is_empty or poly.area < 1e-4:
        return None
    try:
        v2, f = trimesh.creation.triangulate_polygon(poly)
    except Exception:
        return None
    u, v, n = r.basis
    world = r.origin + v2[:, :1] * u + v2[:, 1:2] * v
    return world, f


def _extrude_region(r: PlanarRegion, offset: float, thickness: float,
                    include_holes: bool = True) -> trimesh.Trimesh | None:
    """Extrude the region polygon along its plane normal.

    offset: start of extrusion along +n from the plane; thickness may be
    negative to extrude along -n.
    """
    poly = _poly_with_holes(r, include_holes)
    if poly.is_empty or poly.area < 1e-4:
        return None
    try:
        prism = trimesh.creation.extrude_polygon(poly, height=abs(thickness))
    except Exception as e:
        log.warning("extrude failed (%s); retrying without holes", e)
        try:
            prism = trimesh.creation.extrude_polygon(
                _poly_with_holes(r, False), height=abs(thickness))
        except Exception:
            return None
    u, v, n = r.basis
    sign = 1.0 if thickness >= 0 else -1.0
    verts = prism.vertices.copy()
    world = (r.origin
             + verts[:, :1] * u
             + verts[:, 1:2] * v
             + (offset + sign * verts[:, 2:3]) * n)
    return trimesh.Trimesh(vertices=world, faces=prism.faces, process=True)


def _side_point_balance(cloud: PointCloudData, r: PlanarRegion,
                        band: float = 0.35) -> float:
    """>0 if more cloud points on the +normal side of the plane (within band)."""
    d = cloud.points @ r.normal + r.plane[3]
    near = np.abs(d) < band
    off = np.abs(d) > 0.05
    sel = near & off
    if not sel.any():
        return 0.0
    return float(np.sign(d[sel]).sum())


def _estimate_wall_thickness(cloud: PointCloudData, walls: list[PlanarRegion],
                             i: int, cfg: PipelineConfig) -> tuple[float, float]:
    """Find an opposing parallel wall face; return (thickness, direction) where
    direction is +-1 along region i's normal toward its partner. Falls back to
    (default, toward fewer points)."""
    a = walls[i]
    na = a.normal / np.linalg.norm(a.normal)
    ca = a.origin
    best = None
    for j, b in enumerate(walls):
        if j == i:
            continue
        nb = b.normal / np.linalg.norm(b.normal)
        if abs(na @ nb) < np.cos(np.deg2rad(8)):
            continue
        dist = (b.origin - ca) @ na
        if not (0.03 < abs(dist) <= cfg.wall_pair_max_dist):
            continue
        # require lateral overlap of the two faces (project b's centroid on a)
        lat = (b.origin - ca) - dist * na
        ext = a.polygon2d.max(axis=0) - a.polygon2d.min(axis=0)
        if np.linalg.norm(lat) > 0.75 * max(ext):
            continue
        if best is None or abs(dist) < abs(best):
            best = dist
    if best is not None:
        return abs(best), float(np.sign(best))
    balance = _side_point_balance(cloud, a)
    direction = -1.0 if balance > 0 else 1.0   # extrude away from the points
    return cfg.default_wall_thickness, direction


def _dominant_levels(cloud: PointCloudData, regions: list[PlanarRegion],
                     kind: str) -> list[float]:
    zs = []
    for r in regions:
        if r.kind == kind:
            zs.append(float(cloud.points[r.indices][:, 2].mean()))
    return zs


def snap_walls_to_levels(cloud: PointCloudData, regions: list[PlanarRegion],
                         cfg: PipelineConfig, snap_dist: float = 0.45) -> None:
    """ODA 'Adjust walls & floors': extend wall polygons vertically so they
    meet the nearest floor below and ceiling above."""
    floors = _dominant_levels(cloud, regions, "floor")
    ceils = _dominant_levels(cloud, regions, "ceiling")
    for r in regions:
        if r.kind != "wall" or r.polygon2d is None:
            continue
        v = r.basis[1]
        if abs(v[2]) < 0.5:   # v not vertical enough — skip safely
            continue
        vs = r.polygon2d[:, 1]
        vmin, vmax = vs.min(), vs.max()
        z_of = lambda vv: r.origin[2] + vv * v[2]
        znew_lo, znew_hi = None, None
        if floors:
            zf = min(floors, key=lambda z: abs(z - z_of(vmin)))
            if abs(zf - z_of(vmin)) < snap_dist:
                znew_lo = (zf - r.origin[2]) / v[2]
        if ceils:
            zc = min(ceils, key=lambda z: abs(z - z_of(vmax)))
            if abs(zc - z_of(vmax)) < snap_dist:
                znew_hi = (zc - r.origin[2]) / v[2]
        lo = znew_lo if znew_lo is not None else vmin
        hi = znew_hi if znew_hi is not None else vmax
        if v[2] < 0:
            lo, hi = hi, lo
        near_lo = np.isclose(vs, vmin, atol=0.15)
        near_hi = np.isclose(vs, vmax, atol=0.15)
        vs2 = vs.copy()
        vs2[near_lo] = min(lo, hi) if v[2] > 0 else max(lo, hi)
        vs2[near_hi] = max(lo, hi) if v[2] > 0 else min(lo, hi)
        r.polygon2d = np.column_stack([r.polygon2d[:, 0], vs2])


def assemble_elements(cloud: PointCloudData, regions: list[PlanarRegion],
                      cfg: PipelineConfig) -> list[Element]:
    """Build solid elements. Fixed order: floors, ceilings, walls, roofs."""
    elements: list[Element] = []
    walls = [r for r in regions if r.kind == "wall" and r.polygon2d is not None]

    snap_walls_to_levels(cloud, regions, cfg)

    for r in regions:
        if r.polygon2d is None:
            continue
        if r.kind in ("floor", "ceiling"):
            n = r.basis[2]
            # slabs extrude away from the room: floor down, ceiling up
            away = -1.0 if (r.kind == "floor") == (n[2] > 0) else 1.0
            mesh = _extrude_region(r, 0.0, away * cfg.slab_thickness,
                                   include_holes=False)
        elif r.kind == "wall":
            i = next(k for k, w in enumerate(walls) if w is r)
            thickness, direction = _estimate_wall_thickness(cloud, walls, i, cfg)
            mesh = _extrude_region(r, 0.0, direction * thickness,
                                   include_holes=True)
        else:  # roof
            n = r.basis[2]
            away = 1.0 if n[2] > 0 else -1.0
            mesh = _extrude_region(r, 0.0, away * cfg.slab_thickness,
                                   include_holes=False)
        if mesh is None or len(mesh.faces) == 0:
            continue
        poly3d = r.to_world(r.polygon2d)
        openings = [{"polygon3d": r.to_world(h).tolist()} for h in r.holes2d] \
            if r.kind == "wall" else []
        fm = _face_mesh(r)
        elements.append(Element(
            face_vertices=None if fm is None else fm[0],
            face_faces=None if fm is None else fm[1],
            kind=r.kind, mesh_vertices=mesh.vertices,
            mesh_faces=mesh.faces, plane=r.plane, polygon3d=poly3d,
            openings=openings,
            area=float(_poly_with_holes(r, False).area),
            meta={"n_points": int(len(r.indices)),
                  "n_openings": len(r.holes2d)}))

    log.info("Assembly: %d elements (%s), %d openings",
             len(elements),
             {k: sum(1 for e in elements if e.kind == k)
              for k in ("floor", "ceiling", "wall", "roof")},
             sum(len(e.openings) for e in elements))
    return elements
