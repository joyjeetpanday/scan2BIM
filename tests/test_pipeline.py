"""Test suite: per-stage unit tests on the synthetic apartment + end-to-end."""
import json
from pathlib import Path

import numpy as np
import pytest

from scan2mesh import synthetic, ingest, preprocess, planes, classify, boundary
from scan2mesh import assemble, export, score, pipeline
from scan2mesh.types import PipelineConfig


@pytest.fixture(scope="session")
def scene(tmp_path_factory):
    d = tmp_path_factory.mktemp("scene")
    synthetic.generate_apartment(d, noise=0.004, density=1200)
    cloud, truth = synthetic.load_synthetic(d)
    return d, cloud, truth


@pytest.fixture(scope="session")
def cfg():
    c = PipelineConfig()
    c.voxel_size = 0.025
    return c


@pytest.fixture(scope="session")
def processed(scene, cfg):
    _, cloud, truth = scene
    cloud, _ = preprocess.preprocess(cloud, cfg)
    return cloud, truth


@pytest.fixture(scope="session")
def regions(processed, cfg):
    cloud, truth = processed
    regs = planes.extract_planar_regions(cloud, cfg)
    regs = classify.classify_regions(cloud, regs, cfg)
    regs = classify.merge_coplanar(cloud, regs, cfg)
    regs = classify.filter_regions(cloud, regs, cfg)
    regs = boundary.extract_all_boundaries(cloud, regs, cfg)
    return cloud, truth, regs


def test_ingest_ply(scene):
    d, cloud, _ = scene
    assert len(cloud) > 50_000
    assert cloud.points.shape[1] == 3


def test_up_axis_detection():
    rng = np.random.default_rng(0)
    pts = rng.uniform([0, 0, 0], [10, 8, 2.7], (10000, 3))
    assert preprocess.detect_up_axis(pts) == "z"
    assert preprocess.detect_up_axis(pts[:, [2, 0, 1]]) == "x"


def test_plane_detection_recall(regions):
    cloud, truth, regs = regions
    # every ground-truth structural plane should be found
    kinds = [r.kind for r in regs]
    assert kinds.count("floor") >= 1
    assert kinds.count("ceiling") >= 1
    assert kinds.count("wall") >= truth["n_walls"]


def test_floor_polygon_iou(regions, cfg):
    import shapely.geometry as sg
    cloud, truth, regs = regions
    floors = [r for r in regs if r.kind == "floor"]
    assert floors
    poly = sg.Polygon()
    for f in floors:
        poly = poly.union(sg.Polygon(f.to_world(f.polygon2d)[:, :2]))
    gt = sg.box(0, 0, 8, 4)
    iou = poly.intersection(gt).area / poly.union(gt).area
    assert iou > 0.90, f"floor IoU too low: {iou:.3f}"


def test_opening_detection(regions):
    cloud, truth, regs = regions
    walls = [r for r in regs if r.kind == "wall"]
    n_openings = sum(len(r.holes2d) for r in walls)
    assert n_openings >= 2, "door + window should both be detected"


def test_scoring_sane(regions, cfg):
    cloud, truth, regs = regions
    elems = assemble.assemble_elements(cloud, regs, cfg)
    rep = score.score_elements(cloud, elems, cfg)
    assert rep.similarity_pct > 80, rep.summary()
    assert 0 <= rep.precision_pct <= 100
    assert 0 <= rep.completeness_pct <= 100


def test_end_to_end(scene, tmp_path, cfg):
    d, _, truth = scene
    res = pipeline.run(d / "apartment.ply", tmp_path, cfg, inspect=True)
    kinds = [e.kind for e in res.elements]
    assert kinds.count("floor") >= 1
    assert kinds.count("ceiling") >= 1
    assert kinds.count("wall") >= 5
    # total floor area within 15% of truth
    floor_area = sum(e.area for e in res.elements if e.kind == "floor")
    assert abs(floor_area - truth["footprint_area"]) / truth["footprint_area"] < 0.15
    out = {p.suffix for p in res.outputs}
    assert ".glb" in out and ".obj" in out and ".json" in out
    assert any(p.name.endswith(".qc.html") for p in res.outputs)
    assert res.score is not None and res.score.similarity_pct > 80


def test_scene_generator_truth(scene):
    d, _, truth = scene
    assert truth["n_walls"] == 5
    assert len(truth["openings"]) == 2
