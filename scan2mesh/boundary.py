"""Stage 2c — boundary recognition via 2D raster projection (ODA's approach:
project region points onto the plane, rasterize, extract contours in image
space, simplify, map back to 3D). Interior holes in wall rasters become
candidate openings (windows/doors).
"""
from __future__ import annotations

import logging

import cv2
import numpy as np

from .types import PointCloudData, PlanarRegion, PipelineConfig

log = logging.getLogger(__name__)

UP = np.array([0.0, 0.0, 1.0])


def _plane_basis(r: PlanarRegion) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    n = r.normal / np.linalg.norm(r.normal)
    if r.kind in ("floor", "ceiling"):          # top-down projection
        u = np.array([1.0, 0.0, 0.0])
        u = u - (u @ n) * n
    else:                                       # side view: u horizontal
        u = np.cross(UP, n)
        if np.linalg.norm(u) < 1e-6:
            u = np.array([1.0, 0.0, 0.0])
    u /= np.linalg.norm(u)
    v = np.cross(n, u)
    return u, v, n


def _simplify(contour_pts: np.ndarray, tol_px: float) -> np.ndarray:
    approx = cv2.approxPolyDP(contour_pts.astype(np.float32), tol_px, True)
    return approx.reshape(-1, 2)


def _snap_rectilinear(poly: np.ndarray, snap_deg: float) -> np.ndarray:
    """Snap near-axis-aligned edges to the two dominant directions.

    Estimates the dominant angle from the longest edges, rotates, snaps edges
    whose direction is within snap_deg of an axis, then reconstructs vertices
    as intersections of consecutive snapped edge lines.
    """
    if len(poly) < 4:
        return poly
    edges = np.roll(poly, -1, axis=0) - poly
    lengths = np.linalg.norm(edges, axis=1)
    angles = np.degrees(np.arctan2(edges[:, 1], edges[:, 0])) % 90.0
    dom = np.deg2rad(np.average(angles, weights=lengths ** 2))
    # work in rotated frame where dominant direction is x
    c, s = np.cos(-dom), np.sin(-dom)
    Rm = np.array([[c, -s], [s, c]])
    p = poly @ Rm.T
    e = np.roll(p, -1, axis=0) - p
    ang = np.degrees(np.arctan2(e[:, 1], e[:, 0]))
    lines = []  # (point, direction) per edge, possibly snapped
    for i in range(len(p)):
        a = ang[i] % 180.0
        mid = 0.5 * (p[i] + p[(i + 1) % len(p)])
        if min(a, 180 - a) < snap_deg:
            lines.append((mid, np.array([1.0, 0.0])))
        elif abs(a - 90) < snap_deg:
            lines.append((mid, np.array([0.0, 1.0])))
        else:
            d = e[i] / (np.linalg.norm(e[i]) + 1e-12)
            lines.append((mid, d))
    # rebuild vertices from consecutive line intersections
    out = []
    m = len(lines)
    for i in range(m):
        (p1, d1), (p2, d2) = lines[i - 1], lines[i]
        A = np.column_stack([d1, -d2])
        if abs(np.linalg.det(A)) < 1e-9:
            out.append(p[i])
            continue
        t = np.linalg.solve(A, p2 - p1)
        out.append(p1 + t[0] * d1)
    out = np.array(out)
    # drop degenerate/duplicate vertices
    keep = np.linalg.norm(np.roll(out, -1, axis=0) - out, axis=1) > 1e-6
    out = out[keep]
    return out @ Rm  # rotate back


