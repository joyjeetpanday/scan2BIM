"""Synthetic test-scene generator: a 2-room apartment with a door and a
window, sampled as a noisy point cloud with known ground truth.

Ground truth (JSON) contains wall/floor/ceiling plane definitions, room
outlines and opening rectangles, so tests can measure recall and IoU.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .types import PointCloudData

# Apartment: room A 5x4 m, room B 3x4 m, sharing wall at x=5, door in shared
# wall, window in room A's x=0 wall. Height 2.7 m.
H = 2.7
ROOM_A = (0.0, 0.0, 5.0, 4.0)
ROOM_B = (5.0, 0.0, 8.0, 4.0)
DOOR = {"wall": "x=5", "u_range": (1.5, 2.4), "z_range": (0.0, 2.1)}
WINDOW = {"wall": "x=0", "u_range": (1.0, 2.5), "z_range": (0.9, 2.0)}


def _sample_rect(n_pts: int, origin, u_dir, v_dir, u_len, v_len, rng,
                 holes=()) -> np.ndarray:
    """Sample points on a rectangle, excluding hole rectangles ((u0,u1,v0,v1))."""
    u = rng.uniform(0, u_len, n_pts)
    v = rng.uniform(0, v_len, n_pts)
    keep = np.ones(n_pts, dtype=bool)
    for (u0, u1, v0, v1) in holes:
        keep &= ~((u >= u0) & (u <= u1) & (v >= v0) & (v <= v1))
    u, v = u[keep], v[keep]
    origin = np.asarray(origin, dtype=float)
    return (origin
            + u[:, None] * np.asarray(u_dir, dtype=float)
            + v[:, None] * np.asarray(v_dir, dtype=float))


def generate_apartment(out_dir: Path, noise: float = 0.005,
                       density: float = 1500.0, dropout: float = 0.0,
                       seed: int = 7) -> Path:
    """Write apartment.ply + apartment.truth.json; returns the ply path."""
    rng = np.random.default_rng(seed)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    def n_for(area):
        return max(int(area * density), 100)

    pts = []
    x0a, y0a, x1a, y1a = ROOM_A
    x0b, y0b, x1b, y1b = ROOM_B

    # floors and ceilings (full footprint 0..8 x 0..4)
    pts.append(_sample_rect(n_for(8 * 4), (0, 0, 0), (1, 0, 0), (0, 1, 0), 8, 4, rng))
    pts.append(_sample_rect(n_for(8 * 4), (0, 0, H), (1, 0, 0), (0, 1, 0), 8, 4, rng))

    # perimeter walls
    win = [(WINDOW["u_range"][0], WINDOW["u_range"][1],
            WINDOW["z_range"][0], WINDOW["z_range"][1])]
    pts.append(_sample_rect(n_for(4 * H), (0, 0, 0), (0, 1, 0), (0, 0, 1),
                            4, H, rng, holes=win))                    # x=0 (window)
    pts.append(_sample_rect(n_for(4 * H), (8, 0, 0), (0, 1, 0), (0, 0, 1),
                            4, H, rng))                               # x=8
    pts.append(_sample_rect(n_for(8 * H), (0, 0, 0), (1, 0, 0), (0, 0, 1),
                            8, H, rng))                               # y=0
    pts.append(_sample_rect(n_for(8 * H), (0, 4, 0), (1, 0, 0), (0, 0, 1),
                            8, H, rng))                               # y=4

    # shared wall x=5 with door hole
    door = [(DOOR["u_range"][0], DOOR["u_range"][1],
             DOOR["z_range"][0], DOOR["z_range"][1])]
    pts.append(_sample_rect(n_for(4 * H), (5, 0, 0), (0, 1, 0), (0, 0, 1),
                            4, H, rng, holes=door))

    pts = np.vstack(pts)
    if dropout > 0:
        keep = rng.random(len(pts)) > dropout
        pts = pts[keep]
    pts += rng.normal(0, noise, pts.shape)

    ply = out_dir / "apartment.ply"
    _write_ply(ply, pts)

    truth = {
        "height": H, "rooms": [ROOM_A, ROOM_B],
        "footprint_area": 8 * 4,
        "walls": ["x=0", "x=8", "y=0", "y=4", "x=5"],
        "n_walls": 5, "n_floors": 1, "n_ceilings": 1,
        "openings": [DOOR, WINDOW],
        "wall_area_total": (4 * H) * 3 + (8 * H) * 2,
    }
    (out_dir / "apartment.truth.json").write_text(json.dumps(truth, indent=1))
    return ply


def _write_ply(path: Path, pts: np.ndarray) -> None:
    with open(path, "wb") as f:
        f.write((
            "ply\nformat binary_little_endian 1.0\n"
            f"element vertex {len(pts)}\n"
            "property float x\nproperty float y\nproperty float z\n"
            "end_header\n").encode())
        f.write(pts.astype("<f4").tobytes())


def load_synthetic(out_dir: Path) -> tuple[PointCloudData, dict]:
    from . import ingest
    cloud = ingest.load_cloud(Path(out_dir) / "apartment.ply")
    truth = json.loads((Path(out_dir) / "apartment.truth.json").read_text())
    return cloud, truth
