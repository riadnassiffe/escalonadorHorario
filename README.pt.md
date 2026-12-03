# Escalonador Horários Escolares

Sistema completo de geração, edição e otimização de grades horárias escolares e universitárias, estruturado sobre um núcleo matemático compartilhado em **C++20** (`scheduler_core`) com múltiplos motores de otimização (**Google OR-Tools CP-SAT**, **HiGHS**, **SCIP**, **NVIDIA cuOpt** e **Heurística Construtiva Gulosa**), disponível em três interfaces:

1. **Aplicação Desktop (`escalonadorHorarios`)** — Interface gráfica nativa em **Qt 6** com suporte a execução em modo CLI.
2. **CLI Headless (`escalonador_solver_cli`)** — Binário leve sem dependência de Qt para automação, filas e workers.
3. **Plataforma Web (`web/`)** — Sistema multiusuário com **FastAPI**, **PostgreSQL**, **Redis**, **Celery** e **React 19 + TypeScript + Tailwind CSS**.

```mermaid
flowchart LR
    CORE["scheduler_core (C++20)"] --> GUI["escalonadorHorarios (Qt 6 Desktop / CLI)"]
    CORE --> CLI["escalonador_solver_cli (Headless CLI)"]
    CLI --> WORKER["Celery Worker (Python)"]
    WORKER <--> INFRA["Redis & PostgreSQL"]
    INFRA <--> API["FastAPI Backend (Python)"]
    API <--> WEB["React 19 Frontend (TypeScript)"]
```

### Documentação Complementar
- [Modelo Matemático (`modelo.md`)](modelo.md) — Formulação completa, variáveis, restrições (R1–R11), função objetivo e matriz de rastreabilidade.
- [Requisitos do Sistema (`requisitos.md`)](requisitos.md) — Requisitos funcionais, não-funcionais e regras acadêmicas.
- [Interface Gráfica Desktop (`ui.md`)](ui.md) — Detalhamento dos menus, temas, diálogos e visualização interativa em Qt 6.
- [Plataforma Web (`web/README.md`)](web/README.md) — Guia de desenvolvimento local e implantação da versão Web.
- [Roadmap de Internacionalização (`I18N_ROADMAP.md`)](I18N_ROADMAP.md) — Arquitetura de catálogos JSON, governança e plano das Fases 1–4.

---

## 🖼️ Prévia da Interface

| Janela Principal e Grade Semanal | Diálogo de Otimização e Solvers |
| :---: | :---: |
| ![Janela Principal](img/kde_mainwindow.png) | ![Diálogo de Otimização](img/kde_optimize_dialog.png) |
| **Editor de Professor** | **Editor de Turma e Slots Letivos** |
| ![Editor de Professor](img/kde_prof_dialog.png) | ![Editor de Turma](img/kde_turma_dialog.png) |

---

## 🚀 Características Principais e Modelo Matemático

1. **Slots Letivos Configuráveis com Precisão de 1 Minuto**
   - Linha do tempo contínua em minutos inteiros a partir da meia-noite (`[0, 1440)`, `MINUTES_PER_DAY = 1440`).
   - Cada turma $g$ e dia letivo $d$ define sua sequência ordenada de slots $\mathcal{K}_{g,d}$ com intervalos semiabertos $[t^{ini}_{g,d,k}, t^{fim}_{g,d,k})$ e durações arbitrárias (ex.: 42, 45, 50, 60 min), exigindo correspondência exata com a duração da aula ($\Delta_{g,d,k} = \ell_a$).
   - **Intervalos implícitos**: qualquer lacuna entre o término de um slot e o início do próximo representa automaticamente um intervalo de recreio ou almoço, sem ser penalizada como janela de turma.
   - Checagem de sobreposição em tempo real por interseção de intervalos, suportando turmas com grades distintas e desalinhadas.

