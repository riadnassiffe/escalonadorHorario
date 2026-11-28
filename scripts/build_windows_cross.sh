#!/usr/bin/env bash
# Compila a versão desktop para Windows x64 a partir do Linux (cross-compile MinGW-w64 via Docker).
# Uso: ./scripts/build_windows_cross.sh
# Saída: dist/escalonadorHorarios-windows-x64/ e dist/escalonadorHorarios-windows-x64.zip
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IMAGE=escalonador-win-cross:latest
CONAN_CACHE="${CONAN_MINGW_CACHE:-$HOME/.cache/escalonador-conan-mingw}"

mkdir -p "$CONAN_CACHE"
DOCKER_BUILDKIT="${DOCKER_BUILDKIT:-0}" docker build -t "$IMAGE" "$ROOT/scripts/windows-cross"

docker run --rm \
    -u "$(id -u):$(id -g)" \
    -e HOME=/tmp \
    -e JOBS="${JOBS:-$(nproc)}" \
    -v "$ROOT":/src \
    -v "$CONAN_CACHE":/conan \
    "$IMAGE" bash /src/scripts/windows-cross/build-in-container.sh
