"""--inspect QC report: a single self-contained HTML file with per-stage
top-down/side-view snapshots (SVG scatter, no heavy deps) plus stats, and
colored PLY snapshots of the segmented regions.
"""
from __future__ import annotations

import logging
from pathlib import Path

import numpy as np

from .types import PointCloudData, PlanarRegion, Element

log = logging.getLogger(__name__)

_KIND_COLOR = {"floor": "#2840aa", "ceiling": "#e6c83c", "wall": "#c83c8c",
               "roof": "#aa5a28", "unknown": "#888888"}


def _svg_scatter(pts2d: np.ndarray, colors: list[str], w=760, h=560,
                 polys: list[tuple[np.ndarray, str]] = ()) -> str:
    if len(pts2d) == 0:
        return "<svg/>"
    mn, mx = pts2d.min(axis=0), pts2d.max(axis=0)
    span = np.maximum(mx - mn, 1e-6)
    s = min((w - 20) / span[0], (h - 20) / span[1])

    def tx(p):
        return 10 + (p[:, 0] - mn[0]) * s, h - 10 - (p[:, 1] - mn[1]) * s

    xs, ys = tx(pts2d)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
             f'style="background:#fafafa;border:1px solid #ddd">']
    step = max(1, len(pts2d) // 12000)
    for i in range(0, len(pts2d), step):
        parts.append(f'<circle cx="{xs[i]:.1f}" cy="{ys[i]:.1f}" r="1" '
                     f'fill="{colors[i]}"/>')
    for poly, color in polys:
        px, py = tx(poly)
        d = " ".join(f"{a:.1f},{b:.1f}" for a, b in zip(px, py))
        parts.append(f'<polygon points="{d}" fill="none" stroke="{color}" '
                     f'stroke-width="2"/>')
    parts.append("</svg>")
    return "".join(parts)


def write_region_ply(cloud: PointCloudData, regions: list[PlanarRegion],
                     path: Path) -> None:
    """Colored PLY of region inliers (random color per region)."""
    rng = np.random.default_rng(3)
    pts, cols = [], []
    for r in regions:
        c = rng.integers(40, 255, 3)
        pts.append(cloud.points[r.indices])
        cols.append(np.tile(c, (len(r.indices), 1)))
    if not pts:
        return
    pts = np.vstack(pts)
    cols = np.vstack(cols).astype(np.uint8)
    with open(path, "wb") as f:
        f.write((
            "ply\nformat binary_little_endian 1.0\n"
            f"element vertex {len(pts)}\n"
            "property float x\nproperty float y\nproperty float z\n"
            "property uchar red\nproperty uchar green\nproperty uchar blue\n"
            "end_header\n").encode())
        rec = np.zeros(len(pts), dtype=[("xyz", "<f4", 3), ("rgb", "u1", 3)])
        rec["xyz"] = pts
        rec["rgb"] = cols
        f.write(rec.tobytes())


def write_report(cloud: PointCloudData, regions: list[PlanarRegion],
                 elements: list[Element], score_rep, out_base: Path) -> Path:
    html = ["<html><head><meta charset='utf-8'><title>scan2mesh QC</title>",
            "<style>body{font-family:sans-serif;max-width:820px;margin:2em auto}"
            "h2{border-bottom:1px solid #ccc}</style></head><body>",
            f"<h1>scan2mesh QC report — {out_base.name}</h1>"]

    if score_rep is not None:
        html.append(f"<h2>Similarity score: {score_rep.similarity_pct:.1f}%</h2>"
                    f"<pre>{score_rep.summary()}</pre>")

    # raw cloud top-down
    pts = cloud.points
    sub = pts[:: max(1, len(pts) // 40000)]
    html.append("<h2>1 — Raw cloud (top-down)</h2>")
    html.append(_svg_scatter(sub[:, :2], ["#666"] * len(sub)))

    # regions colored by kind, with polygons
    html.append("<h2>2 — Planar regions by class + boundary polygons "
                "(top-down)</h2>")
    rpts, rcols, polys = [], [], []
    for r in regions:
        p = cloud.points[r.indices]
        p = p[:: max(1, len(p) // 4000)]
        rpts.append(p)
        rcols += [_KIND_COLOR.get(r.kind, "#888")] * len(p)
        if r.polygon2d is not None:
            polys.append((r.to_world(r.polygon2d)[:, :2],
                          _KIND_COLOR.get(r.kind, "#888")))
    if rpts:
        html.append(_svg_scatter(np.vstack(rpts)[:, :2], rcols, polys=polys))
    html.append("<p>" + " ".join(
        f'<span style="color:{c}">■ {k}</span>' for k, c in _KIND_COLOR.items())
        + "</p>")

    # side view
    html.append("<h2>3 — Side view (x-z)</h2>")
    if rpts:
        allr = np.vstack(rpts)
        html.append(_svg_scatter(allr[:, [0, 2]], rcols))

    # elements table
    html.append("<h2>4 — Recognized elements</h2><table border=1 "
                "cellpadding=4 style='border-collapse:collapse'>"
                "<tr><th>#</th><th>type</th><th>area m²</th>"
                "<th>openings</th><th>points</th></tr>")
    for i, e in enumerate(elements):
        html.append(f"<tr><td>{i}</td><td>{e.kind}</td><td>{e.area:.2f}</td>"
                    f"<td>{len(e.openings)}</td>"
                    f"<td>{e.meta.get('n_points', '')}</td></tr>")
    html.append("</table>")

    ply_path = out_base.parent / (out_base.name + ".regions.ply")
    write_region_ply(cloud, regions, ply_path)
    html.append(f"<p>Colored region snapshot: <code>{ply_path.name}</code> "
                "(open in CloudCompare/MeshLab)</p></body></html>")

    p = out_base.parent / (out_base.name + ".qc.html")
    p.write_text("".join(html))
    log.info("Wrote %s", p)
    return p
