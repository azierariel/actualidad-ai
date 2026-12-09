#!/usr/bin/env bash
set -euo pipefail

if [[ $# != 1 || ( $1 != --preview && $1 != --publish ) ]]; then
    printf 'Uso: bash home-corto.sh --preview | --publish\n' >&2
    exit 2
fi

cd "$(dirname "${BASH_SOURCE[0]}")"
base=$PWD
umask 077
exec 9>.lock
if ! flock -n 9; then
    printf 'Ya se está ejecutando el montaje de cortos.\n' >&2
    exit 1
fi
if ! grep -q '^FIREWORKS_API_KEY=.' .env; then
    printf 'Configura FIREWORKS_API_KEY en %s/.env.\n' "$base" >&2
    exit 1
fi

publish=()
if [[ $1 == --publish ]]; then
    output=$base/posts
    publish=(--confirm-publish)
else
    mkdir -p "$base/previews"
    output=$(mktemp -d "$base/previews/edicion.XXXXXX")
fi
mkdir -p "$output" "$base/cache"
printf '%s — %s en %s\n' "$(date -Is)" "$1" "$output"

exec docker run --rm --init --name actualidad-ai-corto --cpus 3 --memory 4g \
    --user "$(id -u):$(id -g)" --env-file "$base/.env" \
    --env HOME=/tmp --env HF_HOME=/cache \
    -v "$base/cache:/cache" -v "$output:/cortos" actualidad-ai:home \
    buscar-corto --channel UC_TneqvSfh-KsIyZMlJjVsQ --creative-commons-only \
    --editor-model 'fireworks-ai/accounts/fireworks/models/kimi-k3p1-pro#low' \
    --out /cortos "${publish[@]}" 'Ukraine'