2. **Regimes Anuais e Semestrais (Otimização Multi-Semestre)**
   - Suporte nativo a disciplinas **Anuais** e **Semestrais** (1º e 2º semestres).
   - Quatro escopos de otimização: `TODAS_SEM_FILTRO`, `SEMESTRE_1`, `SEMESTRE_2` e `AMBOS_INTEGRADO`.
   - Sincronização automática de disciplinas anuais entre o 1º e o 2º semestre (`sincronizar_anuais_entre_semestres`), permitindo que disciplinas semestrais compartilhem os mesmos horários e salas em semestres distintos sem conflito.

3. **Preferências e Regras Docentes**
   - Disponibilidade contínua por dia da semana ($\mathcal{V}_{p,d}$) e carga horária máxima diária ($M_{p,d}$).
   - **Preferência semanal por dia**: notas inteiras $\omega_{p,d} \in \{0, 1, \dots, 10\}$ de Segunda a Sexta, com dois modelos de penalidade configuráveis (`POR_DIA_TRABALHADO` e `POR_MINUTO_AULA`).
   - **Turnos pretendidos** ($\pi_{p,d,h} \in \{0, 1\}$ para `MANHA`, `TARDE`, `NOITE`) e **aversão individual a janelas** ($\alpha_p \in \{0, \dots, 10\}$).

4. **Sala Teórica Fixa por Turma e Salas Alternativas**
   - Cada turma mantém a mesma sala teórica durante toda a semana (pré-definida no cadastro ou escolhida automaticamente pelo solver via variáveis binárias $z_{g,r}$).
   - Precedência de salas alternativas explícitas para laboratórios e atividades especiais sem alterar a sala-base da turma.

5. **Restrições Rígidas e Opcionais (R1–R11)**
   - **R1**: Alocação única de cada aula ($\sum_{c \in \mathcal{C}_a} x_{a,c} = 1$).
   - **R2–R4**: Não sobreposição real de professores, turmas e salas (`AddNoOverlap` no CP-SAT e cliques temporais no MILP).
   - **R5–R8**: Sala teórica fixa ($z_{g,r}$), carga máxima diária docente ($M_{p,d}$), preservação de aulas fixadas manualmente (*pinning*) e sincronização de disciplinas anuais entre semestres.
   - **R9 (Opcional)**: Preenchimento integral dos slots letivos da turma (`preenchimento_integral_jornada`).
   - **R10 (Opcional)**: Limite diário de aulas da mesma disciplina por turma (`distribuir_disciplinas_na_semana`).
   - **R11 (Configurável)**: Agrupamento em blocos consecutivos (`exigir_aulas_consecutivas_rigido` como restrição rígida ou apenas como termo de benefício na função objetivo).

6. **Função Objetivo Multicritério (7 Critérios) e Warm Start**
   $$\min Z = \lambda_J\, J_{min} + \lambda_D\, D_{prof} + \lambda_P\, P_{hora} + \lambda_W\, W + 10\,\lambda_T\, T_{prof} + \lambda_G\, J_{G,min} - 50\,\lambda_C\, C_{consec}$$
   - $J_{min}$ (`lambda_janelas`, padrão `8`): Janelas ociosas dos professores em minutos reais (ponderadas por $\alpha_p$).
   - $D_{prof}$ (`lambda_dias`, padrão `5`): Concentração das aulas em menos dias presenciais.
   - $P_{hora}$ (`lambda_preferencias`, padrão `3`): Respeito às preferências de faixas horárias.
   - $W$ (`lambda_preferencia_dias`, padrão `7`): Priorização dos dias preferidos pelos professores.
   - $T_{prof}$ (`lambda_preferencia_turnos`, padrão `8`): Respeito aos turnos pretendidos pelos professores.
   - $J_{G,min}$ (`lambda_lacunas_turma`, padrão `2`): Minimização de lacunas internas nos slots das turmas em minutos.
   - $C_{consec}$ (`lambda_aulas_consecutivas`, padrão `8`): Benefício subtrativo por agrupar aulas consecutivas no mesmo turno.
   - **Warm Start (`usar_distribuicao_como_entrada`)**: Utiliza a grade atual em tela como solução inicial (*hint* / solução primal) para acelerar e guiar a reotimização.

