# SubForge: Whisper transcription + styled subtitle burning (Gradio UI on port 7861)
#
#   docker build -t subforge .
#   docker run -p 7861:7861 -v subforge-models:/models -v subforge-data:/data subforge
#
# /models caches the Whisper and ai4bharat models (downloaded on first use, several GB);
# /data holds jobs, custom presets, logs and preview caches.
# For an NVIDIA GPU build, pass --build-arg TORCH_INDEX=https://download.pytorch.org/whl/cu126
# and run with --gpus all.

FROM python:3.10-slim-bookworm

ARG TORCH_INDEX=https://download.pytorch.org/whl/cpu

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_NO_CACHE=1 \
    UV_SYSTEM_PYTHON=1

# ffmpeg (Debian's build has libass with HarfBuzz, needed for Devanagari shaping), fontconfig for libass,
# and a compiler for fairseq's C extensions
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg fontconfig build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.12.5 /uv /usr/local/bin/uv

WORKDIR /app
COPY requirements.txt .
# Torch first from the chosen index (CPU by default, avoiding multi-GB CUDA wheels), then everything else
RUN uv pip install --index-url "$TORCH_INDEX" "torch==$(sed -n 's/^torch==//p' requirements.txt)" \
    && uv pip install -r requirements.txt \
    && apt-get purge -y build-essential && apt-get autoremove -y

COPY . .

RUN useradd --create-home --uid 1000 app \
    && AI4B="$(python -c "import importlib.util, os; print(os.path.dirname(importlib.util.find_spec('ai4bharat').origin))")" \
    && cp -R "$AI4B/transliteration/transformer/models" /opt/ai4bharat-seed \
    && install -m 755 docker/entrypoint.sh /usr/local/bin/subforge-entrypoint \
    && mkdir -p /models/ai4bharat /data \
    && ln -s /models/ai4bharat /home/app/.AI4Bharat_Xlit_Models \
    && python -c "from subtitler import fonts; fonts.ensure_previews()" \
    && chown -R app:app /models /data /app/resources/fonts/previews

USER app

ENV HOME=/home/app \
    XDG_CACHE_HOME=/models \
    SUBFORGE_DATA_DIR=/data \
    GRADIO_SERVER_NAME=0.0.0.0 \
    GRADIO_ANALYTICS_ENABLED=False \
    PORT=7861

VOLUME ["/models", "/data"]
EXPOSE 7861

HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
    CMD python -c "import urllib.request,os; urllib.request.urlopen(f'http://127.0.0.1:{os.environ[\"PORT\"]}/', timeout=4)"

ENTRYPOINT ["subforge-entrypoint"]
CMD ["python", "app.py"]
