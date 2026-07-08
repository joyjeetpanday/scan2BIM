"""Client for the optional ML segmentation service.

Usage:
    python -m scan2mesh.ml_client scan.las labels.npy --url http://localhost:8901
Then:
    scan2mesh run scan.las -o out/ --labels labels.npy
"""
from __future__ import annotations

import argparse
import sys
import urllib.request

import numpy as np


def segment_remote(points: np.ndarray, url: str,
                   chunk: int = 2_000_000) -> np.ndarray:
    labels = np.empty(len(points), dtype=np.int64)
    for s in range(0, len(points), chunk):
        block = points[s:s + chunk].astype("<f4").tobytes()
        req = urllib.request.Request(url.rstrip("/") + "/segment", data=block,
                                     headers={"Content-Type":
                                              "application/octet-stream"})
        with urllib.request.urlopen(req, timeout=600) as resp:
            labels[s:s + chunk] = np.frombuffer(resp.read(), dtype="<i8")
    return labels


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cloud")
    ap.add_argument("out_npy")
    ap.add_argument("--url", default="http://localhost:8901")
    ap.add_argument("--voxel", type=float, default=0.02,
                    help="must match the voxel used in 'scan2mesh run'")
    args = ap.parse_args(argv)

    from . import ingest
    cloud = ingest.load_cloud(args.cloud, voxel=args.voxel)
    labels = segment_remote(cloud.points, args.url)
    np.save(args.out_npy, labels)
    print(f"Wrote {args.out_npy}: {len(labels)} labels "
          f"(wall {int((labels == 1).sum())}, floor {int((labels == 2).sum())}, "
          f"ceiling {int((labels == 3).sum())}, other {int((labels == 0).sum())})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
