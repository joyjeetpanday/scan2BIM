"""Similarity scoring — how faithful is the reconstructed model to the
original point cloud?

Two directions, both distance-based:

* **Precision / accuracy** — sample points uniformly on the output mesh and
  measure distance to the nearest original cloud point. A mesh point far from
  any scan point is hallucinated geometry.
* **Completeness / coverage** — for the *structural* subset of the cloud
  (points that lie near any accepted planar region), measure distance to the
  mesh. A structural scan point far from the mesh is geometry we missed.
  (Furniture and clutter are excluded on purpose — the pipeline is *supposed*
  to drop them, so they must not count against completeness.)

The headline **similarity score** is the F1 (harmonic mean) of precision and
completeness at the given tolerance, as a percentage.
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass, asdict
from pathlib import Path

import numpy as np
import trimesh

from .types import Element, PointCloudData, PipelineConfig

log = logging.getLogger(__name__)


@dataclass
class ScoreReport:
    tolerance_m: float
    precision_pct: float        # mesh -> cloud
    completeness_pct: float     # structural cloud -> mesh
    similarity_pct: float       # F1 of the two
    coverage_all_pct: float     # whole cloud -> mesh (incl. furniture), FYI
    rmse_m: float               # RMS mesh->cloud distance
    mean_dist_m: float
    p95_dist_m: float
    n_mesh_samples: int
    n_structural_points: int
    n_cloud_points: int

    def summary(self) -> str:
        return (
            f"SIMILARITY SCORE: {self.similarity_pct:.1f}%  "
            f"(tolerance {self.tolerance_m * 100:.0f} cm)\n"
            f"  precision    (model matches scan) : {self.precision_pct:.1f}%\n"
            f"  completeness (scan structure captured): {self.completeness_pct:.1f}%\n"
            f"  whole-cloud coverage incl. furniture : {self.coverage_all_pct:.1f}%\n"
            f"  mesh->cloud RMSE {self.rmse_m * 100:.1f} cm, mean "
            f"{self.mean_dist_m * 100:.1f} cm, p95 {self.p95_dist_m * 100:.1f} cm"
        )


def _mesh_from_elements(elements: list[Element],
                        faces_only: bool = False) -> trimesh.Trimesh:
    meshes = []
    for e in elements:
        if faces_only and e.face_vertices is not None:
            meshes.append(trimesh.Trimesh(vertices=e.face_vertices,
                                          faces=e.face_faces, process=False))
        else:
            meshes.append(trimesh.Trimesh(vertices=e.mesh_vertices,
                                          faces=e.mesh_faces, process=False))
    return trimesh.util.concatenate(meshes)


def structural_mask(cloud: PointCloudData, elements: list[Element],
                    band: float) -> np.ndarray:
    """Points within ``band`` of any element's plane AND inside its footprint
    (cheap test: within band of the element mesh's bounding box inflated)."""
    mask = np.zeros(len(cloud.points), dtype=bool)
    for e in elements:
        if e.plane is None:
            continue
        d = np.abs(cloud.points @ e.plane[:3] + e.plane[3])
        near_plane = d < band
        if not near_plane.any():
            continue
        lo = e.mesh_vertices.min(axis=0) - band
        hi = e.mesh_vertices.max(axis=0) + band
        inside = np.all((cloud.points >= lo) & (cloud.points <= hi), axis=1)
        mask |= near_plane & inside
    return mask


def score_elements(cloud: PointCloudData, elements: list[Element],
                   cfg: PipelineConfig) -> ScoreReport:
    """Score using the scan-visible face surfaces (thickness is a modeling
    convention the scanner never saw, so solids would be unfairly penalized)."""
    mesh = _mesh_from_elements(elements, faces_only=True)
    return score_mesh(cloud, mesh, cfg, elements=elements)


def score_mesh(cloud: PointCloudData, mesh: trimesh.Trimesh,
               cfg: PipelineConfig, elements: list[Element] | None = None
               ) -> ScoreReport:
    from scipy.spatial import cKDTree

    tol = cfg.score_tolerance
    rng = np.random.default_rng(0)

    pts = cloud.points
    if len(pts) > 2_000_000:
        pts = pts[rng.choice(len(pts), 2_000_000, replace=False)]

    # -- precision: mesh samples -> cloud
    n_samples = min(cfg.score_samples, max(50_000, len(pts) // 2))
    samples, _ = trimesh.sample.sample_surface(mesh, n_samples, seed=0)
    tree = cKDTree(pts)
    d_mesh, _ = tree.query(samples, k=1, workers=-1)
    precision = float((d_mesh <= tol).mean() * 100)

    # -- completeness: structural cloud points -> mesh
    pq = trimesh.proximity.ProximityQuery(mesh)
    if elements is not None:
        smask = structural_mask(PointCloudData(points=pts), elements,
                                band=2 * tol)
    else:
        smask = np.ones(len(pts), dtype=bool)
    struct_pts = pts[smask]
    if len(struct_pts) > 300_000:
        struct_pts = struct_pts[rng.choice(len(struct_pts), 300_000,
                                           replace=False)]
    all_sub = pts if len(pts) <= 300_000 else pts[
        rng.choice(len(pts), 300_000, replace=False)]

    # signed_distance is exact but slow; use sampled mesh points KD-tree as a
    # fast approximation, then refine borderline cases exactly.
    mesh_tree = cKDTree(samples)
    d_struct, _ = mesh_tree.query(struct_pts, k=1, workers=-1)
    borderline = (d_struct > tol * 0.5) & (d_struct < tol * 3)
    if borderline.any() and len(struct_pts[borderline]) < 100_000:
        exact = np.abs(pq.signed_distance(struct_pts[borderline]))
        d_struct[borderline] = exact
    completeness = float((d_struct <= tol).mean() * 100) if len(d_struct) else 0.0

    d_all, _ = mesh_tree.query(all_sub, k=1, workers=-1)
    coverage_all = float((d_all <= tol).mean() * 100)

    f1 = 0.0
    if precision + completeness > 0:
        f1 = 2 * precision * completeness / (precision + completeness)

    rep = ScoreReport(
        tolerance_m=tol,
        precision_pct=round(precision, 2),
        completeness_pct=round(completeness, 2),
        similarity_pct=round(f1, 2),
        coverage_all_pct=round(coverage_all, 2),
        rmse_m=round(float(np.sqrt((d_mesh ** 2).mean())), 4),
        mean_dist_m=round(float(d_mesh.mean()), 4),
        p95_dist_m=round(float(np.percentile(d_mesh, 95)), 4),
        n_mesh_samples=int(n_samples),
        n_structural_points=int(smask.sum()),
        n_cloud_points=int(len(pts)),
    )
    log.info("\n%s", rep.summary())
    return rep


def write_score(rep: ScoreReport, out_base: Path) -> Path:
    p = out_base.with_suffix(".score.json")
    p.write_text(json.dumps(asdict(rep), indent=1))
    return p
