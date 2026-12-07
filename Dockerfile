FROM python:3.12-slim
COPY --from=denoland/deno:bin-2.9.8 /deno /usr/local/bin/deno
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg espeak fonts-dejavu-core && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY pyproject.toml .
COPY actualidad ./actualidad
RUN pip install --no-cache-dir '.[clip]'
COPY examples ./examples
ENTRYPOINT ["actualidad"]
