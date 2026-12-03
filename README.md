# School Timetable Planner

This software aims to generate, edit, and optimize timetables for schools and universities. It tries to consider teachers' preferences and the needs of the school or university. Its core uses **C++** to implement a desktop GUI and solve an integer optimization problem. It supports the following solvers: **Google OR-Tools CP-SAT**, **HiGHS**, **SCIP**, **NVIDIA cuOpt**, and a **Greedy Constructive Heuristic**. You can access the solver through three interfaces:

1. **Desktop Application (`escalonadorHorarios`)** — A desktop version that uses **Qt 6**.
2. **Headless CLI (`escalonador_solver_cli`)** — An executable without a GUI. It supports automated runs with queues and workers.
3. **Web Platform (`web/`)** — A multi-user interface that uses **FastAPI**, **PostgreSQL**, **Redis**, **Celery**, and **React 19 + TypeScript + Tailwind CSS**. Teachers can use it to mark their preferences. (**`UNDER DEVELOPMENT`**)

```mermaid
flowchart LR
    CORE["scheduler_core (C++20)"] --> GUI["escalonadorHorarios (Qt 6 Desktop / CLI)"]
    CORE --> CLI["escalonador_solver_cli (Headless CLI)"]
    CLI --> WORKER["Celery Worker (Python)"]
    WORKER <--> INFRA["Redis & PostgreSQL"]
    INFRA <--> API["FastAPI Backend (Python)"]
    API <--> WEB["React 19 Frontend (TypeScript)"]
```


### Supplementary Documentation (Given to the AI to Start Writing the Code)
- [Math Model (`modelo.md`)](modelo.md) — Describes the optimization problem.
- [System Requirements (`requisitos.md`)](requisitos.md) — Lists the functional and non-functional requirements.
- [Desktop UI (`ui.md`)](ui.md) — Defines the desktop GUI.
- [Web Platform (`web/README.md`)](web/README.md) — Gives instructions to implement the web version.

Note: I initially wrote these documents and updated them with AI during the planning stage and in the end asked to the Antigravity CLI to implement.

---

## 🖼️ Desktop GUI Preview

| Main Window and Weekly Schedule | Optimization and Solvers Dialog |
| :---: | :---: |
| ![Main Window](img/kde_mainwindow.png) | ![Optimization Dialog](img/kde_optimize_dialog.png) |
| **Teacher Editor** | **Class and Teaching Slots Editor** |
| ![Teacher Editor](img/kde_prof_dialog.png) | ![Class Editor](img/kde_turma_dialog.png) |

---

## 🚀 Key Features and Mathematical Model

1. **Configurable Teaching Slots with 1-Minute Precision**
   - Continuous timeline in integer minutes starting from midnight (`[0, 1440)`, `MINUTES_PER_DAY = 1440`).
   - Each class group $g$ and school day $d$ defines its ordered sequence of slots $\mathcal{K}\_{g,d}$ with half-open intervals $[t^{ini}\_{g,d,k}, t^{fim}\_{g,d,k})$ and arbitrary durations (e.g., 42, 45, 50, 60 min), requiring an exact match with the lesson duration ($\Delta\_{g,d,k} = \ell\_a$).
   - **Implicit breaks**: any gap between the end of one slot and the start of the next automatically represents a recess or lunch break, without being penalized as a class idle gap.
   - Real-time overlap checking via interval intersection, supporting class groups with distinct and unaligned schedules.

2. **Annual and Semester Regimes (Multi-Semester Optimization)**
   - Native support for **Annual** and **Semester** subjects (1st and 2nd semesters).
   - Four optimization scopes: `TODAS_SEM_FILTRO`, `SEMESTRE_1`, `SEMESTRE_2`, and `AMBOS_INTEGRADO`.
   - Automatic synchronization of annual subjects between the 1st and 2nd semesters (`sincronizar_anuais_entre_semestres`), allowing semester subjects to share the same time slots and rooms across different semesters without conflict.

3. **Teacher Preferences and Rules**
   - Continuous availability per day of the week ($\mathcal{V}\_{p,d}$) and maximum daily workload ($M\_{p,d}$).
   - **Weekly preference per day**: integer scores $\omega\_{p,d} \in \\{0, 1, \dots, 10\\}$ from Monday to Friday, with two configurable penalty models (`POR_DIA_TRABALHADO` and `POR_MINUTO_AULA`).
   - **Preferred shifts** ($\pi\_{p,d,h} \in \\{0, 1\\}$ for `MANHA`, `TARDE`, `NOITE`) and **individual idle gap aversion** ($\alpha\_p \in \\{0, \dots, 10\\}$).

