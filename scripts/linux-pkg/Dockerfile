# Ambiente de compilação e empacotamento Linux x86_64 (Ubuntu 24.04 + Qt 6 + Conan 2 + AppImage)
FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential gcc g++ cmake ninja-build pkg-config git perl \
        autoconf automake libtool m4 patch diffutils file findutils \
        xz-utils bzip2 unzip curl ca-certificates python3 python3-venv \
        patchelf dpkg-dev fakeroot squashfs-tools desktop-file-utils librsvg2-bin \
        qt6-base-dev qt6-base-dev-tools qmake6 qt6-svg-dev libqt6svg6 qt6-wayland \
        libgl1-mesa-dev libegl1-mesa-dev libxkbcommon-dev \
    && rm -rf /var/lib/apt/lists/*

RUN python3 -m venv /opt/conan-venv \
    && /opt/conan-venv/bin/pip install --no-cache-dir "conan>=2.4,<3" \
    && chmod -R a+rX /opt/conan-venv

# Ferramentas AppImage extraídas (permite execução dentro do Docker sem FUSE)
RUN mkdir -p /tmp/appimage-tools && cd /tmp/appimage-tools \
    && curl -fsSL -o linuxdeploy.AppImage \
        "https://github.com/linuxdeploy/linuxdeploy/releases/download/continuous/linuxdeploy-x86_64.AppImage" \
    && curl -fsSL -o linuxdeploy-plugin-qt.AppImage \
        "https://github.com/linuxdeploy/linuxdeploy-plugin-qt/releases/download/continuous/linuxdeploy-plugin-qt-x86_64.AppImage" \
    && curl -fsSL -o appimagetool.AppImage \
        "https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage" \
    && chmod +x *.AppImage \
    && ./linuxdeploy.AppImage --appimage-extract && mv squashfs-root /opt/linuxdeploy \
    && ./linuxdeploy-plugin-qt.AppImage --appimage-extract && mv squashfs-root /opt/linuxdeploy-plugin-qt \
    && ./appimagetool.AppImage --appimage-extract && mv squashfs-root /opt/appimagetool \
    && ln -sf /opt/linuxdeploy/AppRun /usr/local/bin/linuxdeploy \
    && ln -sf /opt/linuxdeploy-plugin-qt/AppRun /usr/local/bin/linuxdeploy-plugin-qt \
    && ln -sf /opt/appimagetool/AppRun /usr/local/bin/appimagetool \
    && chmod -R a+rX /opt/linuxdeploy /opt/linuxdeploy-plugin-qt /opt/appimagetool \
    && rm -rf /tmp/appimage-tools

ENV PATH="/opt/conan-venv/bin:${PATH}"
ENV CONAN_HOME=/conan
ENV APPIMAGE_EXTRACT_AND_RUN=1

WORKDIR /src
