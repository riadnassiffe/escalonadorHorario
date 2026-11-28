#!/usr/bin/env bash
# Executado DENTRO do container (ver build_windows_cross.sh).
# Compila as dependências (Conan), o executável desktop Qt6 e monta o pacote portátil para Windows.
set -euo pipefail

SRC=/src
BUILD="$SRC/build-win-mingw"
DIST="$SRC/dist/escalonadorHorarios-windows-x64"
SYSROOT=/usr/x86_64-w64-mingw32/sys-root/mingw
JOBS="${JOBS:-$(nproc)}"

cd "$SRC"

echo "==> [1/4] Dependências (Conan, perfil MinGW cross)"
[ -f "$CONAN_HOME/profiles/default" ] || conan profile detect --force
mkdir -p "$CONAN_HOME/extensions/hooks"
cp "$SRC/scripts/windows-cross/hook_mingw_ortools.py" "$CONAN_HOME/extensions/hooks/"
conan install . \
    -pr:h profiles/windows-mingw-cross \
    -pr:b default \
    -c tools.build:jobs="$JOBS" \
    --build=missing \
    -of "$BUILD/conan"

TOOLCHAIN="$(find "$BUILD/conan" -name conan_toolchain.cmake | head -1)"
GEN_DIR="$(dirname "$TOOLCHAIN")"
echo "Toolchain: $TOOLCHAIN"

echo "==> [2/4] Configuração CMake"
rm -rf "$BUILD/app/CMakeCache.txt" "$BUILD/app/CMakeFiles"
cmake -S "$SRC" -B "$BUILD/app" -G Ninja \
    -DCMAKE_TOOLCHAIN_FILE="$TOOLCHAIN" \
    -DCMAKE_BUILD_TYPE=Release \
    -DBUILD_DESKTOP_GUI=ON \
    -DCMAKE_PREFIX_PATH="$GEN_DIR;$SYSROOT" \
    -DCMAKE_FIND_ROOT_PATH="$GEN_DIR;$SYSROOT" \
    -DZLIB_DIR="$GEN_DIR" \
    -DQt6_DIR="$SYSROOT/lib/cmake/Qt6" \
    -DQT_HOST_PATH=/usr \
    -DQT_HOST_PATH_CMAKE_DIR=/usr/lib64/cmake

echo "==> [3/4] Compilação"
cmake --build "$BUILD/app" -j "$JOBS"

echo "==> [4/4] Empacotamento em $DIST"
rm -rf "$DIST"
mkdir -p "$DIST"/{platforms,styles,imageformats,iconengines}
cp "$BUILD/app/escalonadorHorarios.exe" "$BUILD/app/escalonador_solver_cli.exe" "$DIST/"
x86_64-w64-mingw32-strip "$DIST"/*.exe

QTPLUG="$SYSROOT/lib/qt6/plugins"
cp "$QTPLUG/platforms/qwindows.dll" "$DIST/platforms/"
cp "$QTPLUG"/styles/*.dll "$DIST/styles/" 2>/dev/null || true
cp "$QTPLUG"/imageformats/{qsvg,qico,qjpeg,qgif}.dll "$DIST/imageformats/" 2>/dev/null || true
cp "$QTPLUG"/iconengines/qsvgicon.dll "$DIST/iconengines/"

# Resolve recursivamente as DLLs necessárias a partir do sysroot MinGW
declare -A SEEN
resolve() {
    local f="$1" dll
    for dll in $(x86_64-w64-mingw32-objdump -p "$f" | awk '/DLL Name:/ {print $3}'); do
        local key="${dll,,}"
        [ -n "${SEEN[$key]:-}" ] && continue
        SEEN[$key]=1
        local path
        path="$(find "$SYSROOT/bin" -maxdepth 1 -iname "$dll" | head -1)"
        if [ -n "$path" ]; then
            cp -n "$path" "$DIST/"
            resolve "$path"
        fi
    done
}
for f in "$DIST"/*.exe "$DIST"/*/*.dll; do resolve "$f"; done

cp -r "$SRC/img" "$DIST/img"
rm -f "$DIST"/img/kde_*.png
mkdir -p "$DIST/examples"
cp "$SRC"/examples/*.json "$DIST/examples/" 2>/dev/null || true

cat > "$DIST/qt.conf" <<'EOF'
[Paths]
Plugins = .
EOF

cat > "$DIST/LEIA-ME.txt" <<'EOF'
Escalonador de Horários Escolares - versão Windows x64 (portátil)

Execute "escalonadorHorarios.exe" para abrir a interface gráfica.
Mantenha todos os arquivos e pastas (DLLs, platforms, img, ...) junto do executável.

Modo linha de comando (a partir do Prompt/PowerShell):
  escalonadorHorarios.exe --help
  escalonador_solver_cli.exe <arquivo.json>
EOF

(cd "$SRC/dist" && rm -f escalonadorHorarios-windows-x64.zip && zip -qr escalonadorHorarios-windows-x64.zip escalonadorHorarios-windows-x64)
echo "Pacote: dist/escalonadorHorarios-windows-x64.zip"
ls -la "$DIST"
