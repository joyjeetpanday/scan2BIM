# ML segmentation service (optional)

Mirrors ODA's architecture: the geometric pipeline is fully functional
without this service; when available it labels each point wall / floor /
ceiling / other, which (a) pre-filters furniture before plane extraction and
(b) enables false-opening rejection.

## Run (CPU, heuristic backend — plumbing test only)

```bash
docker build -t scan2mesh-ml ml_service/
docker run -p 8901:8901 scan2mesh-ml
```

## Use with the pipeline

```bash
python -m scan2mesh.ml_client scan.las labels.npy --url http://localhost:8901
scan2mesh run scan.las -o out/ --labels labels.npy
```

## Real model (PTv3, cloud GPU)

1. Rent any CUDA GPU (RunPod / Modal / Lambda).
2. `pip install pointcept` (see https://github.com/Pointcept/Pointcept) and
   grab a Point Transformer V3 checkpoint trained on S3DIS (or fine-tune on
   S3DIS + ScanNet v2 for better generalization than ODA's own dataset).
3. Implement `_ptv3_labels` in `server.py` following your checkpoint's
   config, set `S2M_BACKEND=ptv3` and `S2M_CHECKPOINT=/path/to.pth`.
4. The HTTP contract stays identical, so the pipeline needs no changes.

Protocol: `POST /segment` with raw little-endian float32 `(N,3)` bytes;
response is raw int64 `(N,)` labels (0=other 1=wall 2=floor 3=ceiling).
