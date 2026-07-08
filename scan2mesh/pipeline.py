"""End-to-end pipeline orchestration."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

import numpy as np

from .types import PointCloudData, PipelineConfig, Element, PlanarRegion
from . import ingest, preprocess, planes, classify, boundary, assemble, export, score

log = logging.getLogger(__name__)


class PipelineResult:
    def __init__(self):
        self.cloud: Optional[PointCloudData] = None
        self.regions: list[PlanarRegion] = []
        self.elements: list[Element] = []
        self.score = None
        self.outputs: list[Path] = []


def run(input_path: str | Path, out_dir: str | Path,
        cfg: Optional[PipelineConfig] = None,
        labels_path: Optional[str] = None,
        do_ifc: bool = False, do_score: bool = True,
        inspect: bool = False) -> PipelineResult:
    cfg = cfg or PipelineConfig()
    input_path = Path(input_path)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_base = out_dir / input_path.stem
    res = PipelineResult()

    # 0. ingest (streaming voxel-thin for big formats)
    cloud = ingest.load_cloud(input_path, voxel=cfg.voxel_size)
    if labels_path:
        labels = np.load(labels_path)
        if len(labels) == len(cloud):
            cloud.labels = labels
        else:
            log.warning("labels length %d != cloud %d — ignoring",
                        len(labels), len(cloud))

    # 1. preprocess
    cloud, _R = preprocess.preprocess(cloud, cfg, already_thinned=True)
    res.cloud = cloud

    # 2. planar regions
    regions = planes.extract_planar_regions(cloud, cfg)

    # 2b. classify + merge + filter
    regions = classify.classify_regions(cloud, regions, cfg)
    regions = classify.merge_coplanar(cloud, regions, cfg)
    regions = classify.filter_regions(cloud, regions, cfg)

    # 2c. boundaries
    regions = boundary.extract_all_boundaries(cloud, regions, cfg)
    res.regions = regions

    # 3. BIM assembly
    elements = assemble.assemble_elements(cloud, regions, cfg)
    res.elements = elements
    if not elements:
        log.error("No elements recognized — nothing to export.")
        return res

    # 4. export
    res.outputs += export.export_mesh(elements, out_base)
    res.outputs.append(export.export_sidecar(elements, out_base))
    if do_ifc:
        try:
            res.outputs.append(export.export_ifc(elements, out_base))
        except Exception as e:
            log.error("IFC export failed (ifcopenshell installed?): %s", e)

    # 5. score
    if do_score:
        res.score = score.score_elements(cloud, elements, cfg)
        res.outputs.append(score.write_score(res.score, out_base))

    # 6. QC report
    if inspect:
        from . import qc
        res.outputs.append(qc.write_report(cloud, regions, elements,
                                           res.score, out_base))
    return res
