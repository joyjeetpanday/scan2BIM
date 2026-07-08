"""scan2mesh — point cloud to low-poly structural mesh pipeline.

Pipeline stages (mirrors ODA Scan-to-BIM architecture):
  1. ingest      — read LAS/LAZ, E57, PLY/PCD/XYZ into a normalized cloud
  2. preprocess  — voxel downsample, outlier removal, normals, up-axis
  3. planes      — iterative RANSAC planar region extraction + refinement
  4. classify    — floor / ceiling / wall / sloped-roof labeling and merging
  5. boundary    — 2D raster projection boundary polygonization + openings
  6. assemble    — extruded walls, slabs, opening subtraction -> mesh
  7. export      — glTF/OBJ/JSON, optional IFC4
  8. score       — geometric similarity scoring vs. the original cloud
"""

__version__ = "0.1.0"

from .types import PointCloudData, PlanarRegion, Element, PipelineConfig  # noqa: F401
