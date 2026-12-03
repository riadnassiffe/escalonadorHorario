#!/usr/bin/env bash
# Compila e empacota a versão Linux x86_64 via Docker (Ubuntu 24.04 + Conan 2 + Qt 6).
# Uso:
#   ./scripts/build_linux_packages.sh --version 0.9          # Gera todos (.AppImage, .tar.gz, .deb) na versão 0.9
#   ./scripts/build_linux_packages.sh -v 0.9 deb             # Gera apenas o .deb na versão 0.9
#   ./scripts/build_linux_packages.sh appimage tarball       # Gera apenas os formatos informados (versão padrão do CMake)
# Saída em dist/:
#   - dist/escalonadorHorarios-linux-x86_64.AppImage
#   - dist/escalonadorHorarios-linux-x86_64.tar.gz (e dist/escalonadorHorarios-linux-x86_64/)
#   - dist/escalonador-horarios_<versão>_amd64.deb
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IMAGE=escalonador-linux-pkg:latest
CONAN_CACHE="${CONAN_LINUX_CACHE:-$HOME/.cache/escalonador-conan-linux}"
APP_VERSION="${APP_VERSION:-}"
TARGET_LIST=()

while [ $# -gt 0 ]; do
    case "$1" in
        -v|--version)
            if [ $# -lt 2 ] || [ -z "${2:-}" ]; then
                echo "Erro: $1 requer um número de versão (ex.: --version 0.9)" >&2
                exit 1
            fi
            APP_VERSION="$2"
            shift 2
            ;;
        --version=*)
            APP_VERSION="${1#*=}"
            if [ -z "$APP_VERSION" ]; then
                echo "Erro: --version requer um número de versão (ex.: --version=0.9)" >&2
                exit 1
            fi
            shift
            ;;
        -h|--help)
            echo "Uso: $0 [--version <versão>] [deb] [tarball] [appimage]"
            exit 0
            ;;
        *)
            TARGET_LIST+=("$1")
            shift
            ;;
    esac
done

if [ ${#TARGET_LIST[@]} -eq 0 ]; then
    TARGETS="all"
else
    TARGETS="${TARGET_LIST[*]}"
fi

mkdir -p "$CONAN_CACHE"
DOCKER_BUILDKIT="${DOCKER_BUILDKIT:-0}" docker build -t "$IMAGE" "$ROOT/scripts/linux-pkg"

docker run --rm \
    -u "$(id -u):$(id -g)" \
    -e HOME=/tmp \
    -e JOBS="${JOBS:-$(nproc)}" \
    -e TARGETS="$TARGETS" \
    -e APP_VERSION="$APP_VERSION" \
    -v "$ROOT":/src \
    -v "$CONAN_CACHE":/conan \
    "$IMAGE" bash /src/scripts/linux-pkg/build-in-container.sh
