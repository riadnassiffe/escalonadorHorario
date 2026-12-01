# Internationalization (i18n) Roadmap & Architecture Guide

## Locked Architectural Decisions
- **Base language in code**: English (`en`).
- **Initial translation**: Brazilian Portuguese (`pt-BR`).
- **Unified JSON catalog format**:
  - **Core C++ (`scheduler_core`)**: `translations/core_en.json` & `translations/core_pt_BR.json`, embedded at CMake build time via `cmake/embed_core_translations.cmake` -> `CoreTranslations.h` (zero external runtime or `lupdate`/`lrelease` dependency; works on Linux, Windows MinGW, and MSVC).
  - **Desktop Qt 6 (`escalonadorHorarios`)**: `translations/desktop_pt_BR.json` loaded by `JsonTranslator` (`QTranslator` subclass) via `translations/translations.qrc`.
  - **Web Frontend (`web/frontend`)**: `web/frontend/src/i18n/locales/{en,pt-BR}/{common,auth,dashboard,workspace}.json` via `i18next` + `react-i18next`.
  - **Web Backend (`web/backend`)**: `web/backend/app/i18n/locales/{en,pt-BR}.json`.
- **Dynamic messages (Core, Solvers, Backend API, Emails)**: Translated server/solver-side using `Accept-Language` (HTTP) and `--lang` (CLI), keeping existing JSON/API schemas simple and compatible.
- **Built-in default example data** (`criarExemploPadrao` / `project_io.py`): Localize display names (subjects, classes, rooms) per active locale while keeping canonical IDs (`T01`, `P01`, `S101`, `T01_MAT`) unchanged.
- **Data/API compatibility invariant**: Persisted JSON project keys (`professores`, `turmas`, `salas`, `disciplinas`, `alocacoes`, `jornada_padrao`, `excecoes_por_dia`, `config`, etc.), DB schema columns, and canonical enum identifiers (`SEG`..`SEX`, `MANHA`, `TARDE`, `NOITE`, `INTEGRAL`, `TEORICA`, `LABORATORIO`, `ESPECIAL`, `ANUAL`, `SEMESTRAL`, `CP_SAT`, `HIGHS`, `SCIP`, `CUOPT`, `GREEDY_HEURISTIC`, `NAO_EXECUTADO`, etc.) remain unchanged.

---

## Developer Workflow & Guardrails

### Adding New Features (No Untranslated Text)
1. Follow [`.agents/rules/i18n.md`](.agents/rules/i18n.md) for the layer you are editing.
2. When migrating an existing file, add its path to [`translations/i18n_manifest.json`](translations/i18n_manifest.json) (`locked_no_pt_literals` and `desktop_tr_scanned_files` / `core_tr_scanned_files`).
3. Run the automated check (also enforced in `.github/workflows/i18n-check.yml`):
   ```bash
   python3 scripts/check_i18n.py
   python3 scripts/check_i18n.py --report
   ```

### Adding a New Language (e.g., Spanish `es`)
1. Generate skeleton JSON catalogs across all 4 layers:
   ```bash
   python3 scripts/check_i18n.py --scaffold es
   ```
2. Replace `[TODO:es]` entries in the generated JSON files.
3. Register `es` in:
   - `include/i18n/I18n.h` & `src/i18n/I18n.cpp` + `cmake/embed_core_translations.cmake` (`core_es.json`)
   - `translations/translations.qrc` + `src/ui/TranslationManager.cpp` + `MainWindow` Language menu
   - `web/frontend/src/i18n/index.ts` + `LanguageSwitcher.tsx`
   - `web/backend/app/i18n/__init__.py` (`SUPPORTED_LOCALES`, `normalize_locale`)

---