7. **Interface Interativa (Desktop & Web) e Exportação de Relatórios**
   - **Desktop Qt 6**: 4 perspectivas de visualização (Turma, Professor, Sala, Visão Geral), edição manual (mover, trocar/*swap*, alterar sala, alocar manualmente, fixar/*pin*), busca em tempo real, 4 temas visuais (incluindo Escuro Moderno) e exportação em **HTML**, **CSV** e **JSON**.
   - **Plataforma Web**: gerenciamento multi-projetos, edição por *drag-and-drop*, execução assíncrona em fila com progresso em tempo real, autenticação JWT com recuperação de senha e **Portal do Professor**.

---

## ⚙️ Motores de Otimização (Solvers)

| Chave (`OptimizationConfig`) | Flag CLI (`escalonadorHorarios`) | Paradigma / Descrição |
| :--- | :--- | :--- |
| `CP_SAT` *(padrão)* | `--cpsat` | **Google OR-Tools CP-SAT** — Programação por restrições exata com `AddNoOverlap` e Warm Start via `AddHint`. |
| `HIGHS` | `--highs` | **HiGHS** — Solver MILP nativo de alta performance com matriz esparsa e Warm Start. |
| `SCIP` | `--scip` | **SCIP** — Programação inteira mista e por restrições (Branch-and-Cut) via API C nativa com Warm Start. |
| `CUOPT` | `--cuopt` | **NVIDIA cuOpt** — Otimização acelerada por GPU via `libcuopt.so` + exportação automática de `grade_cuopt_model.mps` (com fallback automático para HiGHS integrado caso a GPU/biblioteca não esteja presente). |
| `GREEDY_HEURISTIC` | `--greedy` | **Heurística Construtiva Gulosa** — Resolução rápida por prioridades e grau de restrição, útil para diagnósticos ou semente inicial. |
| `MILP` | `--milp` | Alias de compatibilidade para formulação MILP (HiGHS/SCIP). |

**Controles de Execução e Recursos:**
- **Tempo limite**: configurável em segundos (`--time-limit <SEG>`) ou ilimitado (`sem_limite_tempo`).
- **Memória RAM**: teto configurável em MB (`--max-memory <MB>`, padrão `2048` MB) ou irrestrito (`--unlimited-memory`).
- **Paralelismo**: número de threads configurável (`num_threads`, padrão `4`).

---

## 📦 Pré-requisitos, Bibliotecas e Ferramentas de Compilação

O arquivo [`conanfile.txt`](conanfile.txt) declara diretamente apenas `or-tools/9.15` e `nlohmann_json/3.12.0`. Todas as demais ferramentas e bibliotecas de sistema, interface gráfica, solvers ou plataforma Web precisam estar disponíveis no ambiente conforme a tabela abaixo:

| Ferramenta / Biblioteca | Versão | Onde é usada | Origem |
| :--- | :--- | :--- | :--- |
| **GCC (`gcc` / `g++`)** *(ou Clang / MSVC)* | GCC 11+ / Clang 14+ / MSVC 2022 | Compilação C++20 do núcleo, CLI e GUI | Sistema |
| **CMake** | `3.20+` | Configuração do build C++ | Sistema |
| **Ninja** *(ou Make)* | `1.10+` | Sistema de compilação rápida | Sistema |
| **pkg-config** | Atual | Localização de bibliotecas C/C++ | Sistema |
| **Conan** | `2.x` (`>=2.4`) | Gerenciador de pacotes C++ (`or-tools/9.15`, `nlohmann_json/3.12.0`) | `pip` / `uv` |
| **HiGHS** | `1.12+` | Solver MILP nativo (`highs::highs`, `Highs.h`) | Conan *(transitivo)* ou instalação manual |
| **SCIP** | `10.0+` | Solver MILP/CP nativo (`scip::scip`, `scip/scip.h`) | Conan *(transitivo)* ou instalação manual |
| **Qt 6** (`Core`, `Gui`, `Widgets`, `Svg`) | `6.5+` | Interface Gráfica Desktop (`BUILD_DESKTOP_GUI=ON`) | Sistema *(dispensável com `-DBUILD_DESKTOP_GUI=OFF`)* |
| **uv** | Atual | Gerenciamento de ambientes Python (Web Backend e scripts cuOpt/CVXPY) | Instalador oficial / `pip` |
| **Python** | `3.12` (Web) / `>=3.14` (scripts GPU) | Backend Web, Conan e scripts auxiliares | Sistema / `uv` |
| **Node.js & npm** | Node `20+` / npm `10+` | Frontend Web (`web/frontend`) | Sistema |
| **PostgreSQL** | `16` | Banco de dados da Plataforma Web | Sistema ou Docker |
| **Redis** | `7` | Broker e cache das filas Celery na Plataforma Web | Sistema ou Docker |
| **Docker & Docker Compose** | Atual | Stack Web em containers, cross-compile Windows e container cuOpt | Opcional |
| **NVIDIA cuOpt (`libcuopt.so` / CUDA 13)** | `26.10+` | Aceleração em GPU NVIDIA (fallback automático para HiGHS se ausente) | Opcional |
| **Doxygen** | Atual | Geração da documentação HTML da API C++ ([`Doxyfile`](Doxyfile)) | Opcional |

### Instalação Rápida por Plataforma

#### Ubuntu / Debian (Linux)
```bash
# Compilação C++20 + Interface Gráfica Qt 6:
sudo apt update && sudo apt install -y build-essential gcc g++ cmake ninja-build pkg-config git python3 python3-pip qt6-base-dev libqt6svg6

# Gerenciadores Conan 2 e uv:
pip install --user conan uv
# (Alternativa oficial para o uv: curl -LsSf https://astral.sh/uv/install.sh | sh)

# Plataforma Web local (caso não use Docker para PostgreSQL 16 / Redis 7):
sudo apt install -y postgresql-16 redis-server nodejs npm
```

#### Fedora (Linux)
```bash
# Compilação C++20 + Interface Gráfica Qt 6:
sudo dnf install -y gcc gcc-c++ cmake ninja-build pkgconf git python3 python3-pip qt6-qtbase-devel qt6-qtsvg

# Gerenciadores Conan 2 e uv:
pip install --user conan uv

# Plataforma Web local (caso não use Docker):
sudo dnf install -y postgresql-server redis nodejs npm
```

#### Windows (MSVC 2022)
- **Visual Studio 2022** (carga de trabalho *"Desenvolvimento para Desktop com C++"*), **CMake 3.20+**, **Ninja**.
- **Qt 6** (`msvc2022_64`, via Qt Online Installer ou `aqtinstall`, ex.: `C:\Qt\6.8.0\msvc2022_64`).
- **Python 3** + `pip install conan uv`, **Node.js / npm** e **Docker Desktop** (opcional, para PostgreSQL 16 + Redis 7).

### Detalhes sobre HiGHS e SCIP (Conan vs. Instalação Manual)
- **Usando Conan 2 (fluxo padrão)**: Embora não estejam listados diretamente em [`conanfile.txt`](conanfile.txt), o pacote `or-tools/9.15` do Conan Center já instala **HiGHS** (`highs/1.12.0`) e **SCIP** (`scip/10.0.2`) como dependências transitivas, gerando `highs-config.cmake` e `scip-config.cmake` em `build/Release/generators/`.
- **Compilando sem Conan (ou com OR-Tools do sistema/customizado)**: O [`CMakeLists.txt`](CMakeLists.txt) vincula explicitamente `highs::highs` e `scip::scip` (`<Highs.h>` e `<scip/scip.h>`). Se você não usar o grafo completo do Conan, instale-os manualmente e aponte `-DCMAKE_PREFIX_PATH` para os diretórios de instalação:
  - **HiGHS**: compile/instale a partir de [ERGO-Code/HiGHS](https://github.com/ERGO-Code/HiGHS) (fornece `Highs.h` e `highs-config.cmake`).
  - **SCIP**: instale a [SCIP Optimization Suite](https://www.scipopt.org/) (fornece `scip/scip.h` e `scip-config.cmake`).

### NVIDIA cuOpt e Scripts Python *(Opcional)*
- **GPU NVIDIA / CUDA**: Para execução acelerada em GPU pelo solver `CUOPT`, é necessário driver NVIDIA/CUDA compatível e `libcuopt.so` no sistema (carregada dinamicamente via `dlopen`/`LoadLibraryA`) ou uso do container oficial NVIDIA NGC (`nvcr.io/nvidia/cuopt:latest`). Sem a biblioteca, o solver recorre automaticamente ao fallback MILP (HiGHS).
- **Scripts Python (`scripts/solve_cuopt.py`, `scripts/solve_cvxpy.py`)**: Gerenciados por [`pyproject.toml`](pyproject.toml) via **`uv`** (requer Python `>=3.14`, `cuopt-server-cu13`, `cuopt-sh-client`, `libcuopt-cu13`, `cvxpy`, `copt`).

---

## 🛠️ Tecnologias Utilizadas

- **Núcleo & Solvers**: Google OR-Tools (CP-SAT), HiGHS, SCIP, NVIDIA cuOpt (C API dinâmica & MPS), `nlohmann_json`, CMake 3.20+, Ninja, Conan 2.x, `uv`, C++20 e Python 3.12+.
- **Desktop GUI**: Qt 6 (Widgets, layouts responsivos, temas nativos KDE/Fusion e tema escuro moderno).
- **Web Backend**: Python 3.12, FastAPI, SQLAlchemy 2.0 (async), Alembic, PostgreSQL 16, Celery, Redis 7, PyJWT, Argon2 (`pwdlib`).
- **Web Frontend**: React 19, TypeScript, Vite, Tailwind CSS 4, `@dnd-kit/core`, TanStack Query, Zustand, Lucide Icons.
- **Infraestrutura & Empacotamento**: Docker / Docker Compose, MinGW-w64 (cross-compilação Windows), `uv`.

---

## 📂 Estrutura do Repositório

```text
.
├── CMakeLists.txt                # Build C++20 (scheduler_core, escalonador_solver_cli e GUI Qt 6)
├── conanfile.txt                 # Dependências Conan (or-tools/9.15, nlohmann_json/3.12.0)
├── pyproject.toml                # Dependências Python opcionais (cuOpt, CVXPY, COPT)
├── docker-compose.yml            # Orquestração Web (PostgreSQL, Redis, Backend, Worker, Frontend, Flower)
├── .env.example                  # Exemplo de variáveis de ambiente para a plataforma Web
├── Doxyfile                      # Configuração do Doxygen para documentação da API C++
├── modelo.md                     # Especificação matemática atualizada
├── requisitos.md                 # Documento de requisitos do sistema
├── ui.md                         # Documentação da interface gráfica Desktop Qt 6
├── examples/                     # Cenários acadêmicos de exemplo (exemplo_instituicao.json, horario.pdf)
├── img/                          # Ícones SVG da interface e capturas de tela
├── profiles/                     # Perfis Conan para Windows (MSVC Release/Debug e MinGW cross)
├── scripts/                      # Scripts de build Windows, cross-compile, cuOpt e CVXPY
│   ├── build_windows.ps1         # Build automatizado Windows (PowerShell + MSVC + windeployqt)
│   ├── build_windows.bat         # Build automatizado Windows (Batch + MSVC)
│   ├── build_linux_packages.sh   # Empacotamento Linux x64 (.AppImage, .tar.gz, .deb) via Docker + Conan
│   ├── build_windows_cross.sh    # Cross-compilação Linux -> Windows x64 via Docker + MinGW-w64
│   ├── linux-pkg/                # Dockerfile e scripts auxiliares do empacotamento Linux
│   ├── run_cuopt_docker.sh       # Execução do modelo MPS no container NVIDIA NGC cuOpt
│   ├── solve_cuopt.py            # Submissão de modelo MPS via NVIDIA cuOpt Python
│   ├── solve_cvxpy.py            # Resolução de modelo MPS via CVXPY (HiGHS / cuOpt)
│   └── windows-cross/            # Dockerfile e scripts auxiliares da cross-compilação
├── include/                      # Headers C++20
│   ├── model/                    # Modelos de domínio (TimeSlot, Professor, Room, Turma, Lesson, etc.)
│   ├── solver/                   # Preprocessor, ScheduleSolver, MilpModel, CandidateAllocation
│   ├── serialization/            # JsonSerialization
│   └── ui/                       # Janela principal, visões, editores, diálogos e exportador HTML/CSV
├── src/                          # Implementações C++20
│   ├── main.cpp                  # Ponto de entrada GUI + CLI (--cli/--test/--verify-ui-fit)
│   ├── cli_main.cpp              # Ponto de entrada Headless sem Qt (escalonador_solver_cli)
│   ├── model/
│   ├── solver/                   # CpSatSolver, HighsSolver, ScipSolver, CuOptSolver, GreedyHeuristicSolver
│   ├── serialization/
│   └── ui/
└── web/                          # Plataforma Web
    ├── README.md                 # Instruções específicas do ambiente Web
    ├── backend/                  # API FastAPI, modelos SQLAlchemy, migrações Alembic, worker Celery e testes
    └── frontend/                 # Aplicação React 19 + TypeScript + Vite + testes Vitest
```

---

## 🔧 Compilação e Execução — Desktop e CLI (C++)

### Linux

1. **Instalar dependências com Conan 2:**
   ```bash
   conan profile detect --force
   conan install . --build=missing -s compiler.cppstd=20
   ```

2. **Configurar e compilar (GUI + CLI):**
   ```bash
   cmake -B build -S . -DCMAKE_TOOLCHAIN_FILE=build/Release/generators/conan_toolchain.cmake -DCMAKE_BUILD_TYPE=Release
   cmake --build build -j$(nproc)
   ```

3. **Compilar apenas o CLI Headless (sem Qt 6):**
   ```bash
   cmake -B build -S . -DCMAKE_TOOLCHAIN_FILE=build/Release/generators/conan_toolchain.cmake -DCMAKE_BUILD_TYPE=Release -DBUILD_DESKTOP_GUI=OFF
   cmake --build build --target escalonador_solver_cli -j$(nproc)
   ```

### Pacotes Linux para Download (`.AppImage`, `.tar.gz` portátil e `.deb`)

Gera os três formatos distribuíveis para Linux x86_64 a partir de uma base Ubuntu 24.04 (Docker + Conan 2 + Qt 6):
```bash
./scripts/build_linux_packages.sh --version 0.9
```
Também é possível gerar formatos específicos (ou omitir `--version` para usar o padrão do CMake):
```bash
./scripts/build_linux_packages.sh --version 0.9 appimage tarball
./scripts/build_linux_packages.sh -v 0.9 deb
```
Os artefatos são gerados em `dist/`:
- `dist/escalonadorHorarios-linux-x86_64.AppImage` — executável único compatível com múltiplas distribuições.
- `dist/escalonadorHorarios-linux-x86_64.tar.gz` (e `dist/escalonadorHorarios-linux-x86_64/`) — pacote portátil com bibliotecas e plugins Qt 6 incluídos.
- `dist/escalonador-horarios_<versão>_amd64.deb` — pacote Debian/Ubuntu para instalação via `apt`/`dpkg`.

Para gerar apenas o `.deb` localmente após configurar/compilar o projeto em `build/` (passando `-DAPP_VERSION=<versão>` ao CMake se desejar):
```bash
(cd build && cpack -G DEB)
```

### Windows (Compilação Nativa — MSVC 2022 + Conan 2 + Qt 6)

#### Opção A: Scripts Automatizados
Execute no **Developer PowerShell for VS 2022**:
```powershell
.\scripts\build_windows.ps1 -BuildType Release -QtDir "C:\Qt\6.8.0\msvc2022_64"
```
Ou via Prompt de Comando (`cmd.exe`):
```cmd
scripts\build_windows.bat Release
```

#### Opção B: Passo a Passo Manual
```powershell
conan install . --profile:host profiles/windows-msvc --profile:build default --build=missing
cmake -B build -S . -DCMAKE_TOOLCHAIN_FILE=build/generators/conan_toolchain.cmake -DCMAKE_PREFIX_PATH="C:\Qt\6.8.0\msvc2022_64"
cmake --build build --config Release --parallel
C:\Qt\6.8.0\msvc2022_64\bin\windeployqt.exe build\Release\escalonadorHorarios.exe
```

### Windows x64 via Cross-Compilação no Linux (MinGW-w64 + Docker)

Gera o pacote portável completo do Windows (executáveis `.exe` + DLLs do Qt 6) diretamente a partir do Linux:
```bash
./scripts/build_windows_cross.sh
```
Os artefatos são gerados em `dist/escalonadorHorarios-windows-x64/` e empacotados em `dist/escalonadorHorarios-windows-x64.zip`.

---

## ▶️ Uso da Aplicação Desktop e CLI

### 1. Interface Gráfica (`escalonadorHorarios`)
```bash
./build/escalonadorHorarios
```

### 2. Modo CLI / Teste / Benchmark (`escalonadorHorarios`)
```bash
# Executa com o cenário acadêmico padrão:
./build/escalonadorHorarios --test

# Executa um arquivo JSON escolhendo solver, tempo limite e teto de RAM:
./build/escalonadorHorarios --cli examples/exemplo_instituicao.json --cpsat --time-limit 30 --max-memory 4096

# Seletores de solver disponíveis: --cpsat | --highs | --scip | --milp | --cuopt | --greedy
# Outras opções: --unlimited-memory, --save saida.json, --warmstart-chain, --log
```
Ao finalizar, são gerados automaticamente `grade_horarios.html` e `grade_horarios.csv` (e o JSON atualizado caso `--save` seja informado).

### 3. Binário Headless Dedicado (`escalonador_solver_cli`)
Ideal para integração com servidores, pipelines e workers Celery:
```bash
# Apenas valida os dados do projeto e retorna JSON de erros/avisos:
./build/escalonador_solver_cli --input examples/exemplo_instituicao.json --validate-only

# Otimiza emitindo progresso em JSON Lines e salva o resultado:
./build/escalonador_solver_cli --input examples/exemplo_instituicao.json --output grade_escalonada.json --algorithm CP_SAT --time-limit 30 --max-memory 2048 --progress-jsonl
```

### 4. Otimização via NVIDIA cuOpt / CVXPY (MPS)
```bash
# 1. Gere o modelo matemático em formato MPS (grade_cuopt_model.mps):
./build/escalonadorHorarios --cli --cuopt examples/exemplo_instituicao.json

# 2. Resolva via Python (uv) com NVIDIA cuOpt ou CVXPY:
uv run scripts/solve_cuopt.py grade_cuopt_model.mps --time-limit 30
uv run scripts/solve_cvxpy.py grade_cuopt_model.mps --solver HIGHS --time-limit 60

# Ou usando o container oficial NVIDIA NGC cuOpt:
./scripts/run_cuopt_docker.sh grade_cuopt_model.mps
```

---

## 🌐 Plataforma Web (`web/`) *Em Desenvolvimento*

### Execução Rápida com Docker Compose
```bash
docker compose up --build
```
- **Frontend Web**: `http://localhost:5173`
- **API FastAPI (Swagger/OpenAPI)**: `http://localhost:8000/docs`
- **Monitoramento Celery Flower (opcional)**:
  ```bash
  docker compose --profile monitoring up --build
  ```
  Disponível em `http://localhost:5555`.

Para instruções de desenvolvimento local (backend FastAPI + worker Celery + frontend Vite fora do Docker), consulte [`web/README.md`](web/README.md).

---

## 🌍 Internacionalização e Suporte a Idiomas (i18n)

O sistema adota **Inglês (`en`)** como idioma base no código-fonte e oferece tradução para **Português do Brasil (`pt-BR`)**, com detecção automática do idioma do sistema/navegador e preservação integral das chaves JSON, banco de dados e enums canônicos (`SEG`..`SEX`, `MANHA`, `TEORICA`, `ANUAL`, etc.).

### Como Alternar o Idioma
- **Aplicação Desktop Qt 6 (`escalonadorHorarios`)**: utilize o menu **Exibir → Idioma** (`View → Language`) para troca instantânea em tempo de execução (preferência salva em `QSettings`) ou inicie via linha de comando com `--lang`:
  ```bash
  ./build/escalonadorHorarios --lang pt-BR
  ./build/escalonadorHorarios --lang en
  ```
- **CLI Headless (`escalonador_solver_cli`)**: utilize a flag `--lang <en|pt-BR>` ou as variáveis de ambiente `SCHEDULER_LANG` / `LANG`.
- **Plataforma Web (Frontend + Backend)**: utilize o seletor `EN` / `PT-BR` no cabeçalho (persistido em `localStorage`). O frontend envia o cabeçalho `Accept-Language` nas requisições à API e os endpoints de exportação (`/export/html` e `/export/csv`) também aceitam `?lang=en` ou `?lang=pt-BR`.

### Catálogos JSON, Verificação e Novos Idiomas
Todos os catálogos utilizam **JSON** (`translations/core_*.json` embutidos pelo CMake, `translations/desktop_*.json` via Qt `.qrc`, `web/frontend/src/i18n/locales/` e `web/backend/app/i18n/locales/`):
```bash
# Valida paridade de chaves (en <-> pt-BR), referências e trava contra regressões:
python3 scripts/check_i18n.py

# Exibe relatório do que ainda falta migrar nas Fases 2–4:
python3 scripts/check_i18n.py --report

# Gera esqueletos JSON em todas as camadas para adicionar um novo idioma (ex.: espanhol):
python3 scripts/check_i18n.py --scaffold es
```
Consulte [`I18N_ROADMAP.md`](I18N_ROADMAP.md) e [`.agents/rules/i18n.md`](.agents/rules/i18n.md) para o detalhamento completo das fases e regras de desenvolvimento.

---

## 🧪 Testes, Verificação e Documentação

```bash
# 1. Validação e execução rápida do solver C++:
./build/escalonadorHorarios --test
./build/escalonador_solver_cli --input examples/exemplo_instituicao.json --validate-only

# 2. Verificação automática de responsividade offscreen da GUI Qt 6 (1024x600 e 1280x680):
./build/escalonadorHorarios --verify-ui-fit examples/exemplo_instituicao.json

# 3. Testes do Backend Web (FastAPI + Celery + Conflict Engine):
cd web/backend && uv run pytest

# 4. Testes e verificação de tipos do Frontend Web (React + Vitest):
cd web/frontend && npm test && npm run typecheck

# 5. Validação de paridade e regressão de internacionalização (i18n):
python3 scripts/check_i18n.py

# 6. Geração da documentação HTML da API C++ (opcional, requer Doxygen):
doxygen Doxyfile
```