def _detect_openings(img: np.ndarray, outer_contour: np.ndarray,
                     poly_px: np.ndarray, px: float, mn: np.ndarray,
                     cfg: PipelineConfig) -> list[np.ndarray]:
    """Openings = void components inside the wall's convex extent.

    Interior voids are windows; voids touching the bottom edge are doors
    (a door reaches the floor, so it is a notch in the outer contour, not a
    hole). Voids touching the left/right/top of the wall extent are just the
    wall's real boundary shape — ignored.
    """
    filled = np.zeros_like(img)
    hull = cv2.convexHull(outer_contour)
    cv2.fillPoly(filled, [hull], 255)
    voids = cv2.bitwise_and(filled, cv2.bitwise_not(img))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(voids, connectivity=4)

    x0, y0, wpx, hpx = cv2.boundingRect(hull)
    openings: list[np.ndarray] = []
    hull_area = cv2.contourArea(hull)
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if area * px * px < cfg.min_opening_area:
            continue
        if area > cfg.opening_max_area_frac * hull_area:
            continue
        if min(w, h) * px < cfg.min_opening_dim:
            continue
        margin = 3
        touches_left = x <= x0 + margin
        touches_right = x + w >= x0 + wpx - margin
        touches_top = y + h >= y0 + hpx - margin      # image y grows downward:
        touches_bottom = y <= y0 + margin             # row y0 = min v = bottom
        # NB: raster row index corresponds to +v; for walls v points up, so
        # low row index = low height. cv2 y axis == our v axis here because we
        # rasterized ij[:,1] from v directly.
        if touches_left or touches_right or touches_top:
            continue
        comp = (lab == i).astype(np.uint8) * 255
        cnts, _ = cv2.findContours(comp, cv2.RETR_EXTERNAL,
                                   cv2.CHAIN_APPROX_SIMPLE)
        if not cnts:
            continue
        c = max(cnts, key=cv2.contourArea)
        hp = _simplify(c.reshape(-1, 2), max(cfg.simplify_tol / px, 1.0))
        if len(hp) < 3:
            continue
        if touches_bottom:
            # door: keep a small sill so the hole stays interior-safe;
            # assembly subtracts it with shapely difference anyway
            pass
        openings.append(hp * px + mn)
    return openings


def extract_boundary(cloud: PointCloudData, r: PlanarRegion,
                     cfg: PipelineConfig) -> bool:
    """Fill r.polygon2d / r.holes2d / r.basis / r.origin. False if degenerate."""
    pts = cloud.points[r.indices]
    u, v, n = _plane_basis(r)
    origin = pts.mean(axis=0)
    rel = pts - origin
    xy = np.column_stack([rel @ u, rel @ v])

    px = cfg.raster_px
    mn = xy.min(axis=0) - 2 * px
    mx = xy.max(axis=0) + 2 * px
    size = np.maximum(((mx - mn) / px).astype(int) + 1, 8)
    if size[0] * size[1] > 40_000_000:
        px = float(np.sqrt((mx - mn).prod() / 30_000_000))
        size = np.maximum(((mx - mn) / px).astype(int) + 1, 8)

    img = np.zeros((size[1], size[0]), dtype=np.uint8)
    ij = ((xy - mn) / px).astype(int)
    img[ij[:, 1], ij[:, 0]] = 255

    k = cfg.morph_close_px
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    img = cv2.morphologyEx(img, cv2.MORPH_CLOSE, kernel)
    img = cv2.morphologyEx(img, cv2.MORPH_OPEN,
                           cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))

    contours, hierarchy = cv2.findContours(img, cv2.RETR_CCOMP,
                                           cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return False
    # outer contour with the largest area
    outer_ids = [i for i in range(len(contours)) if hierarchy[0][i][3] == -1]
    areas = [cv2.contourArea(contours[i]) for i in outer_ids]
    best = outer_ids[int(np.argmax(areas))]
    if cv2.contourArea(contours[best]) * px * px < 0.05:
        return False

    tol_px = max(cfg.simplify_tol / px, 1.0)
    poly_px = _simplify(contours[best].reshape(-1, 2), tol_px)
    if len(poly_px) < 3:
        return False
    poly = poly_px * px + mn
    if cfg.rectilinear_snap_deg > 0 and r.kind in ("floor", "ceiling"):
        try:
            snapped = _snap_rectilinear(poly, cfg.rectilinear_snap_deg)
            if len(snapped) >= 3:
                poly = snapped
        except Exception:
            pass

    holes = _detect_openings(img, contours[best], poly_px, px, mn, cfg) \
        if r.kind == "wall" else []

    r.polygon2d = poly
    r.holes2d = holes
    r.basis = np.vstack([u, v, n])
    r.origin = origin
    return True


def extract_all_boundaries(cloud: PointCloudData, regions: list[PlanarRegion],
                           cfg: PipelineConfig) -> list[PlanarRegion]:
    out = []
    for r in regions:
        try:
            if extract_boundary(cloud, r, cfg):
                out.append(r)
        except Exception as e:  # keep pipeline alive on a single bad region
            log.warning("boundary failed for a %s region: %s", r.kind, e)
    n_open = sum(len(r.holes2d) for r in out)
    log.info("Boundaries: %d regions polygonized, %d candidate openings",
             len(out), n_open)
    return out
