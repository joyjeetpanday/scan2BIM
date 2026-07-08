"""Stage 0 — read point cloud files into PointCloudData.

Large LAS/LAZ and E57 files are read in chunks and voxel-thinned on the fly,
so multi-GB scans never need to fit in memory at full resolution.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

import numpy as np

from .types import PointCloudData

log = logging.getLogger(__name__)

LAS_CHUNK = 5_000_000


class _VoxelThinner:
    """Streaming voxel thinning: keeps one representative point per voxel.

    Fully vectorized — safe for hundreds of millions of input points.
    """

    def __init__(self, voxel: float, origin: np.ndarray):
        self.voxel = voxel
        self.origin = origin
        self.known = np.empty(0, dtype=np.int64)   # sorted seen voxel keys
        self.pts: list[np.ndarray] = []
        self.cols: list[Optional[np.ndarray]] = []

    def _pack(self, pts: np.ndarray) -> np.ndarray:
        k = np.floor((pts - self.origin) / self.voxel).astype(np.int64)
        return (k[:, 0] << 42) ^ ((k[:, 1] & 0x1FFFFF) << 21) ^ (k[:, 2] & 0x1FFFFF)

    def add(self, pts: np.ndarray, cols: Optional[np.ndarray]) -> None:
        packed = self._pack(pts)
        uniq, first = np.unique(packed, return_index=True)
        pts, packed = pts[first], uniq
        cols = None if cols is None else cols[first]
        if len(self.known):
            new_mask = ~np.isin(packed, self.known, assume_unique=True,
                                kind="sort")
            pts, packed = pts[new_mask], packed[new_mask]
            cols = None if cols is None else cols[new_mask]
        if len(pts) == 0:
            return
        self.pts.append(pts)
        self.cols.append(cols)
        self.known = np.union1d(self.known, packed)

    @property
    def count(self) -> int:
        return len(self.known)

    def result(self) -> PointCloudData:
        pts = np.vstack(self.pts) if self.pts else np.empty((0, 3))
        cols = None
        if self.cols and self.cols[0] is not None:
            cols = np.vstack([c for c in self.cols if c is not None]).astype(np.uint8)
            if len(cols) != len(pts):
                cols = None
        return PointCloudData(points=pts, colors=cols)


def _load_las(path: Path, voxel: Optional[float]) -> PointCloudData:
    import laspy

    with laspy.open(str(path)) as reader:
        n_total = reader.header.point_count
        log.info("LAS: %d points in %s", n_total, path.name)
        origin = np.array([reader.header.mins[0], reader.header.mins[1],
                           reader.header.mins[2]])
        if voxel is None:
            las = reader.read()
            pts = np.column_stack([las.x, las.y, las.z]).astype(np.float64)
            cols = _las_colors(las)
            return PointCloudData(points=pts, colors=cols)

        thinner = _VoxelThinner(voxel, origin)
        done = 0
        for chunk in reader.chunk_iterator(LAS_CHUNK):
            pts = np.column_stack([chunk.x, chunk.y, chunk.z]).astype(np.float64)
            cols = _las_colors(chunk)
            thinner.add(pts, cols)
            done += len(pts)
            log.info("  ... %d / %d points streamed, %d voxels kept",
                     done, n_total, thinner.count)
        return thinner.result()


def _las_colors(chunk) -> Optional[np.ndarray]:
    try:
        r = np.asarray(chunk.red)
        g = np.asarray(chunk.green)
        b = np.asarray(chunk.blue)
        scale = 256 if r.max(initial=0) > 255 else 1
        return np.column_stack([r // scale, g // scale, b // scale]).astype(np.uint8)
    except Exception:
        return None


def _load_e57(path: Path, voxel: Optional[float]) -> PointCloudData:
    try:
        import pye57
    except ImportError as e:  # pragma: no cover
        raise RuntimeError(
            "E57 support requires 'pye57' (pip install pye57). "
            "Alternatively convert to LAS/PLY upstream.") from e

    f = pye57.E57(str(path))
    thinner: Optional[_VoxelThinner] = None
    all_pts, all_cols = [], []
    for i in range(f.scan_count):
        data = f.read_scan(i, ignore_missing_fields=True, colors=True, intensity=False)
        pts = np.column_stack([data["cartesianX"], data["cartesianY"],
                               data["cartesianZ"]]).astype(np.float64)
        cols = None
        if "colorRed" in data:
            cols = np.column_stack([data["colorRed"], data["colorGreen"],
                                    data["colorBlue"]]).astype(np.uint8)
        if voxel is None:
            all_pts.append(pts)
            if cols is not None:
                all_cols.append(cols)
        else:
            if thinner is None:
                thinner = _VoxelThinner(voxel, pts.min(axis=0))
            thinner.add(pts, cols)
        log.info("E57: scan %d/%d read", i + 1, f.scan_count)
    if voxel is None:
        return PointCloudData(points=np.vstack(all_pts),
                              colors=np.vstack(all_cols) if all_cols else None)
    return thinner.result()


def _load_generic(path: Path, voxel: Optional[float] = None) -> PointCloudData:
    """PLY / PCD / XYZ / PTS via Open3D."""
    import open3d as o3d

    pcd = o3d.io.read_point_cloud(str(path))
    if len(pcd.points) == 0:
        raise ValueError(f"No points read from {path}")
    if voxel is not None and voxel > 0:
        pcd = pcd.voxel_down_sample(voxel)
    pts = np.asarray(pcd.points, dtype=np.float64)
    cols = None
    if pcd.has_colors():
        cols = (np.asarray(pcd.colors) * 255).astype(np.uint8)
    return PointCloudData(points=pts, colors=cols)


def load_cloud(path: str | Path, voxel: Optional[float] = None) -> PointCloudData:
    """Load a point cloud. If ``voxel`` is given, huge formats are streamed
    and thinned to roughly one point per voxel during reading."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(path)
    suffix = path.suffix.lower()
    if suffix in (".las", ".laz"):
        return _load_las(path, voxel)
    if suffix == ".e57":
        return _load_e57(path, voxel)
    if suffix in (".ply", ".pcd", ".xyz", ".pts", ".xyzrgb", ".xyzn"):
        return _load_generic(path, voxel)
    raise ValueError(f"Unsupported point cloud format: {suffix}")
