# scan2mesh — Point Cloud → BIM pipeline with similarity scoring

An open reimplementation of the pipeline shown in ODA's Scan-to-BIM Demo 1:
take a raw laser-scan point cloud and automatically reconstruct the building
structure — floors, ceilings, walls with openings (doors/windows), sloped
roofs — as a low-poly mesh (glTF/OBJ) and an IFC4 BIM model. Every run ends
with a **similarity score**: a percentage measuring how faithful the
reconstruction is to the original point cloud.

## Pipeline (mirrors the ODA demo stage-for-stage)

| Demo stage | Module | Method |
|---|---|---|
| Load point cloud | `ingest.py` | LAS/LAZ (streamed + voxel-thinned, handles multi-GB files in bounded memory), PLY/PCD/XYZ/PTS, E57 (optional pye57) |
| Stage 1 — Semantic segmentation (optional, ML) | `ml_service/` + `ml_client.py` | Separate Docker+Python HTTP service, exactly like ODA's. Labels wall/floor/ceiling/other; pipeline pre-filters clutter when labels are provided. Fully optional. |
| Stage 2 — Planar region calculation | `preprocess.py`, `planes.py` | Downsample, outlier removal, normals; **normal-partitioned iterative RANSAC** (subsample-detect, full-set score) + DBSCAN connected-component splitting (deliberate oversegmentation, like ODA's supervoxels) |
| Stage 2 — Boundary recognition | `boundary.py` | ODA's key trick: project region points to the plane, rasterize to a 2D occupancy image (top-down for slabs, side-view for walls), OpenCV morphology + contours, Douglas-Peucker, rectilinear snapping; back-project to 3D |
| Stage 3 — BIM object recognition | `classify.py`, `assemble.py` | Fixed rule sequence: floors → walls → floor/wall linking (walls snapped to floor/ceiling levels) → roofs → openings (interior voids = windows, floor-touching voids = doors); wall thickness estimated from opposing parallel face pairs |
| Output — Export to IFC | `export.py` | glTF (.glb) + OBJ + JSON sidecar; IFC4 via ifcopenshell (`IfcProject → Site → Building → Storey → IfcWall/IfcSlab/IfcRoof`) |
| **Scoring** | `score.py` | See below |
| QC | `qc.py` | `--inspect` writes an HTML report with per-stage snapshots + colored region PLY |

## Install

```bash
pip install -e .            # core (numpy, laspy, opencv, shapely, trimesh, scipy)
pip install open3d ifcopenshell   # strongly recommended
pip install pye57           # optional E57 support
```

## Usage

```bash
# full pipeline
scan2mesh run scan.las -o out/ --ifc --inspect

# tune for scan resolution (voxel = working resolution, tolerance >= ~2x voxel)
scan2mesh run scan.las -o out/ --voxel 0.03 --tolerance 0.06

# score any existing model against a cloud
scan2mesh score scan.las model.glb --tolerance 0.05

# generate a synthetic ground-truth test scene
scan2mesh synth scene/

# with ML segmentation (optional; see ml_service/README.md)
python -m scan2mesh.ml_client scan.las labels.npy --url http://localhost:8901
scan2mesh run scan.las -o out/ --labels labels.npy
```

For very large scans in time/memory-limited environments, see
`examples/resumable_ingest.py` and `examples/staged_run.py` (checkpointed,
resumable execution of the same pipeline).

## The similarity score

Distance-based, two directions, reported as percentages at a tolerance τ:

* **Precision** — sample points uniformly on the reconstructed surfaces and
  measure distance to the nearest scan point. Far samples = hallucinated
  geometry.
* **Completeness** — for scan points near any recognized structural plane,
  measure distance to the model. Far points = structure we missed.
  (Furniture/clutter is excluded on purpose — the pipeline is *supposed* to
  drop it.)
* **Similarity score = F1** (harmonic mean) of the two.
* Also reported: whole-cloud coverage (incl. furniture), RMSE / mean / p95.

Scoring compares against the *scan-visible face surfaces* of each element;
wall/slab thickness is a modeling convention the scanner never saw.

## Validation results

| Scene | Points (raw) | Working res | Tolerance | Precision | Completeness | **Similarity** |
|---|---|---|---|---|---|---|
| Synthetic 2-room apartment (door + window) | 260 k | 2.5 cm | 5 cm | 99.9% | 100% | **100.0%** |
| K2 Shyam House (handheld SLAM scan) | 34.2 M | 3 cm | 6 cm | 93.7% | 75.2% | **83.4%** |
| K2 Event venue (271 M pts, 188×168 m hall) | 271 M | 10 cm | 15 cm | 84.1% | 51.7% | **64.0%** |

The synthetic scene recovers exactly 1 floor, 1 ceiling, 5 walls, and both
openings. The house recovers 25 walls / 9 floors / 5 ceilings / 12 openings.
The venue's completeness is bounded by its enormous steel-truss roof — a
lattice, not planes; this is the known failure mode ODA also documents
(non-planar structure needs operator review).

## Architecture notes

Deliberately mirrors ODA's two-system design: the geometric core has **no ML
dependency** — the ML segmentation service is a separate Docker container
speaking plain HTTP, an accuracy upgrade rather than a requirement. Known
limitations (shared with ODA): closed doors are geometrically invisible,
heavy occlusion yields incomplete walls, curved walls and multi-storey
linking are out of scope.

## Tests

```bash
python -m pytest tests/    # 8 tests: per-stage + end-to-end on synthetic scene
```
