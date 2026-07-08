"""Stage 2 — planar region extraction (ODA: supervoxels + region growing +
iterative RANSAC; here: normal-guided iterative RANSAC + Euclidean cluster
refinement, which achieves the same oversegmentation-then-refine behavior
with Open3D primitives).
"""
from __future__ import annotations

import logging

import numpy as np

from .types import PointCloudData, PlanarRegion, PipelineConfig

log = logging.getLogger(__name__)


def _split_disconnected(points: np.ndarray, idx: np.ndarray,
                        cfg: PipelineConfig) -> list[np.ndarray]:
    """Split a plane's inliers into spatially connected components so a single
    RANSAC plane can't span two distinct coplanar surfaces (ODA's deliberate
    oversegmentation)."""
    import open3d as o3d

    pts = points[idx]
    pcd = o3d.geometry.PointCloud()
    pcd.points = o3d.utility.Vector3dVector(pts)
    lab = np.asarray(pcd.cluster_dbscan(eps=cfg.cluster_eps,
                                        min_points=8, print_progress=False))
    out = []
    for c in range(lab.max() + 1 if len(lab) else 0):
        sel = lab == c
        if sel.sum() >= cfg.cluster_min_points:
            out.append(idx[sel])
    return out


def _fit_plane(pts: np.ndarray) -> np.ndarray:
    """Least-squares plane through points -> [a,b,c,d] with unit normal."""
    centroid = pts.mean(axis=0)
    _, _, vt = np.linalg.svd(pts - centroid, full_matrices=False)
    n = vt[2]
    d = -float(n @ centroid)
    return np.array([n[0], n[1], n[2], d])


def normal_partitions(cloud: PointCloudData) -> dict[str, np.ndarray]:
    """Partition point indices by normal orientation (horizontal / vertical /
    sloped). This mirrors ODA's oversegmentation intent: it stops one
    orientation class (e.g. hundreds of horizontal clutter planes in a large
    venue) from exhausting the RANSAC budget before walls are ever found."""
    if cloud.normals is None:
        return {"all": np.arange(len(cloud.points))}
    nz = np.abs(cloud.normals[:, 2])
    return {
        "horizontal": np.where(nz > 0.85)[0],
        "vertical": np.where(nz < 0.35)[0],
        "sloped": np.where((nz >= 0.35) & (nz <= 0.85))[0],
    }


def extract_planar_regions(cloud: PointCloudData,
                           cfg: PipelineConfig) -> list[PlanarRegion]:
    """Normal-partitioned iterative RANSAC."""
    regions: list[PlanarRegion] = []
    for name, idx in normal_partitions(cloud).items():
        if len(idx) < cfg.min_plane_points:
            continue
        got = ransac_partition(cloud, idx, cfg)
        log.info("partition %s: %d pts -> %d regions", name, len(idx), len(got))
        regions += got
    log.info("Planar extraction: %d regions", len(regions))
    return regions


def ransac_partition(cloud: PointCloudData, part_idx: np.ndarray,
                     cfg: PipelineConfig,
                     deadline: float | None = None) -> list[PlanarRegion]:
    """Iterative RANSAC within one index subset: detect plane -> split into
    connected components -> remove inliers -> repeat."""
    import open3d as o3d
    import time

    points = cloud.points
    remaining = part_idx.copy()
    regions: list[PlanarRegion] = []
    min_pts = max(cfg.min_plane_points,
                  int(cfg.min_plane_fraction * len(part_idx)))
    min_remaining = max(int(len(part_idx) * cfg.residual_fraction), min_pts)

    rng = np.random.default_rng(0)
    detect_cap = 250_000   # detect plane on a subsample, score on full set

    while len(remaining) > min_remaining and len(regions) < cfg.max_planes:
        if deadline is not None and time.time() > deadline:
            break
        if len(remaining) > detect_cap:
            det_idx = remaining[rng.choice(len(remaining), detect_cap,
                                           replace=False)]
        else:
            det_idx = remaining
        sub = o3d.geometry.PointCloud()
        sub.points = o3d.utility.Vector3dVector(points[det_idx])
        try:
            plane, inl = sub.segment_plane(distance_threshold=cfg.ransac_dist,
                                           ransac_n=3,
                                           num_iterations=cfg.ransac_iters)
        except RuntimeError:
            break
        # score the detected plane against ALL remaining points (vectorized)
        pl = np.asarray(plane)
        d = np.abs(points[remaining] @ pl[:3] + pl[3])
        inl = np.where(d < cfg.ransac_dist)[0]
        if len(inl) < min_pts:
            break
        global_idx = remaining[inl]

        # normal-consistency refinement: drop inliers whose estimated normal
        # disagrees with the plane (kills furniture edges swept into a plane)
        if cloud.normals is not None:
            n = np.asarray(plane[:3])
            dots = np.abs(cloud.normals[global_idx] @ n)
            keep = dots > np.cos(np.deg2rad(35.0))
            global_idx = global_idx[keep]
            if len(global_idx) < min_pts:
                remaining = np.setdiff1d(remaining, remaining[inl],
                                         assume_unique=True)
                continue

        used = []
        for comp_idx in _split_disconnected(points, global_idx, cfg):
            refined_plane = _fit_plane(points[comp_idx])
            regions.append(PlanarRegion(plane=refined_plane, indices=comp_idx))
            used.append(comp_idx)
        # remove ALL raw inliers of this ransac plane (even unused fragments)
        remaining = np.setdiff1d(remaining, remaining[inl], assume_unique=True)
        log.debug("RANSAC: plane %d, %d inliers -> %d region(s); %d points left",
                  len(regions), len(inl), len(used), len(remaining))
    return regions
