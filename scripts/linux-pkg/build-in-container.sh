#!/usr/bin/env bash
# Executado DENTRO do container (ver scripts/build_linux_packages.sh).
# Compila as dependências (Conan), o aplicativo Qt 6 + CLI e gera .deb, .tar.gz portátil e .AppImage.
set -euo pipefail

SRC=/src
BUILD="$SRC/build-linux-pkg"
DIST="$SRC/dist"
APPDIR="$BUILD/AppDir"
JOBS="${JOBS:-$(nproc)}"
TARGETS="${TARGETS:-all}"
APP_VERSION="${APP_VERSION:-}"

want_target() {
    local t="$1"
    [ "$TARGETS" = "all" ] && return 0
    case " $TARGETS " in
        *" $t "*) return 0 ;;
        *) return 1 ;;
    esac
}

cd "$SRC"
mkdir -p "$DIST"

echo "==> [1/5] Dependências (Conan 2, Release, libs estáticas)"
[ -f "$CONAN_HOME/profiles/default" ] || conan profile detect --force
mkdir -p "$CONAN_HOME/extensions/hooks"
cp "$SRC/scripts/linux-pkg/hook_linux_ortools.py" "$CONAN_HOME/extensions/hooks/"
conan install . \
    -s build_type=Release \
    -s compiler.cppstd=20 \
    -o "*:shared=False" \
    -c tools.build:jobs="$JOBS" \
    --build=missing \
    -of "$BUILD/conan"

TOOLCHAIN="$(find "$BUILD/conan" -name conan_toolchain.cmake | head -1)"
echo "Toolchain: $TOOLCHAIN"

echo "==> [2/5] Configuração e compilação CMake${APP_VERSION:+ (versão $APP_VERSION)}"
rm -rf "$BUILD/app/CMakeCache.txt" "$BUILD/app/CMakeFiles"
CMAKE_EXTRA_ARGS=()
if [ -n "$APP_VERSION" ]; then
    CMAKE_EXTRA_ARGS+=("-DAPP_VERSION=$APP_VERSION")
fi
cmake -S "$SRC" -B "$BUILD/app" -G Ninja \
    -DCMAKE_TOOLCHAIN_FILE="$TOOLCHAIN" \
    -DCMAKE_BUILD_TYPE=Release \
    -DBUILD_DESKTOP_GUI=ON \
    -DCMAKE_INSTALL_PREFIX=/usr \
    ${CMAKE_EXTRA_ARGS[@]+"${CMAKE_EXTRA_ARGS[@]}"}
cmake --build "$BUILD/app" -j "$JOBS"

if want_target deb; then
    echo "==> [3/5] Gerando pacote .deb via CPack"
    rm -f "$BUILD/app"/escalonador-horarios_*.deb "$DIST"/escalonador-horarios_*.deb
    (cd "$BUILD/app" && cpack -G DEB)
    cp "$BUILD/app"/escalonador-horarios_*.deb "$DIST/"
else
    echo "==> [3/5] Pulando geração de .deb (TARGETS=$TARGETS)"
fi

