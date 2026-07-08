"""Stage 2b/3a — classify planar regions (floor/ceiling/wall/roof), merge
coplanar neighbors, filter small regions. (ODA: 'Filter regions' +
identify/merge/connect/filter passes for slabs and walls.)
"""
from __future__ import annotations

import logging

import numpy as np

from .types import PointCloudData, PlanarRegion, PipelineConfig

log = logging.getLogger(__name__)

UP = np.array([0.0, 0.0, 1.0])


def classify_regions(cloud: PointCloudData, regions: list[PlanarRegion],
                     cfg: PipelineConfig) -> list[PlanarRegion]:
    """Label each region by its normal orientation and height."""
    if not regions:
        return regions
    zmin = cloud.points[:, 2].min()
    zmax = cloud.points[:, 2].max()
    zmid = 0.5 * (zmin + zmax)

    for r in regions:
        n = r.normal / np.linalg.norm(r.normal)
        tilt_h = np.degrees(np.arccos(np.clip(abs(n @ UP), -1, 1)))
        if tilt_h <= cfg.horizontal_max_tilt_deg:
            z = cloud.points[r.indices][:, 2].mean()
            r.kind = "floor" if z < zmid else "ceiling"
        elif abs(90.0 - tilt_h) <= cfg.vertical_max_tilt_deg:
            r.kind = "wall"
        else:
            r.kind = "roof"
    return regions


def _region_extent_area(cloud: PointCloudData, r: PlanarRegion) -> float:
    """Cheap area proxy: 2D bounding-box area of inliers projected on plane."""
    pts = cloud.points[r.indices]
    n = r.normal / np.linalg.norm(r.normal)
    u = np.cross(n, UP if abs(n @ UP) < 0.9 else np.array([1.0, 0, 0]))
    u /= np.linalg.norm(u)
    v = np.cross(n, u)
    p2 = np.column_stack([pts @ u, pts @ v])
    ext = p2.max(axis=0) - p2.min(axis=0)
    return float(ext[0] * ext[1])


def merge_coplanar(cloud: PointCloudData, regions: list[PlanarRegion],
                   cfg: PipelineConfig) -> list[PlanarRegion]:
    """Merge same-kind regions that are coplanar and adjacent (union-find)."""
    from scipy.spatial import cKDTree
    from .planes import _fit_plane

    n = len(regions)
    if n <= 1:
        return regions
    cos_tol = np.cos(np.deg2rad(cfg.coplanar_merge_angle_deg))

    normals, centroids, trees, subs, bboxes = [], [], [], [], []
    for r in regions:
        pts = cloud.points[r.indices]
        sub = pts if len(pts) <= 3000 else pts[:: len(pts) // 3000]
        normals.append(r.normal / np.linalg.norm(r.normal))
        centroids.append(pts.mean(axis=0))
        subs.append(sub)
        trees.append(cKDTree(sub))
        bboxes.append((pts.min(axis=0), pts.max(axis=0)))

    parent = list(range(n))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    adj_dist = 3 * cfg.cluster_eps
    for i in range(n):
        for j in range(i + 1, n):
            if regions[i].kind != regions[j].kind:
                continue
            if abs(normals[i] @ normals[j]) < cos_tol:
                continue
            if abs((centroids[j] - centroids[i]) @ normals[i]) \
                    > cfg.coplanar_merge_dist:
                continue
            # cheap bbox gap test before KDTree
            lo_i, hi_i = bboxes[i]
            lo_j, hi_j = bboxes[j]
            if np.any(lo_j - hi_i > adj_dist) or np.any(lo_i - hi_j > adj_dist):
                continue
            d, _ = trees[i].query(subs[j], k=1, distance_upper_bound=adj_dist)
            if np.isfinite(d).any():
                parent[find(j)] = find(i)

    groups: dict[int, list[int]] = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(i)

    out: list[PlanarRegion] = []
    for members in groups.values():
        base = regions[members[0]]
        if len(members) > 1:
            base.indices = np.concatenate(
                [regions[m].indices for m in members])
            base.plane = _fit_plane(cloud.points[base.indices])
        out.append(base)
    log.info("merge_coplanar: %d -> %d regions", n, len(out))
    return out


def filter_regions(cloud: PointCloudData, regions: list[PlanarRegion],
                   cfg: PipelineConfig) -> list[PlanarRegion]:
    out = []
    for r in regions:
        area = _region_extent_area(cloud, r)
        if area >= cfg.min_region_area:
            out.append(r)
    log.info("Classify/filter: %d -> %d regions (%s)", len(regions), len(out),
             {k: sum(1 for r in out if r.kind == k)
              for k in ("floor", "ceiling", "wall", "roof")})
    return out