4. **Fixed Theory Room per Class Group and Alternative Rooms**
   - Each class group keeps the same home classroom throughout the week (predefined in registration or automatically chosen by the solver via binary variables $z\_{g,r}$).
   - Explicit precedence of alternative rooms for laboratories and special activities without changing the class group's base room.

5. **Hard and Optional Constraints (R1–R11)**
   - **R1**: Unique allocation of each lesson ($\sum\_{c \in \mathcal{C}\_a} x\_{a,c} = 1$).
   - **R2–R4**: True non-overlap for teachers, class groups, and rooms (`AddNoOverlap` in CP-SAT and time cliques in MILP).
   - **R5–R8**: Fixed theory room ($z\_{g,r}$), maximum daily teacher workload ($M\_{p,d}$), preservation of manually pinned lessons (*pinning*), and synchronization of annual subjects across semesters.
   - **R9 (Optional)**: Full occupancy of the class group's teaching slots (`preenchimento_integral_jornada`).
   - **R10 (Optional)**: Daily limit on lessons of the same subject per class group (`distribuir_disciplinas_na_semana`).
   - **R11 (Configurable)**: Grouping into consecutive blocks (`exigir_aulas_consecutivas_rigido` as a hard constraint or solely as a benefit term in the objective function).

6. **Multi-Criteria Objective Function (7 Criteria) and Warm Start**
   $$\min Z = \lambda\_J\\, J\_{min} + \lambda\_D\\, D\_{prof} + \lambda\_P\\, P\_{hora} + \lambda\_W\\, W + 10\\,\lambda\_T\\, T\_{prof} + \lambda\_G\\, J\_{G,min} - 50\\,\lambda\_C\\, C\_{consec}$$
   
   - $J\_{min}$ (`lambda_janelas`, default `8`): Teacher idle gaps in actual minutes (weighted by $\alpha\_p$).
   - $D\_{prof}$ (`lambda_dias`, default `5`): Concentration of lessons into fewer on-site days.
   - $P\_{hora}$ (`lambda_preferencias`, default `3`): Adherence to preferred time ranges.
   - $W$ (`lambda_preferencia_dias`, default `7`): Prioritization of teachers' preferred days.
   - $T\_{prof}$ (`lambda_preferencia_turnos`, default `8`): Adherence to teachers' preferred shifts.
   - $J\_{G,min}$ (`lambda_lacunas_turma`, default `2`): Minimization of internal gaps in class groups' slots in minutes.
   - $C\_{consec}$ (`lambda_aulas_consecutivas`, default `8`): Subtractive benefit for grouping consecutive lessons in the same shift.
   - **Warm Start (`usar_distribuicao_como_entrada`)**: Uses the current on-screen timetable as an initial solution (*hint* / primal solution) to accelerate and guide re-optimization.

7. **Interactive Interface (Desktop & Web) and Report Export**
   - **Qt 6 Desktop**: 4 viewing perspectives (Class, Teacher, Room, Overview), manual editing (move, *swap*, change room, manual allocation, *pin*), real-time search, 4 visual themes (including Modern Dark), and export to **HTML**, **CSV**, and **JSON**.
   - **Web Platform**: multi-project management, *drag-and-drop* editing, asynchronous queued execution with real-time progress, JWT authentication with password recovery, and **Teacher Portal**.

---

## ⚙️ Optimization Engines (Solvers)

| Key (`OptimizationConfig`) | CLI Flag (`escalonadorHorarios`) | Paradigm / Description |
| :--- | :--- | :--- |
| `CP_SAT` *(default)* | `--cpsat` | **Google OR-Tools CP-SAT** — Exact constraint programming with `AddNoOverlap` and Warm Start via `AddHint`. |
| `HIGHS` | `--highs` | **HiGHS** — High-performance native MILP solver with sparse matrix and Warm Start. |
| `SCIP` | `--scip` | **SCIP** — Mixed-integer and constraint programming (Branch-and-Cut) via native C API with Warm Start. |
| `CUOPT` | `--cuopt` | **NVIDIA cuOpt** — GPU-accelerated optimization via `libcuopt.so` + automatic export of `grade_cuopt_model.mps` (with automatic fallback to built-in HiGHS if the GPU/library is not present). |
| `GREEDY_HEURISTIC` | `--greedy` | **Greedy Constructive Heuristic** — Fast solving by priorities and constraint degree, useful for diagnostics or an initial seed. |
| `MILP` | `--milp` | Compatibility alias for the MILP formulation (HiGHS/SCIP). |

