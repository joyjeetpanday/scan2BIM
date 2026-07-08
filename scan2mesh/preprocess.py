"""Stage 1 (geometric) — downsample, denoise, normals, up-axis correction.

Also holds the semantic-label interface point: ``apply_semantic_filter``
drops non-structural points when per-point labels are available (from the
optional ML segmentation service), exactly like ODA's Stage 1.
"""
from __future__ import annotations

import logging

import numpy as np

from .types import PointCloudData, PipelineConfig, STRUCTURAL_LABELS

log = logging.getLogger(__name__)


def _to_o3d(cloud: PointCloudData):
    import open3d as o3d

    pcd = o3d.geometry.PointCloud()
    pcd.points = o3d.utility.Vector3dVector(cloud.points)
    if cloud.colors is not None:
        pcd.colors = o3d.utility.Vector3dVector(cloud.colors / 255.0)
    return pcd


def _from_o3d(pcd, labels=None) -> PointCloudData:
    pts = np.asarray(pcd.points, dtype=np.float64)
    cols = (np.asarray(pcd.colors) * 255).astype(np.uint8) if pcd.has_colors() else None
    normals = np.asarray(pcd.normals, dtype=np.float64) if pcd.has_normals() else None
    return PointCloudData(points=pts, colors=cols, normals=normals, labels=labels)


def apply_semantic_filter(cloud: PointCloudData) -> PointCloudData:
    """Drop points not labeled wall/floor/ceiling. No-op without labels."""
    if cloud.labels is None:
        return cloud
    mask = np.isin(cloud.labels, STRUCTURAL_LABELS)
    log.info("Semantic filter: keeping %d / %d structural points",
             int(mask.sum()), len(cloud))
    return cloud.select(mask)


def detect_up_axis(points: np.ndarray) -> str:
    """Guess the vertical axis from bounding-box aspect: indoor scans are much
    wider than tall — the axis with the smallest extent is 'up'."""
    extent = points.max(axis=0) - points.min(axis=0)
    return "xyz"[int(np.argmin(extent))]


def correct_up_axis(cloud: PointCloudData) -> tuple[PointCloudData, np.ndarray]:
    """Rotate the cloud so that Z is up. Returns (cloud, 3x3 rotation used)."""
    axis = detect_up_axis(cloud.points)
    R = np.eye(3)
    if axis == "x":     # x -> z
        R = np.array([[0, 0, 1.0], [0, 1, 0], [-1, 0, 0]])
    elif axis == "y":   # y -> z
        R = np.array([[1.0, 0, 0], [0, 0, 1], [0, -1, 0]])
    if axis != "z":
        log.info("Up-axis detected as %s; rotating to Z-up", axis)
        cloud = PointCloudData(points=cloud.points @ R.T, colors=cloud.colors,
                               normals=None if cloud.normals is None
                               else cloud.normals @ R.T,
                               labels=cloud.labels)
    return cloud, R


def preprocess(cloud: PointCloudData, cfg: PipelineConfig,
               already_thinned: bool = False) -> tuple[PointCloudData, np.ndarray]:
    """Full preprocessing. Returns (clean cloud with normals, up-rotation)."""
    import open3d as o3d

    cloud = apply_semantic_filter(cloud)
    R = np.eye(3)
    if cfg.fix_up_axis:
        cloud, R = correct_up_axis(cloud)

    pcd = _to_o3d(cloud)
    n0 = len(pcd.points)
    if not already_thinned and cfg.voxel_size > 0:
        pcd = pcd.voxel_down_sample(cfg.voxel_size)
    if cfg.sor_neighbors > 0:
        pcd, _ = pcd.remove_statistical_outlier(cfg.sor_neighbors, cfg.sor_std_ratio)
    pcd.estimate_normals(
        o3d.geometry.KDTreeSearchParamHybrid(radius=cfg.normal_radius, max_nn=30))
    log.info("Preprocess: %d -> %d points (voxel=%.3f m)", n0, len(pcd.points),
             cfg.voxel_size)
    # labels don't survive o3d round trip; semantic filtering already applied
    return _from_o3d(pcd), R