## Phase 1 — Infrastructure & Core Entrypoints *(Completed)*
- [x] Core C++ JSON catalog (`translations/core_{en,pt_BR}.json` embedded via CMake) + `I18n.h`/`.cpp` + `TimeSlot.cpp` English parsing.
- [x] Headless CLI (`src/cli_main.cpp`) `--lang <en|pt-BR>` + localized help/errors.
- [x] C++ HTML/CSV report exporter (`src/ui/ScheduleReportExporter.cpp`).
- [x] Desktop Qt 6 `JsonTranslator`, `TranslationManager`, `MainWindow` shell (`tr()`, `retranslateUi()`, **View → Language**).
- [x] Web Frontend `i18next` setup, `LanguageSwitcher`, `api/client.ts` (`Accept-Language`), `LoginPage`, `ProjectsDashboardPage`, `ProjectWorkspacePage`, `KpiBanner`.
- [x] Web Backend `app/i18n/`, localized CSV/HTML exports (`report_exporter.py`, `timetable.py`), Celery `--lang` forwarding (`tasks.py`).
- [x] Governance: `translations/i18n_manifest.json`, `scripts/check_i18n.py` (`--report`, `--scaffold`), `.agents/rules/i18n.md`, `.github/workflows/i18n-check.yml`.

---

## Phase 2 — Remaining Desktop Qt 6 UI *(Next)*
Migrate all remaining `src/ui/*.cpp` files to `tr(...)`, add translations to `translations/desktop_pt_BR.json`, wire `retranslateUi()` on `QEvent::LanguageChange`, and lock each file in `translations/i18n_manifest.json`:
- [ ] `src/ui/TimetableView.cpp` & `src/ui/TimetableGridWidget.cpp`
- [ ] `src/ui/MainWindow.cpp` (remaining CRUD tab table headers, search/sort bars, and confirmation dialogs)
- [ ] `src/ui/OptimizeDialog.cpp` & `src/ui/ConfigWidget.cpp` (plus `src/main.cpp` `--verify-ui-fit` checkbox assertions)
- [ ] `src/ui/ProfessorEditorDialog.cpp`
- [ ] `src/ui/AddLessonToScheduleDialog.cpp`
- [ ] `src/ui/TurmaEditorDialog.cpp`
- [ ] `src/ui/SwapLessonDialog.cpp`
- [ ] `src/ui/MoveLessonDialog.cpp`
- [ ] `src/ui/ChangeRoomDialog.cpp`
- [ ] `src/ui/LessonEditorDialog.cpp`
- [ ] `src/ui/RoomEditorDialog.cpp`

---

## Phase 3 — Remaining Web Frontend
Extract remaining strings to `web/frontend/src/i18n/locales/{en,pt-BR}/*.json` and lock each file in `translations/i18n_manifest.json`:
- [ ] Auth pages: `ForgotPasswordPage.tsx`, `ResetPasswordPage.tsx`, `ChangePasswordPage.tsx`
- [ ] `ProfessorPortalPage.tsx`
- [ ] Entity tabs: `ProfessoresTab.tsx`, `TurmasTab.tsx`, `SalasTab.tsx`, `DisciplinasTab.tsx`
- [ ] Optimization & Logs: `ConfigTab.tsx`, `OptimizeModal.tsx`, `DiagnosticsLogsTab.tsx`
- [ ] Timetable UI: `TimetableView.tsx`, `TimetableGrid.tsx`, `TimetableModals.tsx`, `DraggableLessonCard.tsx`, `DroppableSlotCell.tsx`, `DurationHmsInput.tsx`, `SearchSortTableBar.tsx`
- [ ] Domain helpers: `domain/conflictEngine.ts`, `domain/disciplinaRooms.ts`, `domain/turmaSchedule.ts`, `domain/time.ts`

---

## Phase 4 — Core Diagnostics, Backend Messages & Documentation
- [ ] Core C++ (`translations/core_*.json`): `Preprocessor.cpp`, `ScheduleSolver.cpp`, `CpSatSolver.cpp`, `MilpSolver.cpp`, `HighsSolver.cpp`, `ScipSolver.cpp`, `CuOptSolver.cpp`, `GreedyHeuristicSolver.cpp`, `JsonSerialization.cpp`, `src/main.cpp` (`--cli`/`--help`).
- [ ] Default example localization (`InstitutionData.cpp` & `web/backend/app/services/project_io.py`): localize display names per active locale while keeping canonical IDs (`T01`, `P01`, `S101`, `T01_MAT`).
- [ ] Backend Python (`web/backend/app/i18n/locales/*.json`): `entities.py`, `conflict_engine.py`, `email_service.py`, `auth.py`, `timetable.py`, `security.py`, `tasks.py`, `time_utils.py`, `professor_accounts.py`, `jobs.py`, `optimization_service.py`, `professor_portal.py`, `deps.py`.
- [ ] Documentation: complete English translation of `README.md` (keeping `README.pt.md` synchronized).
