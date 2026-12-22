FROM python:3.12-slim

# ffmpeg is needed to merge video+audio and to make MP3s
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    DOWNLOAD_DIR=/app/downloads

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY bot ./bot

RUN useradd --create-home --shell /usr/sbin/nologin bot \
    && mkdir -p /app/downloads \
    && chown -R bot:bot /app

USER bot

CMD ["python", "-m", "bot"]
