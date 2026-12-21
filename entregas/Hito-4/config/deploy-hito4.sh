#!/usr/bin/env bash
# Despliegue controlado del Hito 4 desde GHCR.
# No modifica volúmenes ni infraestructura. Solo sustituye los tres contenedores.
set -euo pipefail

: "${IMAGE_TAG:?IMAGE_TAG es obligatorio}"

compose=(docker compose -f compose.yaml -f compose.deploy.yaml)
tag_file=".hito4-current-tag"
previous_file=".hito4-previous-tag"

health_ok() {
  local i
  for i in $(seq 1 60); do
    if curl -fsS http://localhost:8001/health >/dev/null 2>&1 \
      && curl -fsS http://localhost:8002/health >/dev/null 2>&1 \
      && curl -fsS http://localhost:8501/_stcore/health >/dev/null 2>&1; then
      return 0
    fi
    sleep 2
  done
  return 1
}

deploy_tag() {
  local tag="$1"
  IMAGE_TAG="$tag" "${compose[@]}" pull sites charging frontend
  IMAGE_TAG="$tag" "${compose[@]}" up -d --no-build sites charging frontend
}

rollback() {
  echo "Deploy failed; attempting rollback" >&2
  if [ -f "$previous_file" ]; then
    previous="$(cat "$previous_file")"
    printf '%s\n' "$previous" > "$tag_file"
    deploy_tag "$previous" || true
    health_ok || true
    echo "Rollback attempted to ${previous}" >&2
  else
    echo "No previous tag available for rollback" >&2
  fi
  exit 1
}

if [ -f "$tag_file" ]; then
  cp "$tag_file" "$previous_file"
fi
printf '%s\n' "$IMAGE_TAG" > "$tag_file"

if ! deploy_tag "$IMAGE_TAG"; then
  rollback
fi

if ! health_ok; then
  rollback
fi

echo "Deployed ${IMAGE_TAG} and health checks passed"