**Execution and Resource Controls:**
- **Time limit**: configurable in seconds (`--time-limit <SEC>`) or unlimited (`sem_limite_tempo`).
- **RAM memory**: configurable cap in MB (`--max-memory <MB>`, default `2048` MB) or unrestricted (`--unlimited-memory`).
- **Parallelism**: configurable thread count (`num_threads`, default `4`).

---

## 📦 Prerequisites, Libraries, and Build Tools

The [`conanfile.txt`](conanfile.txt) file directly declares only `or-tools/9.15` and `nlohmann_json/3.12.0`. All other system tools and libraries, GUI, solvers, or Web platform components must be available in the environment as shown in the table below:

| Tool / Library | Version | Where It Is Used | Source |
| :--- | :--- | :--- | :--- |
| **GCC (`gcc` / `g++`)** *(or Clang / MSVC)* | GCC 11+ / Clang 14+ / MSVC 2022 | C++20 compilation of core, CLI, and GUI | System |
| **CMake** | `3.20+` | C++ build configuration | System |
| **Ninja** *(or Make)* | `1.10+` | Fast build system | System |
| **pkg-config** | Current | Locating C/C++ libraries | System |
| **Conan** | `2.x` (`>=2.4`) | C++ package manager (`or-tools/9.15`, `nlohmann_json/3.12.0`) | `pip` / `uv` |
| **HiGHS** | `1.12+` | Native MILP solver (`highs::highs`, `Highs.h`) | Conan *(transitive)* or manual install |
| **SCIP** | `10.0+` | Native MILP/CP solver (`scip::scip`, `scip/scip.h`) | Conan *(transitive)* or manual install |
| **Qt 6** (`Core`, `Gui`, `Widgets`, `Svg`) | `6.5+` | Desktop GUI (`BUILD_DESKTOP_GUI=ON`) | System *(optional with `-DBUILD_DESKTOP_GUI=OFF`)* |
| **uv** | Current | Python environment management (Web Backend and cuOpt/CVXPY scripts) | Official installer / `pip` |
| **Python** | `3.12` (Web) / `>=3.14` (GPU scripts) | Web Backend, Conan, and auxiliary scripts | System / `uv` |
| **Node.js & npm** | Node `20+` / npm `10+` | Web Frontend (`web/frontend`) | System |
| **PostgreSQL** | `16` | Web Platform database | System or Docker |
| **Redis** | `7` | Celery queue broker and cache in the Web Platform | System or Docker |
| **Docker & Docker Compose** | Current | Containerized Web stack, Windows cross-compile, and cuOpt container | Optional |
| **NVIDIA cuOpt (`libcuopt.so` / CUDA 13)** | `26.10+` | NVIDIA GPU acceleration (automatic fallback to HiGHS if absent) | Optional |
| **Doxygen** | Current | HTML API documentation generation for C++ ([`Doxyfile`](Doxyfile)) | Optional |

### Quick Installation by Platform

#### Ubuntu / Debian (Linux)
```bash
# C++20 compilation + Qt 6 GUI:
sudo apt update && sudo apt install -y build-essential gcc g++ cmake ninja-build pkg-config git python3 python3-pip qt6-base-dev libqt6svg6

# Conan 2 and uv managers:
pip install --user conan uv
# (Official alternative for uv: curl -LsSf https://astral.sh/uv/install.sh | sh)

# Local Web Platform (if not using Docker for PostgreSQL 16 / Redis 7):
sudo apt install -y postgresql-16 redis-server nodejs npm
```

#### Fedora (Linux)
```bash
# C++20 compilation + Qt 6 GUI:
sudo dnf install -y gcc gcc-c++ cmake ninja-build pkgconf git python3 python3-pip qt6-qtbase-devel qt6-qtsvg

# Conan 2 and uv managers:
pip install --user conan uv

# Local Web Platform (if not using Docker):
sudo dnf install -y postgresql-server redis nodejs npm
```

