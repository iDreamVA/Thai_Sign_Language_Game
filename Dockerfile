FROM python:3.11-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OMP_NUM_THREADS=1
WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 libgomp1 libportaudio2 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN python -m pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.7.1+cpu \
    && python -m pip install --no-cache-dir -r requirements.txt \
    && python -m pip check

COPY app.py ./
COPY --chown=10001:10001 progress.json ./
COPY backend/ ./backend/
COPY web/static/ ./web/static/
COPY webcam_demo/camera.py webcam_demo/sign_catalog.py webcam_demo/tsl_inference.py webcam_demo/tsl_preprocess.py ./webcam_demo/
COPY bundle/tsl51_finger_geometry_bundle/metadata.json bundle/tsl51_finger_geometry_bundle/model.torchscript.pt bundle/tsl51_finger_geometry_bundle/tsl51_user_per_class.csv ./bundle/tsl51_finger_geometry_bundle/

ENV MPLCONFIGDIR=/tmp/matplotlib
USER 10001:10001
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