if want_target tarball || want_target appimage; then
    echo "==> [4/5] Preparando AppDir e deploy das bibliotecas/plugins Qt 6"
    rm -rf "$APPDIR"
    DESTDIR="$APPDIR" cmake --install "$BUILD/app"
    strip --strip-unneeded "$APPDIR/usr/bin/escalonadorHorarios" "$APPDIR/usr/bin/escalonador_solver_cli"

    # Garante que qmake6 seja encontrado pelo linuxdeploy-plugin-qt
    QMAKE=/usr/bin/qmake6 \
    EXTRA_QT_PLUGINS="svg;platforms;wayland-decoration-client;wayland-graphics-integration-client;wayland-shell-integration;xcbglintegrations" \
    linuxdeploy \
        --appdir "$APPDIR" \
        --executable "$APPDIR/usr/bin/escalonadorHorarios" \
        --desktop-file "$APPDIR/usr/share/applications/escalonadorHorarios.desktop" \
        --icon-file "$APPDIR/usr/share/icons/hicolor/scalable/apps/escalonadorHorarios.svg" \
        --plugin qt

    # Verifica explicitamente plugins SVG e offscreen/xcb essenciais
    SYS_QT_PLUGINS="/usr/lib/x86_64-linux-gnu/qt6/plugins"
    if [ ! -f "$APPDIR/usr/plugins/iconengines/libqsvgicon.so" ] && [ -f "$SYS_QT_PLUGINS/iconengines/libqsvgicon.so" ]; then
        mkdir -p "$APPDIR/usr/plugins/iconengines"
        cp "$SYS_QT_PLUGINS/iconengines/libqsvgicon.so" "$APPDIR/usr/plugins/iconengines/"
        linuxdeploy --appdir "$APPDIR" --library "$APPDIR/usr/plugins/iconengines/libqsvgicon.so"
    fi
    if [ ! -f "$APPDIR/usr/plugins/imageformats/libqsvg.so" ] && [ -f "$SYS_QT_PLUGINS/imageformats/libqsvg.so" ]; then
        mkdir -p "$APPDIR/usr/plugins/imageformats"
        cp "$SYS_QT_PLUGINS/imageformats/libqsvg.so" "$APPDIR/usr/plugins/imageformats/"
        linuxdeploy --appdir "$APPDIR" --library "$APPDIR/usr/plugins/imageformats/libqsvg.so"
    fi
    if [ ! -f "$APPDIR/usr/plugins/platforms/libqoffscreen.so" ] && [ -f "$SYS_QT_PLUGINS/platforms/libqoffscreen.so" ]; then
        mkdir -p "$APPDIR/usr/plugins/platforms"
        cp "$SYS_QT_PLUGINS/platforms/libqoffscreen.so" "$APPDIR/usr/plugins/platforms/"
        linuxdeploy --appdir "$APPDIR" --library "$APPDIR/usr/plugins/platforms/libqoffscreen.so"
    fi

    # Garante RPATH consistente nos plugins Qt copiados manualmente
    for so in "$APPDIR"/usr/plugins/*/*.so; do
        [ -f "$so" ] && patchelf --set-rpath '$ORIGIN/../../lib' "$so"
    done
    chmod +x "$APPDIR/usr/bin/escalonador_solver_cli"
else
    echo "==> [4/5] Pulando deploy Qt 6 (TARGETS=$TARGETS)"
fi

if want_target tarball; then
    echo "==> [5a/5] Montando pacote portátil .tar.gz"
    TAR_DIR="$DIST/escalonadorHorarios-linux-x86_64"
    rm -rf "$TAR_DIR" "$DIST/escalonadorHorarios-linux-x86_64.tar.gz"
    mkdir -p "$TAR_DIR/bin" "$TAR_DIR/lib" "$TAR_DIR/plugins"

    cp "$APPDIR/usr/bin/escalonadorHorarios" "$APPDIR/usr/bin/escalonador_solver_cli" "$TAR_DIR/bin/"
    patchelf --set-rpath '$ORIGIN/../lib' "$TAR_DIR/bin/escalonadorHorarios"
    cat > "$TAR_DIR/bin/qt.conf" <<'EOF'
[Paths]
Prefix = ..
Plugins = plugins
EOF

    cp -a "$APPDIR/usr/lib/"* "$TAR_DIR/lib/"
    cp -a "$APPDIR/usr/plugins/"* "$TAR_DIR/plugins/"
    cp -r "$APPDIR/usr/share/escalonadorHorarios/img" "$TAR_DIR/img"
    cp -r "$APPDIR/usr/share/escalonadorHorarios/examples" "$TAR_DIR/examples"

    cat > "$TAR_DIR/escalonadorHorarios" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "$DIR/bin/escalonadorHorarios" "$@"
EOF

    cat > "$TAR_DIR/escalonador_solver_cli" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "$DIR/bin/escalonador_solver_cli" "$@"
EOF
    chmod +x "$TAR_DIR/escalonadorHorarios" "$TAR_DIR/escalonador_solver_cli" \
             "$TAR_DIR/bin/escalonadorHorarios" "$TAR_DIR/bin/escalonador_solver_cli"

    cat > "$TAR_DIR/LEIA-ME.txt" <<'EOF'
Escalonador de Horários Escolares - versão Linux x86_64 (portátil)

Execute "./escalonadorHorarios" para abrir a interface gráfica.
Mantenha todas as pastas (bin, lib, plugins, img, examples) juntas.

Modo linha de comando:
  ./escalonadorHorarios --help
  ./escalonador_solver_cli --input examples/exemplo_instituicao.json --validate-only
EOF

    (cd "$DIST" && tar -czf escalonadorHorarios-linux-x86_64.tar.gz escalonadorHorarios-linux-x86_64)
fi

if want_target appimage; then
    echo "==> [5b/5] Gerando .AppImage"
    rm -f "$DIST/escalonadorHorarios-linux-x86_64.AppImage"
    ARCH=x86_64 appimagetool --no-appstream \
        "$APPDIR" \
        "$DIST/escalonadorHorarios-linux-x86_64.AppImage"
    chmod +x "$DIST/escalonadorHorarios-linux-x86_64.AppImage"
fi

echo "==> Pacotes gerados em dist/:"
ls -lh "$DIST"
