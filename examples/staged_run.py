"""Staged pipeline runner for time-limited environments: runs one stage per
invocation and checkpoints intermediate state with pickle/npz.

Usage: python staged_run.py cloud.ply out_dir --state /tmp/state --voxel 0.08
Repeats until it prints ALL DONE. Exit 3 = call again.
"""
from __future__ import annotations

import argparse
import pickle
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scan2mesh.types import PointCloudData, PipelineConfig  # noqa: E402
from scan2mesh import (ingest, preprocess, planes, classify, boundary,  # noqa: E402
                       assemble, export, score, qc)


def _chunked_ply_thin(path: str, voxel: float) -> np.ndarray:
    """Read a binary_little_endian PLY in slices and voxel-thin on the fly."""
    from scan2mesh.ingest import _VoxelThinner

    with open(path, "rb") as f:
        header = b""
        while not header.endswith(b"end_header\n"):
            header += f.readline()
        head = header.decode()
        n = int([ln for ln in head.splitlines()
                 if ln.startswith("element vertex")][0].split()[-1])
        props = [ln.split()[1:] for ln in head.splitlines()
                 if ln.startswith("property")]
        dtype = []
        for typ, name in props:
            dtype.append((name, {"float": "<f4", "uchar": "u1",
                                 "double": "<f8"}[typ]))
        offset = len(header)
    mm = np.memmap(path, mode="r", offset=offset, dtype=dtype, shape=(n,))
    thinner = None
    step = 4_000_000
    for s in range(0, n, step):
        block = mm[s:s + step]
        pts = np.column_stack([block["x"], block["y"], block["z"]]
                              ).astype(np.float64)
        if thinner is None:
            thinner = _VoxelThinner(voxel, pts.min(axis=0))
        thinner.add(pts, None)
    return thinner.result().points


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cloud")
    ap.add_argument("out_dir")
    ap.add_argument("--state", default="/tmp/s2m_state")
    ap.add_argument("--voxel", type=float, default=0.08)
    ap.add_argument("--budget", type=float, default=30.0)
    ap.add_argument("--min-plane-points", type=int, default=3000)
    ap.add_argument("--min-region-area", type=float, default=2.0)
    ap.add_argument("--tolerance", type=float, default=0.05)
    ap.add_argument("--max-planes", type=int, default=120)
    args = ap.parse_args()
    t0 = time.time()

    st = Path(args.state); st.mkdir(exist_ok=True)
    out_dir = Path(args.out_dir); out_dir.mkdir(exist_ok=True, parents=True)
    out_base = out_dir / Path(args.cloud).stem

    cfg = PipelineConfig()
    cfg.voxel_size = args.voxel
    cfg.ransac_dist = 0.03
    cfg.min_plane_points = args.min_plane_points
    cfg.min_region_area = args.min_region_area
    cfg.raster_px = 0.05
    cfg.cluster_eps = 0.25
    cfg.cluster_min_points = 400
    cfg.min_opening_area = 0.5
    cfg.score_tolerance = args.tolerance
    cfg.max_planes = args.max_planes

    pre_f = st / "pre.npz"
    ransac_f = st / "ransac.pkl"
    regions_f = st / "regions.pkl"

    # ---- stage 1a: memory-lean chunked thin of a binary PLY
    thin_f = st / "thin.npy"
    if not thin_f.exists():
        pts = _chunked_ply_thin(args.cloud, cfg.voxel_size)
        np.save(thin_f, pts)
        print(f"STAGE thin done: {len(pts)} pts ({time.time()-t0:.0f}s)")
        return 3

    # ---- stage 1b: normals
    if not pre_f.exists():
        import open3d as o3d
        pts = np.load(thin_f)
        pcd = o3d.geometry.PointCloud()
        pcd.points = o3d.utility.Vector3dVector(pts)
        pcd.estimate_normals(o3d.geometry.KDTreeSearchParamKNN(12))
        np.savez(pre_f, points=pts,
                 normals=np.asarray(pcd.normals))
        print(f"STAGE normals done: {len(pts)} pts ({time.time()-t0:.0f}s)")
        return 3

    d = np.load(pre_f)
    cloud = PointCloudData(points=d["points"], normals=d["normals"])

    # ---- stage 2: resumable, normal-partitioned iterative RANSAC
    if not regions_f.exists():
        if ransac_f.exists():
            with open(ransac_f, "rb") as f:
                state = pickle.load(f)
        else:
            parts = planes.normal_partitions(cloud)
            state = {"todo": [(k, v) for k, v in parts.items()], "regions": []}

        deadline = t0 + args.budget
        while state["todo"] and time.time() < deadline:
            name, idx = state["todo"][0]
            got = planes.ransac_partition(cloud, idx, cfg, deadline=deadline)
            used = np.concatenate([g.indices for g in got]) if got else \
                np.empty(0, dtype=int)
            left = np.setdiff1d(idx, used, assume_unique=False)
            state["regions"] += got
            if time.time() >= deadline and len(left) > \
                    max(int(len(idx) * cfg.residual_fraction),
                        cfg.min_plane_points):
                state["todo"][0] = (name, left)   # resume this partition
            else:
                state["todo"].pop(0)
            print(f"  partition {name}: +{len(got)} regions "
                  f"(total {len(state['regions'])})", flush=True)

        if state["todo"]:
            with open(ransac_f, "wb") as f:
                pickle.dump(state, f)
            print(f"STAGE ransac checkpoint: {len(state['regions'])} regions")
            return 3
        with open(regions_f, "wb") as f:
            pickle.dump(state["regions"], f)
        print(f"STAGE ransac done: {len(state['regions'])} regions")
        return 3

    # ---- stage 3a: classify + merge + filter
    merged_f = st / "merged.pkl"
    if not merged_f.exists():
        with open(regions_f, "rb") as f:
            regs = pickle.load(f)
        regs = classify.classify_regions(cloud, regs, cfg)
        regs = classify.merge_coplanar(cloud, regs, cfg)
        regs = classify.filter_regions(cloud, regs, cfg)
        with open(merged_f, "wb") as f:
            pickle.dump(regs, f)
        print(f"STAGE classify/merge done: {len(regs)} regions "
              f"({time.time()-t0:.0f}s)")
        return 3

    # ---- stage 3b: boundaries
    bounds_f = st / "bounds.pkl"
    if not bounds_f.exists():
        with open(merged_f, "rb") as f:
            regs = pickle.load(f)
        regs = boundary.extract_all_boundaries(cloud, regs, cfg)
        with open(bounds_f, "wb") as f:
            pickle.dump(regs, f)
        print(f"STAGE boundaries done ({time.time()-t0:.0f}s)")
        return 3

    # ---- stage 3c: assemble/export/score
    with open(bounds_f, "rb") as f:
        regs = pickle.load(f)
    elements = assemble.assemble_elements(cloud, regs, cfg)
    outputs = export.export_mesh(elements, out_base)
    outputs.append(export.export_sidecar(elements, out_base))
    try:
        outputs.append(export.export_ifc(elements, out_base))
    except Exception as e:
        print("IFC export failed:", e)
    rep = score.score_elements(cloud, elements, cfg)
    outputs.append(score.write_score(rep, out_base))
    outputs.append(qc.write_report(cloud, regs, elements, rep, out_base))
    print(rep.summary())
    print("ALL DONE")
    for p in outputs:
        print(" ", p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
