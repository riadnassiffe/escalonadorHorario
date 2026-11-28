# Ambiente de compilação cruzada Linux -> Windows (MinGW-w64 + Qt6 + Conan 2)
FROM fedora:43

RUN dnf -y install --setopt=install_weak_deps=False \
        gcc gcc-c++ make cmake ninja-build git perl perl-FindBin perl-IPC-Cmd perl-File-Compare \
        autoconf automake libtool m4 patch diffutils which file findutils xz bzip2 unzip zip \
        python3 python3-pip pkgconf \
        mingw64-gcc mingw64-gcc-c++ mingw64-winpthreads-static mingw64-crt mingw64-headers \
        mingw64-qt6-qtbase mingw64-qt6-qtsvg mingw64-qt6-qttools mingw64-qt6-qttranslations \
        qt6-qtbase-devel qt6-qttools-devel \
        mingw64-zlib \
    && dnf clean all \
    && pip3 install --no-cache-dir "conan>=2.4,<3"

ENV CONAN_HOME=/conan
WORKDIR /src

# Evita que autotools com --prefix=/ (ex.: COIN-OR) encontrem arquivos .pc do host via //lib64/pkgconfig
RUN mv /usr/lib64/pkgconfig /usr/lib64/pkgconfig.host 2>/dev/null || true \
    && mv /usr/share/pkgconfig /usr/share/pkgconfig.host 2>/dev/null || true
