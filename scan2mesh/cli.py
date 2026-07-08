"""scan2mesh command-line interface.

Usage:
    scan2mesh run scan.las -o out/ [--ifc] [--inspect] [--voxel 0.03] ...
    scan2mesh score scan.las model.glb [--tolerance 0.05]
    scan2mesh synth out_dir/    # generate a synthetic test scene
"""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path


def _add_config_args(p: argparse.ArgumentParser) -> None:
    from .types import PipelineConfig
    d = PipelineConfig()
    p.add_argument("--voxel", type=float, default=d.voxel_size,
                   help=f"downsample voxel size in m (default {d.voxel_size})")
    p.add_argument("--ransac-dist", type=float, default=d.ransac_dist)
    p.add_argument("--min-plane-points", type=int, default=d.min_plane_points)
    p.add_argument("--max-planes", type=int, default=d.max_planes)
    p.add_argument("--min-region-area", type=float, default=d.min_region_area)
    p.add_argument("--raster-px", type=float, default=d.raster_px)
    p.add_argument("--min-opening-area", type=float, default=d.min_opening_area)
    p.add_argument("--wall-thickness", type=float,
                   default=d.default_wall_thickness)
    p.add_argument("--tolerance", type=float, default=d.score_tolerance,
                   help="scoring tolerance in m")
    p.add_argument("--no-up-fix", action="store_true",
                   help="disable automatic up-axis correction")


def _config_from_args(args) -> "PipelineConfig":
    from .types import PipelineConfig
    cfg = PipelineConfig()
    cfg.voxel_size = args.voxel
    cfg.ransac_dist = args.ransac_dist
    cfg.min_plane_points = args.min_plane_points
    cfg.max_planes = args.max_planes
    cfg.min_region_area = args.min_region_area
    cfg.raster_px = args.raster_px
    cfg.min_opening_area = args.min_opening_area
    cfg.default_wall_thickness = args.wall_thickness
    cfg.score_tolerance = args.tolerance
    cfg.fix_up_axis = not args.no_up_fix
    return cfg


def main(argv=None) -> int:
    logging.basicConfig(level=logging.INFO,
                        format="%(levelname)s %(name)s: %(message)s")
    ap = argparse.ArgumentParser(prog="scan2mesh")
    sub = ap.add_subparsers(dest="cmd", required=True)

    runp = sub.add_parser("run", help="run the full pipeline on a point cloud")
    runp.add_argument("input", help="point cloud (las/laz/e57/ply/pcd/xyz/pts)")
    runp.add_argument("-o", "--out", default="scan2mesh_out")
    runp.add_argument("--ifc", action="store_true", help="also export IFC4")
    runp.add_argument("--inspect", action="store_true",
                      help="write an HTML QC report with per-stage snapshots")
    runp.add_argument("--no-score", action="store_true")
    runp.add_argument("--labels", default=None,
                      help=".npy per-point semantic labels (from ML service)")
    _add_config_args(runp)

    scorep = sub.add_parser("score",
                            help="score an existing model against a cloud")
    scorep.add_argument("cloud")
    scorep.add_argument("model", help="glb/obj/ply mesh")
    scorep.add_argument("--tolerance", type=float, default=0.05)
    scorep.add_argument("--voxel", type=float, default=0.02)

    synthp = sub.add_parser("synth", help="generate a synthetic test scene")
    synthp.add_argument("out_dir")
    synthp.add_argument("--noise", type=float, default=0.005)
    synthp.add_argument("--density", type=float, default=1500.0,
                        help="points per m^2")

    args = ap.parse_args(argv)

    if args.cmd == "run":
        from . import pipeline
        cfg = _config_from_args(args)
        res = pipeline.run(args.input, args.out, cfg,
                           labels_path=args.labels, do_ifc=args.ifc,
                           do_score=not args.no_score, inspect=args.inspect)
        if res.score is not None:
            print("\n" + res.score.summary())
        print("\nOutputs:")
        for p in res.outputs:
            print(" ", p)
        return 0 if res.elements else 2

    if args.cmd == "score":
        import trimesh
        from . import ingest, score as score_mod
        from .types import PipelineConfig
        cfg = PipelineConfig()
        cfg.score_tolerance = args.tolerance
        cloud = ingest.load_cloud(args.cloud, voxel=args.voxel)
        loaded = trimesh.load(args.model)
        mesh = loaded.to_mesh() if hasattr(loaded, "to_mesh") else loaded
        rep = score_mod.score_mesh(cloud, mesh, cfg)
        print(rep.summary())
        return 0

    if args.cmd == "synth":
        from . import synthetic
        out = synthetic.generate_apartment(Path(args.out_dir),
                                           noise=args.noise,
                                           density=args.density)
        print(f"Wrote {out}")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
