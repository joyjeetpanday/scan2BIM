# Optional ML segmentation service (mirrors ODA's Docker+Python server).
# CPU image runs the heuristic backend; for PTv3 use a CUDA base image and
# install pointcept + a checkpoint (see README.md).
FROM python:3.10-slim

RUN pip install --no-cache-dir fastapi uvicorn numpy open3d

WORKDIR /app
COPY server.py .

ENV S2M_BACKEND=heuristic
EXPOSE 8901
CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8901"]
