#!/usr/bin/env bash
set -euo pipefail

if (( $# < 1 || $# > 2 )) || [[ -z "$1" || ( $# == 2 && $2 != --preview ) ]]; then
    printf 'Uso: bash scripts/cloud-corto.sh "tema" [--preview]\n' >&2
    exit 2
fi

cd "$(dirname "${BASH_SOURCE[0]}")/.."
if ! command -v sbx >/dev/null; then
    printf 'Instala sbx (https://docs.docker.com/ai/sandboxes/install/) y ejecuta sbx login.\n' >&2
    exit 1
fi
cloud=(sbx --cloud --no-input)
"${cloud[@]}" ls >/dev/null

key=${YOUTUBE_API_KEY:-}
if [[ -z "$key" && -f .env ]]; then
    key=$(awk '/^YOUTUBE_API_KEY=/{ value=substr($0, index($0, "=")+1) } END { print value }' .env)
    key=${key%$'\r'}
    key=${key#\"}
    key=${key%\"}
    key=${key#\'}
    key=${key%\'}
fi
if [[ -z "$key" ]]; then
    printf 'Configura YOUTUBE_API_KEY en .env o en el entorno.\n' >&2
    exit 1
fi

staging=$(mktemp -d)
sandbox_to_remove=
cleanup() {
    rm -f -- "$staging/project.tar" "$staging/youtube.env"
    rmdir -- "$staging"
    if [[ -n "$sandbox_to_remove" ]]; then
        "${cloud[@]}" rm --force "$sandbox_to_remove" || printf 'No se pudo eliminar %s.\n' "$sandbox_to_remove" >&2
    fi
}
trap cleanup EXIT
(umask 077; printf 'YOUTUBE_API_KEY=%s\n' "$key" > "$staging/youtube.env")
unset key
tar -cf "$staging/project.tar" .dockerignore Dockerfile pyproject.toml actualidad/*.py examples/*.json

sandbox="actualidad-$(date -u +%Y%m%d)-${staging##*.}"
remote=/home/agent/workspace/actualidad
cpus=2
memory=4g
target=clip
editor_network=()
args=(youtube --out /output/youtube.json -- "$1")
if (( $# == 2 )); then
    cpus=4
    memory=8g
    target=editorial
    editor_network=(
        --allow-network 'registry.npmjs.org:443' --allow-network 'api.fireworks.ai:443'
        --allow-network 'models.dev:443' --allow-network 'models.opencode.ai:443'
        --allow-network 'us.aws.cdn.hf.co:443'
    )
    args=(buscar-corto --out /output
        --editor-model fireworks-ai/accounts/fireworks/models/deepseek-v4p1-flash-1017 -- "$1")
fi
"${cloud[@]}" create --name "$sandbox" --cpus "$cpus" --memory "$memory" --ttl 2h --on-timeout delete \
    --allow-network 'auth.docker.io:443' --allow-network 'registry-1.docker.io:443' \
    --allow-network 'production.cloudfront.docker.com:443' \
    --allow-network 'docker-images-prod.6aa30f8b08e16409b46e0173d6de2f56.r2.cloudflarestorage.com:443' \
    --allow-network 'deb.debian.org:80' \
    --allow-network 'pypi.org:443' --allow-network 'files.pythonhosted.org:443' \
    --allow-network 'www.googleapis.com:443' --allow-network 'youtubei.googleapis.com:443' \
    --allow-network 'www.youtube.com:443' --allow-network '*.googlevideo.com:443' \
    --allow-network 'huggingface.co:443' --allow-network '*.hf.co:443' \
    --allow-network '*.xethub.hf.co:443' "${editor_network[@]}" shell
sandbox_to_remove=$sandbox
if [[ "$target" == editorial ]]; then
    "${cloud[@]}" exec "$sandbox" sh -eu -c '
        if [ -z "${FIREWORKS_API_KEY:-}" ] || [ ! -r "${SSL_CERT_FILE:-}" ]; then
            printf "Configura el secreto de Docker Cloud con FIREWORKS_API_KEY antes de montar cortos.\n" >&2
            exit 1
        fi
    '
fi
"${cloud[@]}" exec "$sandbox" mkdir -p "$remote/project" "$remote/output"
"${cloud[@]}" cp "$staging/project.tar" "$sandbox:$remote/project.tar"
"${cloud[@]}" exec "$sandbox" tar -xf "$remote/project.tar" -C "$remote/project"
"${cloud[@]}" exec "$sandbox" docker build --target "$target" -t actualidad-ai "$remote/project"

status=0
"${cloud[@]}" exec --env-file "$staging/youtube.env" "$sandbox" bash -eu -c '
    output=$1
    target=$2
    shift 2
    options=()
    if [[ "$target" == editorial ]]; then
        export NO_PROXY="${NO_PROXY:+$NO_PROXY,}.youtube.com,youtubei.googleapis.com,.googlevideo.com"
        export no_proxy="$NO_PROXY"
        options=(--env FIREWORKS_API_KEY --env HTTP_PROXY --env HTTPS_PROXY --env NO_PROXY
            --env http_proxy --env https_proxy --env no_proxy --env NODE_USE_ENV_PROXY=1
            --env SSL_CERT_FILE=/run/cloud-ca.pem --env NODE_EXTRA_CA_CERTS=/run/cloud-ca.pem
            -v "$SSL_CERT_FILE:/run/cloud-ca.pem:ro")
    fi
    docker run --rm --env YOUTUBE_API_KEY -v "$output:/output" "${options[@]}" actualidad-ai "$@"
' bash "$remote/output" "$target" "${args[@]}" || status=$?

mkdir -p work
if ! "${cloud[@]}" cp "$sandbox:$remote/output" "work/$sandbox"; then
    sandbox_to_remove=
    printf 'No se pudo copiar la salida de %s:%s/output.\n' "$sandbox" "$remote" >&2
    exit 1
fi
printf 'Resultados: work/%s\n' "$sandbox"
exit "$status"
