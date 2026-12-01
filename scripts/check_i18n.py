#!/usr/bin/env python3
"""Verify i18n catalog parity, key references, regression locks, progress report, and scaffolding."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "translations" / "i18n_manifest.json"
PT_ACCENT_LITERAL_RE = re.compile(r'["\'][^"\']*[áàâãéêíóôõúçÁÀÂÃÉÊÍÓÔÕÚÇ][^"\']*["\']')
CORE_TR_RE = re.compile(r'\bi18n::tr(?:Fmt)?\s*\(\s*"([^"]+)"')


def collect_leaf_keys(obj: object, prefix: str = "") -> set[str]:
    if not isinstance(obj, dict):
        return {prefix} if prefix else set()
    keys: set[str] = set()
    for k, v in obj.items():
        path = f"{prefix}.{k}" if prefix else str(k)
        if isinstance(v, dict):
            keys |= collect_leaf_keys(v, path)
        else:
            keys.add(path)
    return keys


def check_json_pair(en_path: Path, pt_path: Path, label: str) -> list[str]:
    errors: list[str] = []
    if not en_path.exists():
        return [f"[{label}] Missing English catalog: {en_path}"]
    if not pt_path.exists():
        return [f"[{label}] Missing pt-BR catalog: {pt_path}"]

    try:
        en_data = json.loads(en_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"[{label}] Invalid JSON in {en_path}: {exc}"]
    try:
        pt_data = json.loads(pt_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"[{label}] Invalid JSON in {pt_path}: {exc}"]

    en_keys = collect_leaf_keys(en_data)
    pt_keys = collect_leaf_keys(pt_data)

    missing_pt = sorted(en_keys - pt_keys)
    extra_pt = sorted(pt_keys - en_keys)
    if missing_pt:
        errors.append(f"[{label}] Missing pt-BR keys: {missing_pt}")
    if extra_pt:
        errors.append(f"[{label}] Extra pt-BR keys not in en: {extra_pt}")
    return errors


def extract_cpp_tr_calls(cpp_text: str) -> list[str]:
    """Extract tr("...") string literals, concatenating adjacent C++ string literals."""
    results: list[str] = []
    i = 0
    n = len(cpp_text)
    pattern = re.compile(r"\btr\s*\(")
    while i < n:
        m = pattern.search(cpp_text, i)
        if not m:
            break
        pos = m.end()
        while pos < n and cpp_text[pos].isspace():
            pos += 1
        if pos >= n or cpp_text[pos] != '"':
            i = m.end()
            continue

        parts: list[str] = []
        while pos < n and cpp_text[pos] == '"':
            pos += 1
            buf: list[str] = []
            while pos < n:
                ch = cpp_text[pos]
                if ch == "\\" and pos + 1 < n:
                    nxt = cpp_text[pos + 1]
                    if nxt == "n":
                        buf.append("\n")
                    elif nxt == "t":
                        buf.append("\t")
                    elif nxt == '"':
                        buf.append('"')
                    elif nxt == "\\":
                        buf.append("\\")
                    else:
                        buf.append(nxt)
                    pos += 2
                elif ch == '"':
                    pos += 1
                    break
                else:
                    buf.append(ch)
                    pos += 1
            parts.append("".join(buf))
            while pos < n and cpp_text[pos].isspace():
                pos += 1

        results.append("".join(parts))
        i = pos
    return results


def strip_comments_for_scan(text: str, suffix: str) -> list[tuple[int, str]]:
    """Returns (line_number, code_line) excluding single-line and block comments."""
    lines: list[tuple[int, str]] = []
    in_block = False
    is_python = suffix == ".py"
    for idx, raw in enumerate(text.splitlines(), 1):
        s = raw.strip()
        if is_python:
            if s.startswith("#"):
                continue
            lines.append((idx, raw))
            continue

        # C++ / TS block comment tracking
        if in_block:
            end = raw.find("*/")
            if end == -1:
                continue
            raw = raw[end + 2 :]
            in_block = False

        while "/*" in raw:
            start = raw.find("/*")
            end = raw.find("*/", start + 2)
            if end == -1:
                raw = raw[:start]
                in_block = True
                break
            raw = raw[:start] + " " + raw[end + 2 :]

        # Strip // line comments outside quotes simply by checking leading //
        if raw.strip().startswith("//"):
            continue
        lines.append((idx, raw))
    return lines


def check_desktop_catalog(manifest: dict) -> list[str]:
    errors: list[str] = []
    cat_path = ROOT / "translations" / "desktop_pt_BR.json"
    if not cat_path.exists():
        return [f"[desktop] Missing catalog: {cat_path}"]

    try:
        cat = json.loads(cat_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"[desktop] Invalid JSON in {cat_path}: {exc}"]

    if not isinstance(cat, dict):
        return [f"[desktop] Root of {cat_path} must be a JSON object"]

    for ctx, entries in cat.items():
        if not isinstance(entries, dict):
            errors.append(f"[desktop] Context '{ctx}' must map to an object")
            continue
        for k, v in entries.items():
            if not isinstance(v, str) or not v.strip():
                errors.append(f"[desktop] Empty or non-string translation for '{ctx}.{k}'")

    global_ctx = cat.get("_global", {})
    for rel in manifest.get("desktop_tr_scanned_files", []):
        fpath = ROOT / rel
        if not fpath.exists():
            errors.append(f"[desktop] Missing scanned file: {rel}")
            continue
        cls_name = fpath.stem
        ctx = cat.get(f"scheduler::ui::{cls_name}", cat.get(cls_name, {}))
        tr_strings = extract_cpp_tr_calls(fpath.read_text(encoding="utf-8"))
        missing = sorted({s for s in tr_strings if s not in ctx and s not in global_ctx})
        if missing:
            errors.append(f"[desktop] {rel} tr() strings missing from desktop_pt_BR.json: {missing}")

    return errors


def check_core_tr_keys(manifest: dict) -> list[str]:
    errors: list[str] = []
    core_en_path = ROOT / "translations" / "core_en.json"
    core_pt_path = ROOT / "translations" / "core_pt_BR.json"
    if not core_en_path.exists() or not core_pt_path.exists():
        return []
    en_keys = set(json.loads(core_en_path.read_text(encoding="utf-8")).keys())
    pt_keys = set(json.loads(core_pt_path.read_text(encoding="utf-8")).keys())

    for rel in manifest.get("core_tr_scanned_files", []):
        fpath = ROOT / rel
        if not fpath.exists():
            errors.append(f"[core] Missing scanned file: {rel}")
            continue
        refs = sorted(set(CORE_TR_RE.findall(fpath.read_text(encoding="utf-8"))))
        missing_en = [k for k in refs if k not in en_keys]
        missing_pt = [k for k in refs if k not in pt_keys]
        if missing_en:
            errors.append(f"[core] {rel} references keys missing in core_en.json: {missing_en}")
        if missing_pt:
            errors.append(f"[core] {rel} references keys missing in core_pt_BR.json: {missing_pt}")
    return errors


def check_locked_files(manifest: dict) -> list[str]:
    errors: list[str] = []
    for rel in manifest.get("locked_no_pt_literals", []):
        fpath = ROOT / rel
        if not fpath.exists():
            errors.append(f"[regression-lock] Missing locked file: {rel}")
            continue
        for lineno, line in strip_comments_for_scan(fpath.read_text(encoding="utf-8"), fpath.suffix):
            m = PT_ACCENT_LITERAL_RE.search(line)
            if m:
                errors.append(
                    f"[regression-lock] {rel}:{lineno} contains hardcoded Portuguese literal: {m.group(0)}"
                )
    return errors


def print_migration_report() -> int:
    groups = {
        "Desktop Qt 6 (src/ui/*.cpp)": sorted(ROOT.glob("src/ui/*.cpp")),
        "Core / Solver / CLI (C++)": sorted(
            list(ROOT.glob("src/model/*.cpp"))
            + list(ROOT.glob("src/solver/*.cpp"))
            + list(ROOT.glob("src/serialization/*.cpp"))
            + [ROOT / "src/main.cpp", ROOT / "src/cli_main.cpp"]
        ),
        "Web Frontend (TS/TSX)": sorted(
            p
            for p in ROOT.glob("web/frontend/src/**/*.ts*")
            if "__tests__" not in str(p) and "locales" not in str(p)
        ),
        "Web Backend (Python)": sorted(ROOT.glob("web/backend/app/**/*.py")),
    }
    print("=== i18n Remaining Portuguese String Literals Report ===")
    total_hits = 0
    for label, paths in groups.items():
        hits_list: list[tuple[int, str]] = []
        for p in paths:
            if not p.exists():
                continue
            cnt = sum(
                1
                for _, line in strip_comments_for_scan(p.read_text(encoding="utf-8", errors="ignore"), p.suffix)
                if PT_ACCENT_LITERAL_RE.search(line)
            )
            if cnt:
                hits_list.append((cnt, str(p.relative_to(ROOT))))
        hits_list.sort(reverse=True)
        group_sum = sum(c for c, _ in hits_list)
        total_hits += group_sum
        print(f"\n{label}: {group_sum} line(s) across {len(hits_list)} file(s)")
        for c, rel in hits_list:
            print(f"  {c:4d}  {rel}")
    print(f"\nTotal remaining lines with accented Portuguese literals: {total_hits}")
    return 0


def _mark_todo(obj: object, lang: str) -> object:
    if isinstance(obj, dict):
        return {k: _mark_todo(v, lang) for k, v in obj.items()}
    if isinstance(obj, list):
        return [f"[TODO:{lang}] {item}" if isinstance(item, str) else item for item in obj]
    if isinstance(obj, str):
        return f"[TODO:{lang}] {obj}"
    return obj


def scaffold_language(lang: str, dry_run: bool) -> int:
    lang_norm = lang.strip()
    if not lang_norm or lang_norm in ("en", "pt-BR", "pt_BR"):
        print(f"Invalid or already-base target language: '{lang_norm}'", file=sys.stderr)
        return 1
    lang_file = lang_norm.replace("-", "_")

    plans: list[tuple[Path, object]] = []

    # 1. Core C++ catalog
    core_en = json.loads((ROOT / "translations" / "core_en.json").read_text(encoding="utf-8"))
    plans.append((ROOT / "translations" / f"core_{lang_file}.json", _mark_todo(core_en, lang_norm)))

    # 2. Desktop Qt catalog (keys from desktop_pt_BR.json, values marked TODO from English keys)
    desktop_pt = json.loads((ROOT / "translations" / "desktop_pt_BR.json").read_text(encoding="utf-8"))
    desktop_skel = {
        ctx: {src_en: f"[TODO:{lang_norm}] {src_en}" for src_en in entries}
        for ctx, entries in desktop_pt.items()
        if isinstance(entries, dict)
    }
    plans.append((ROOT / "translations" / f"desktop_{lang_file}.json", desktop_skel))

    # 3. Web Frontend namespaces
    fe_en_dir = ROOT / "web" / "frontend" / "src" / "i18n" / "locales" / "en"
    fe_out_dir = ROOT / "web" / "frontend" / "src" / "i18n" / "locales" / lang_norm
    for en_file in sorted(fe_en_dir.glob("*.json")):
        data = json.loads(en_file.read_text(encoding="utf-8"))
        plans.append((fe_out_dir / en_file.name, _mark_todo(data, lang_norm)))

    # 4. Web Backend catalog
    be_en = json.loads(
        (ROOT / "web" / "backend" / "app" / "i18n" / "locales" / "en.json").read_text(encoding="utf-8")
    )
    plans.append((ROOT / "web" / "backend" / "app" / "i18n" / "locales" / f"{lang_norm}.json", _mark_todo(be_en, lang_norm)))

    for path, content in plans:
        rel = path.relative_to(ROOT)
        if dry_run:
            print(f"[DRY-RUN] Would write {rel}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(content, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"[CREATED] {rel}")
    return 0


def run_checks() -> int:
    if not MANIFEST_PATH.exists():
        print(f"Missing i18n manifest: {MANIFEST_PATH}", file=sys.stderr)
        return 1
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    errors: list[str] = []
    errors.extend(
        check_json_pair(ROOT / "translations" / "core_en.json", ROOT / "translations" / "core_pt_BR.json", "core")
    )

    fe_dir = ROOT / "web" / "frontend" / "src" / "i18n" / "locales"
    for ns in ("common", "auth", "dashboard", "workspace"):
        errors.extend(
            check_json_pair(fe_dir / "en" / f"{ns}.json", fe_dir / "pt-BR" / f"{ns}.json", f"frontend/{ns}")
        )

    be_dir = ROOT / "web" / "backend" / "app" / "i18n" / "locales"
    errors.extend(check_json_pair(be_dir / "en.json", be_dir / "pt-BR.json", "backend"))

    errors.extend(check_desktop_catalog(manifest))
    errors.extend(check_core_tr_keys(manifest))
    errors.extend(check_locked_files(manifest))

    if errors:
        print("i18n check FAILED:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print("[OK] All core, desktop, frontend, and backend i18n catalogs, keys, and regression locks passed.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="i18n parity, regression, report, and scaffold tool")
    parser.add_argument("--report", action="store_true", help="Print remaining Portuguese literal counts by layer")
    parser.add_argument("--scaffold", metavar="LANG", help="Generate skeleton translation catalogs for a new language")
    parser.add_argument("--dry-run", action="store_true", help="Preview --scaffold files without writing")
    args = parser.parse_args()

    if args.report:
        return print_migration_report()
    if args.scaffold:
        return scaffold_language(args.scaffold, args.dry_run)
    return run_checks()


if __name__ == "__main__":
    raise SystemExit(main())
