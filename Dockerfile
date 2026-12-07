FROM python:3.12-slim AS clip
COPY --from=denoland/deno:bin-2.9.8 /deno /usr/local/bin/deno
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg espeak fonts-dejavu-core && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY pyproject.toml .
COPY actualidad ./actualidad
RUN pip install --no-cache-dir '.[clip]'
COPY examples ./examples
ENTRYPOINT ["actualidad"]

FROM clip AS editorial
ARG TARGETARCH
RUN python - <<'PY'
import os
import shutil
import tarfile
from pathlib import Path
from urllib.request import urlopen

target = {"amd64": "linux-x64-baseline", "arm64": "linux-arm64"}[os.environ["TARGETARCH"]]
package = f"cli-{target}"
url = f"https://registry.npmjs.org/@opencode/{package}/-/{package}-2.4.5.tgz"
binary = Path("/usr/local/bin/opencode")
with urlopen(url, timeout=60) as response, tarfile.open(fileobj=response, mode="r|gz") as archive:
    for member in archive:
        if member.name == "package/bin/opencode" and member.isfile():
            with archive.extractfile(member) as source, binary.open("wb") as output:
                shutil.copyfileobj(source, output)
            break
    else:
        raise RuntimeError("The OpenCode package does not contain its executable")
binary.chmod(0o755)
PY

FROM clip
