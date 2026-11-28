/**
 * @file win_console.cpp
 * @brief Suporte ao modo linha de comando no executável GUI do Windows.
 *
 * O executável desktop é linkado no subsistema WINDOWS (sem janela de console).
 * Quando executado a partir de um terminal com argumentos (--cli, --test, --help...),
 * reconecta stdout/stderr ao console do processo pai.
 */

#ifdef _WIN32
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>
#include <cstdio>
#include <iostream>

void attachParentConsoleIfAny() {
    if (AttachConsole(ATTACH_PARENT_PROCESS)) {
        FILE* f = nullptr;
        f = freopen("CONOUT$", "w", stdout);
        f = freopen("CONOUT$", "w", stderr);
        f = freopen("CONIN$", "r", stdin);
        (void)f;
        SetConsoleOutputCP(CP_UTF8);
        std::ios::sync_with_stdio(true);
        std::cout.clear();
        std::cerr.clear();
        std::cin.clear();
    }
}
#endif
