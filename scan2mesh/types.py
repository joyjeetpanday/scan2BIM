"""Shared data types for the scan2mesh pipeline."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

import numpy as np

# Semantic label convention (matches the optional ML segmentation service).
# The geometric pipeline works without labels; when present they pre-filter
# non-structural points (ODA Stage 1).
LABEL_OTHER = 0
LABEL_WALL = 1
LABEL_FLOOR = 2
LABEL_CEILING = 3
STRUCTURAL_LABELS = (LABEL_WALL, LABEL_FLOOR, LABEL_CEILING)


@dataclass
class PointCloudData:
    """Normalized internal point cloud representation."""

    points: np.ndarray                    # (N,3) float64
    colors: Optional[np.ndarray] = None   # (N,3) uint8 or None
    normals: Optional[np.ndarray] = None  # (N,3) float64 or None
    labels: Optional[np.ndarray] = None   # (N,) int semantic labels or None

    def __len__(self) -> int:
        return len(self.points)

    def select(self, mask_or_idx) -> "PointCloudData":
        return PointCloudData(
            points=self.points[mask_or_idx],
            colors=None if self.colors is None else self.colors[mask_or_idx],
            normals=None if self.normals is None else self.normals[mask_or_idx],
            labels=None if self.labels is None else self.labels[mask_or_idx],
        )


@dataclass
class PlanarRegion:
    """A planar region extracted from the cloud (ODA Stage 2)."""

    plane: np.ndarray            # (4,) [a,b,c,d], unit normal, ax+by+cz+d=0
    indices: np.ndarray          # indices into the working cloud
    kind: str = "unknown"        # floor | ceiling | wall | roof | unknown
    # Filled by boundary stage:
    polygon2d: Optional[np.ndarray] = None        # (M,2) in plane coords
    holes2d: list = field(default_factory=list)   # list of (K,2) arrays
    basis: Optional[np.ndarray] = None            # (3,3): u, v, n rows
    origin: Optional[np.ndarray] = None           # (3,) plane origin

    @property
    def normal(self) -> np.ndarray:
        return self.plane[:3]

    def to_world(self, pts2d: np.ndarray) -> np.ndarray:
        """Map (M,2) plane coordinates back to 3D world coordinates."""
        u, v = self.basis[0], self.basis[1]
        return self.origin + pts2d[:, :1] * u + pts2d[:, 1:2] * v


@dataclass
class Element:
    """A recognized BIM element (ODA Stage 3 output)."""

    kind: str                       # wall | floor | ceiling | roof
    mesh_vertices: np.ndarray       # (V,3)
    mesh_faces: np.ndarray          # (F,3) int
    plane: Optional[np.ndarray] = None
    polygon3d: Optional[np.ndarray] = None
    openings: list = field(default_factory=list)  # list of dicts (3D rects)
    area: float = 0.0
    meta: dict = field(default_factory=dict)
    # triangulated scan-visible face (no thickness) — used for scoring
    face_vertices: Optional[np.ndarray] = None
    face_faces: Optional[np.ndarray] = None


@dataclass
class PipelineConfig:
    """Tunable parameters, defaults sized for indoor Matterport/BLK360 scans."""

    # preprocess
    voxel_size: float = 0.02            # m, downsample voxel
    sor_neighbors: int = 16             # statistical outlier removal
    sor_std_ratio: float = 2.5
    normal_radius: float = 0.10         # m, normal estimation radius
    fix_up_axis: bool = True

    # planes (iterative RANSAC)
    ransac_dist: float = 0.02           # m, inlier distance
    ransac_iters: int = 1000
    min_plane_points: int = 400         # stop when best plane smaller
    min_plane_fraction: float = 0.002   # ... or smaller than this fraction
                                        # of the partition (whichever larger)
    max_planes: int = 120
    residual_fraction: float = 0.05     # stop when this fraction remains
    cluster_eps: float = 0.12           # m, DBSCAN eps to split disconnected
    cluster_min_points: int = 60

    # classify
    horizontal_max_tilt_deg: float = 12.0
    vertical_max_tilt_deg: float = 12.0
    min_region_area: float = 0.35       # m^2
    coplanar_merge_dist: float = 0.06   # m
    coplanar_merge_angle_deg: float = 6.0

    # boundary
    raster_px: float = 0.025            # m per raster pixel
    morph_close_px: int = 5
    simplify_tol: float = 0.04          # m, Douglas-Peucker
    rectilinear_snap_deg: float = 8.0   # snap edges near dominant directions
    min_opening_area: float = 0.30      # m^2, holes below this ignored
    min_opening_dim: float = 0.35       # m
    opening_max_area_frac: float = 0.6  # a "hole" bigger than this is bogus

    # assemble
    default_wall_thickness: float = 0.20  # m
    wall_pair_max_dist: float = 0.60      # m, opposing face search
    slab_thickness: float = 0.20          # m

    # scoring
    score_tolerance: float = 0.05       # m
    score_samples: int = 200_000
