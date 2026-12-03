#!/usr/bin/env bash
# Compila e empacota a versão Linux x86_64 via Docker (Ubuntu 24.04 + Conan 2 + Qt 6).
# Uso:
#   ./scripts/build_linux_packages.sh                    # Gera todos (.AppImage, .tar.gz, .deb)
#   ./scripts/build_linux_packages.sh appimage tarball   # Gera apenas os formatos informados
# Saída em dist/:
#   - dist/escalonadorHorarios-linux-x86_64.AppImage
#   - dist/escalonadorHorarios-linux-x86_64.tar.gz (e dist/escalonadorHorarios-linux-x86_64/)
#   - dist/escalonador-horarios_1.0.0_amd64.deb
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IMAGE=escalonador-linux-pkg:latest
CONAN_CACHE="${CONAN_LINUX_CACHE:-$HOME/.cache/escalonador-conan-linux}"
TARGETS="${*:-all}"

mkdir -p "$CONAN_CACHE"
DOCKER_BUILDKIT="${DOCKER_BUILDKIT:-0}" docker build -t "$IMAGE" "$ROOT/scripts/linux-pkg"

docker run --rm \
    -u "$(id -u):$(id -g)" \
    -e HOME=/tmp \
    -e JOBS="${JOBS:-$(nproc)}" \
    -e TARGETS="$TARGETS" \
    -v "$ROOT":/src \
    -v "$CONAN_CACHE":/conan \
    "$IMAGE" bash /src/scripts/linux-pkg/build-in-container.sh
