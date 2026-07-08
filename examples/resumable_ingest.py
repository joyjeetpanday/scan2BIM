"""Resumable streaming ingest for very large LAS files in time-limited
environments: processes chunks until a time budget is hit, checkpoints the
voxel-thinning state to disk, and resumes on the next invocation.

Usage: python resumable_ingest.py big.las out_thinned.ply --voxel 0.05 \
           --state /tmp/ingest_state --budget 30
Exit code 3 = not finished yet (call again), 0 = done.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import laspy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scan2mesh.ingest import _VoxelThinner, _las_colors  # noqa: E402

CHUNK = 4_000_000


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("las")
    ap.add_argument("out_ply")
    ap.add_argument("--voxel", type=float, default=0.05)
    ap.add_argument("--state", default="/tmp/ingest_state")
    ap.add_argument("--budget", type=float, default=30.0)
    args = ap.parse_args()
    t0 = time.time()

    st = Path(args.state)
    st.mkdir(exist_ok=True)
    pos_f, pts_f, known_f = st / "pos.txt", st / "pts.npy", st / "known.npy"
    start_chunk = int(pos_f.read_text()) if pos_f.exists() else 0

    with laspy.open(args.las) as reader:
        n_total = reader.header.point_count
        origin = np.asarray(reader.header.mins, dtype=np.float64)
        thinner = _VoxelThinner(args.voxel, origin)
        if start_chunk > 0 and pts_f.exists():
            thinner.pts = [np.load(pts_f)]
            thinner.cols = [np.load(st / "cols.npy")] \
                if (st / "cols.npy").exists() else [None]
            thinner.known = np.load(known_f)

        ci = -1
        for ci, chunk in enumerate(reader.chunk_iterator(CHUNK)):
            if ci < start_chunk:
                continue
            pts = np.column_stack([chunk.x, chunk.y, chunk.z]).astype(np.float64)
            thinner.add(pts, _las_colors(chunk))
            done_pts = (ci + 1) * CHUNK
            print(f"chunk {ci}: ~{min(done_pts, n_total)}/{n_total} pts, "
                  f"{thinner.count} voxels kept", flush=True)
            if time.time() - t0 > args.budget:
                cloud = thinner.result()
                np.save(pts_f, cloud.points)
                if cloud.colors is not None:
                    np.save(st / "cols.npy", cloud.colors)
                np.save(known_f, thinner.known)
                pos_f.write_text(str(ci + 1))
                print(f"CHECKPOINT at chunk {ci + 1}")
                return 3

    cloud = thinner.result()
    pts = cloud.points
    with open(args.out_ply, "wb") as f:
        has_c = cloud.colors is not None
        hdr = ["ply", "format binary_little_endian 1.0",
               f"element vertex {len(pts)}",
               "property float x", "property float y", "property float z"]
        if has_c:
            hdr += ["property uchar red", "property uchar green",
                    "property uchar blue"]
        f.write(("\n".join(hdr) + "\nend_header\n").encode())
        if has_c:
            rec = np.zeros(len(pts), dtype=[("xyz", "<f4", 3), ("rgb", "u1", 3)])
            rec["xyz"], rec["rgb"] = pts, cloud.colors
            f.write(rec.tobytes())
        else:
            f.write(pts.astype("<f4").tobytes())
    print(f"DONE: {len(pts)} points -> {args.out_ply}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