#### Windows (MSVC 2022)
- **Visual Studio 2022** (*"Desktop development with C++"* workload), **CMake 3.20+**, **Ninja**.
- **Qt 6** (`msvc2022_64`, via Qt Online Installer or `aqtinstall`, e.g., `C:\Qt\6.8.0\msvc2022_64`).
- **Python 3** + `pip install conan uv`, **Node.js / npm**, and **Docker Desktop** (optional, for PostgreSQL 16 + Redis 7).

### Details on HiGHS and SCIP (Conan vs. Manual Installation)
- **Using Conan 2 (default workflow)**: Although not listed directly in [`conanfile.txt`](conanfile.txt), the `or-tools/9.15` package from Conan Center already installs **HiGHS** (`highs/1.12.0`) and **SCIP** (`scip/10.0.2`) as transitive dependencies, generating `highs-config.cmake` and `scip-config.cmake` in `build/Release/generators/`.
- **Building without Conan (or with system/custom OR-Tools)**: [`CMakeLists.txt`](CMakeLists.txt) explicitly links `highs::highs` and `scip::scip` (`<Highs.h>` and `<scip/scip.h>`). If you do not use the full Conan dependency graph, install them manually and point `-DCMAKE_PREFIX_PATH` to the installation directories:
  - **HiGHS**: build/install from [ERGO-Code/HiGHS](https://github.com/ERGO-Code/HiGHS) (provides `Highs.h` and `highs-config.cmake`).
  - **SCIP**: install the [SCIP Optimization Suite](https://www.scipopt.org/) (provides `scip/scip.h` and `scip-config.cmake`).

### NVIDIA cuOpt and Python Scripts *(Optional)*
- **NVIDIA GPU / CUDA**: For GPU-accelerated execution by the `CUOPT` solver, a compatible NVIDIA/CUDA driver and `libcuopt.so` on the system (dynamically loaded via `dlopen`/`LoadLibraryA`) or the official NVIDIA NGC container (`nvcr.io/nvidia/cuopt:latest`) are required. Without the library, the solver automatically falls back to MILP (HiGHS).
- **Python Scripts (`scripts/solve_cuopt.py`, `scripts/solve_cvxpy.py`)**: Managed by [`pyproject.toml`](pyproject.toml) via **`uv`** (requires Python `>=3.14`, `cuopt-server-cu13`, `cuopt-sh-client`, `libcuopt-cu13`, `cvxpy`, `copt`).

---

## 🛠️ Technologies Used

- **Core & Solvers**: Google OR-Tools (CP-SAT), HiGHS, SCIP, NVIDIA cuOpt (dynamic C API & MPS), `nlohmann_json`, CMake 3.20+, Ninja, Conan 2.x, `uv`, C++20, and Python 3.12+.
- **Desktop GUI**: Qt 6 (Widgets, responsive layouts, native KDE/Fusion themes, and modern dark theme).
- **Web Backend**: Python 3.12, FastAPI, SQLAlchemy 2.0 (async), Alembic, PostgreSQL 16, Celery, Redis 7, PyJWT, Argon2 (`pwdlib`).
- **Web Frontend**: React 19, TypeScript, Vite, Tailwind CSS 4, `@dnd-kit/core`, TanStack Query, Zustand, Lucide Icons.
- **Infrastructure & Packaging**: Docker / Docker Compose, MinGW-w64 (Windows cross-compilation), `uv`.

---

## 📂 Repository Structure

```text
.
├── CMakeLists.txt                # C++20 build (scheduler_core, escalonador_solver_cli, and Qt 6 GUI)
├── conanfile.txt                 # Conan dependencies (or-tools/9.15, nlohmann_json/3.12.0)
├── pyproject.toml                # Optional Python dependencies (cuOpt, CVXPY, COPT)
├── docker-compose.yml            # Web orchestration (PostgreSQL, Redis, Backend, Worker, Frontend, Flower)
├── .env.example                  # Sample environment variables for the Web platform
├── Doxyfile                      # Doxygen configuration for C++ API documentation
├── modelo.md                     # Updated mathematical specification
├── requisitos.md                 # System requirements document
├── ui.md                         # Qt 6 Desktop GUI documentation
├── examples/                     # Sample academic scenarios (exemplo_instituicao.json, horario.pdf)
├── img/                          # UI SVG icons and screenshots
├── profiles/                     # Conan profiles for Windows (MSVC Release/Debug and MinGW cross)
├── scripts/                      # Windows build, cross-compile, cuOpt, and CVXPY scripts
│   ├── build_windows.ps1         # Automated Windows build (PowerShell + MSVC + windeployqt)
│   ├── build_windows.bat         # Automated Windows build (Batch + MSVC)
│   ├── build_linux_packages.sh   # Linux x64 packaging (.AppImage, .tar.gz, .deb) via Docker + Conan
│   ├── build_windows_cross.sh    # Linux -> Windows x64 cross-compilation via Docker + MinGW-w64
│   ├── linux-pkg/                # Dockerfile and auxiliary scripts for Linux packaging
│   ├── run_cuopt_docker.sh       # Run MPS model in the NVIDIA NGC cuOpt container
│   ├── solve_cuopt.py            # Submit MPS model via NVIDIA cuOpt Python
│   ├── solve_cvxpy.py            # Solve MPS model via CVXPY (HiGHS / cuOpt)
│   └── windows-cross/            # Dockerfile and auxiliary scripts for cross-compilation
├── include/                      # C++20 headers
│   ├── model/                    # Domain models (TimeSlot, Professor, Room, Turma, Lesson, etc.)
│   ├── solver/                   # Preprocessor, ScheduleSolver, MilpModel, CandidateAllocation
│   ├── serialization/            # JsonSerialization
│   └── ui/                       # Main window, views, editors, dialogs, and HTML/CSV exporter
├── src/                          # C++20 implementations
│   ├── main.cpp                  # GUI + CLI entry point (--cli/--test/--verify-ui-fit)
│   ├── cli_main.cpp              # Headless entry point without Qt (escalonador_solver_cli)
│   ├── model/
│   ├── solver/                   # CpSatSolver, HighsSolver, ScipSolver, CuOptSolver, GreedyHeuristicSolver
│   ├── serialization/
│   └── ui/
└── web/                          # Web Platform
    ├── README.md                 # Web environment-specific instructions
    ├── backend/                  # FastAPI API, SQLAlchemy models, Alembic migrations, Celery worker, and tests
    └── frontend/                 # React 19 + TypeScript + Vite application + Vitest tests
```

---

## 🔧 Building and Running — Desktop and CLI (C++)

### Linux

1. **Install dependencies with Conan 2:**
   ```bash
   conan profile detect --force
   conan install . --build=missing -s compiler.cppstd=20
   ```

2. **Configure and build (GUI + CLI):**
   ```bash
   cmake -B build -S . -DCMAKE_TOOLCHAIN_FILE=build/Release/generators/conan_toolchain.cmake -DCMAKE_BUILD_TYPE=Release
   cmake --build build -j$(nproc)
   ```

3. **Build only the Headless CLI (without Qt 6):**
   ```bash
   cmake -B build -S . -DCMAKE_TOOLCHAIN_FILE=build/Release/generators/conan_toolchain.cmake -DCMAKE_BUILD_TYPE=Release -DBUILD_DESKTOP_GUI=OFF
   cmake --build build --target escalonador_solver_cli -j$(nproc)
   ```

### Linux Downloadable Packages (`.AppImage`, portable `.tar.gz`, and `.deb`)

Generates all three distributable Linux x86_64 formats from an Ubuntu 24.04 base (Docker + Conan 2 + Qt 6):
```bash
./scripts/build_linux_packages.sh --version 0.9
```
You can also build specific formats only (or omit `--version` to use the CMake default):
```bash
./scripts/build_linux_packages.sh --version 0.9 appimage tarball
./scripts/build_linux_packages.sh -v 0.9 deb
```
Artifacts are generated in `dist/`:
- `dist/escalonadorHorarios-linux-x86_64.AppImage` — single-file executable compatible across distributions.
- `dist/escalonadorHorarios-linux-x86_64.tar.gz` (and `dist/escalonadorHorarios-linux-x86_64/`) — portable bundle with Qt 6 libraries and plugins included.
- `dist/escalonador-horarios_<version>_amd64.deb` — Debian/Ubuntu package for installation via `apt`/`dpkg`.

To generate only the `.deb` locally after configuring/compiling into `build/` (passing `-DAPP_VERSION=<version>` to CMake if desired):
```bash
(cd build && cpack -G DEB)
```

### Windows (Native Build — MSVC 2022 + Conan 2 + Qt 6)

#### Option A: Automated Scripts
Run in **Developer PowerShell for VS 2022**:
```powershell
.\scripts\build_windows.ps1 -BuildType Release -QtDir "C:\Qt\6.8.0\msvc2022_64"
```
Or via Command Prompt (`cmd.exe`):
```cmd
scripts\build_windows.bat Release
```

#### Option B: Manual Step-by-Step
```powershell
conan install . --profile:host profiles/windows-msvc --profile:build default --build=missing
cmake -B build -S . -DCMAKE_TOOLCHAIN_FILE=build/generators/conan_toolchain.cmake -DCMAKE_PREFIX_PATH="C:\Qt\6.8.0\msvc2022_64"
cmake --build build --config Release --parallel
C:\Qt\6.8.0\msvc2022_64\bin\windeployqt.exe build\Release\escalonadorHorarios.exe
```

### Windows x64 via Cross-Compilation on Linux (MinGW-w64 + Docker)

Generates the complete portable Windows package (`.exe` executables + Qt 6 DLLs) directly from Linux:
```bash
./scripts/build_windows_cross.sh
```
Artifacts are generated in `dist/escalonadorHorarios-windows-x64/` and packaged into `dist/escalonadorHorarios-windows-x64.zip`.

---

## ▶️ Using the Desktop App and CLI

### 1. Graphical Interface (`escalonadorHorarios`)
```bash
./build/escalonadorHorarios
```

### 2. CLI / Test / Benchmark Mode (`escalonadorHorarios`)
```bash
# Run with the default academic scenario:
./build/escalonadorHorarios --test

# Run a JSON file choosing solver, time limit, and RAM cap:
./build/escalonadorHorarios --cli examples/exemplo_instituicao.json --cpsat --time-limit 30 --max-memory 4096

# Available solver selectors: --cpsat | --highs | --scip | --milp | --cuopt | --greedy
# Other options: --unlimited-memory, --save saida.json, --warmstart-chain, --log
```
Upon completion, `grade_horarios.html` and `grade_horarios.csv` are automatically generated (as well as the updated JSON if `--save` is provided).

### 3. Dedicated Headless Binary (`escalonador_solver_cli`)
Ideal for integration with servers, pipelines, and Celery workers:
```bash
# Validate project data only and return JSON errors/warnings:
./build/escalonador_solver_cli --input examples/exemplo_instituicao.json --validate-only

# Optimize while emitting progress in JSON Lines and save the result:
./build/escalonador_solver_cli --input examples/exemplo_instituicao.json --output grade_escalonada.json --algorithm CP_SAT --time-limit 30 --max-memory 2048 --progress-jsonl
```

### 4. Optimization via NVIDIA cuOpt / CVXPY (MPS)
```bash
# 1. Generate the mathematical model in MPS format (grade_cuopt_model.mps):
./build/escalonadorHorarios --cli --cuopt examples/exemplo_instituicao.json

# 2. Solve via Python (uv) with NVIDIA cuOpt or CVXPY:
uv run scripts/solve_cuopt.py grade_cuopt_model.mps --time-limit 30
uv run scripts/solve_cvxpy.py grade_cuopt_model.mps --solver HIGHS --time-limit 60

# Or using the official NVIDIA NGC cuOpt container:
./scripts/run_cuopt_docker.sh grade_cuopt_model.mps
```

---

## 🌐 Web Platform (`web/`) *Under Development*

### Quick Run with Docker Compose
```bash
docker compose up --build
```
- **Web Frontend**: `http://localhost:5173`
- **FastAPI API (Swagger/OpenAPI)**: `http://localhost:8000/docs`
- **Celery Flower Monitoring (optional)**:
  ```bash
  docker compose --profile monitoring up --build
  ```
  Available at `http://localhost:5555`.

For local development instructions (FastAPI backend + Celery worker + Vite frontend outside Docker), see [`web/README.md`](web/README.md).

---

## 🧪 Tests, Verification, and Documentation

```bash
# 1. C++ solver validation and quick run:
./build/escalonadorHorarios --test
./build/escalonador_solver_cli --input examples/exemplo_instituicao.json --validate-only

# 2. Automatic offscreen responsiveness check for the Qt 6 GUI (1024x600 and 1280x680):
./build/escalonadorHorarios --verify-ui-fit examples/exemplo_instituicao.json

# 3. Web Backend tests (FastAPI + Celery + Conflict Engine):
cd web/backend && uv run pytest

# 4. Web Frontend tests and type checking (React + Vitest):
cd web/frontend && npm test && npm run typecheck

# 5. C++ HTML API documentation generation (optional, requires Doxygen):
doxygen Doxyfile
```
