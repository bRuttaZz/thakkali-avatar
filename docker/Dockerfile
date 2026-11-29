FROM python:3.13-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends fonts-unifont libtk8.6 xvfb xauth curl \
 && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir pillow flask
WORKDIR /work
