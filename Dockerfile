FROM python:3.11-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OMP_NUM_THREADS=1
WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 libgomp1 libportaudio2 \
    && rm -rf /var/lib/apt/lists/*

COPY webcam_demo/requirements.txt webcam_demo/requirements-api.txt ./
RUN python -m pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.7.1+cpu \
    && python -m pip install --no-cache-dir -r requirements-api.txt \
    && python -m pip check

COPY webcam_demo/camera.py webcam_demo/tsl_inference.py webcam_demo/tsl_preprocess.py ./
COPY webcam_demo/webcam_api.py webcam_demo/webcam_client.html ./
COPY webcam_demo/model/metadata.json webcam_demo/model/model.torchscript.pt ./model/

ENV MPLCONFIGDIR=/tmp/matplotlib
USER 10001:10001
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "webcam_api:app", "--host", "0.0.0.0", "--port", "8000", "--ws", "websockets", "--ws-max-size", "300000", "--ws-max-queue", "1", "--ws-per-message-deflate", "false"]
