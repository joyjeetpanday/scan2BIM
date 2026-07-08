"""Optional ML semantic-segmentation service (mirrors ODA's Docker+Python
inference server). Runs separately from the geometric pipeline and talks to
it over plain HTTP: points in -> per-point labels out.

Labels: 0=other 1=wall 2=floor 3=ceiling  (see scan2mesh.types)

Two backends:
* "heuristic" (default, CPU) — normal + height rules. Useful for testing the
  service plumbing without a GPU.
* "ptv3" — Point Transformer V3 via Pointcept. Requires a GPU, pointcept
  installed and a checkpoint trained on S3DIS/ScanNet (see README). Collapses
  the 13 S3DIS classes to wall/floor/ceiling/other, exactly as ODA does.

Run:  uvicorn server:app --host 0.0.0.0 --port 8901
"""
from __future__ import annotations

import io
import os

import numpy as np
from fastapi import FastAPI, Request, Response

app = FastAPI(title="scan2mesh segmentation service")

BACKEND = os.environ.get("S2M_BACKEND", "heuristic")
CHECKPOINT = os.environ.get("S2M_CHECKPOINT", "")

_S3DIS_TO_S2M = {  # S3DIS class index -> scan2mesh label
    0: 3,   # ceiling
    1: 2,   # floor
    2: 1,   # wall
    3: 1,   # beam -> wall-ish (structural)
    4: 1,   # column
    5: 0,   # window (leave points as 'other'; voids define openings)
    6: 0,   # door
    # 7..12 furniture/clutter -> other
}


def _heuristic_labels(pts: np.ndarray) -> np.ndarray:
    """Cheap normal/height-based labels — for plumbing tests only."""
    import open3d as o3d

    pcd = o3d.geometry.PointCloud()
    pcd.points = o3d.utility.Vector3dVector(pts)
    pcd.estimate_normals(o3d.geometry.KDTreeSearchParamHybrid(0.15, 30))
    n = np.asarray(pcd.normals)
    z = pts[:, 2]
    zmid = 0.5 * (z.min() + z.max())
    labels = np.zeros(len(pts), dtype=np.int64)
    horiz = np.abs(n[:, 2]) > 0.9
    vert = np.abs(n[:, 2]) < 0.25
    labels[horiz & (z < zmid)] = 2
    labels[horiz & (z >= zmid)] = 3
    labels[vert] = 1
    return labels


def _ptv3_labels(pts: np.ndarray) -> np.ndarray:  # pragma: no cover
    """PTv3 inference through Pointcept. Chunked over 400k-point tiles."""
    raise NotImplementedError(
        "Install pointcept, set S2M_CHECKPOINT, and implement per your "
        "checkpoint config. See ml_service/README.md — the interface "
        "contract is: (N,3) float32 in, (N,) int64 out, then map S3DIS "
        "classes with _S3DIS_TO_S2M.")


@app.post("/segment")
async def segment(request: Request) -> Response:
    """Body: raw little-endian float32 (N,3). Returns int64 (N,) labels."""
    raw = await request.body()
    pts = np.frombuffer(raw, dtype="<f4").reshape(-1, 3).astype(np.float64)
    labels = _ptv3_labels(pts) if BACKEND == "ptv3" else _heuristic_labels(pts)
    buf = io.BytesIO()
    buf.write(labels.astype("<i8").tobytes())
    return Response(content=buf.getvalue(),
                    media_type="application/octet-stream")


@app.get("/health")
def health():
    return {"status": "ok", "backend": BACKEND}
