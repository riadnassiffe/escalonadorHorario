from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from fastapi import Query, Request

SUPPORTED_LOCALES: tuple[str, ...] = ("en", "pt-BR")
DEFAULT_LOCALE: str = "en"
_LOCALES_DIR = Path(__file__).resolve().parent / "locales"


@lru_cache(maxsize=4)
def _load_catalog(locale: str) -> dict[str, Any]:
    path = _LOCALES_DIR / f"{locale}.json"
    if not path.exists():
        path = _LOCALES_DIR / f"{DEFAULT_LOCALE}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _match_single_locale(token: str) -> str | None:
    norm = token.strip().lower().replace("_", "-")
    if not norm:
        return None
    if norm.startswith("pt"):
        return "pt-BR"
    if norm.startswith("en"):
        return "en"
    return None


def normalize_locale(raw: str | None) -> str:
    """Normalizes a single locale string or an Accept-Language header into 'en' or 'pt-BR'."""
    if not raw or not raw.strip():
        return DEFAULT_LOCALE

    candidates: list[tuple[float, int, str]] = []
    for idx, part in enumerate(raw.split(",")):
        segs = [s.strip() for s in part.split(";") if s.strip()]
        if not segs:
            continue
        lang_tag = segs[0]
        q = 1.0
        for s in segs[1:]:
            if s.lower().startswith("q="):
                try:
                    q = float(s[2:])
                except ValueError:
                    q = 0.0
        matched = _match_single_locale(lang_tag)
        if matched is not None and q > 0.0:
            candidates.append((q, -idx, matched))

    if not candidates:
        return DEFAULT_LOCALE
    candidates.sort(reverse=True)
    return candidates[0][2]


def get_request_locale(
    request: Request,
    lang: str | None = Query(default=None, description="Response/report language (en or pt-BR)"),
) -> str:
    """FastAPI dependency resolving locale from ?lang= query param or Accept-Language header."""
    if lang is not None and lang.strip():
        return normalize_locale(lang)
    return normalize_locale(request.headers.get("accept-language"))


def _lookup(catalog: dict[str, Any], key: str) -> Any:
    if key in catalog:
        return catalog[key]
    cur: Any = catalog
    for part in key.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return None
    return cur


def t(key: str, locale: str = DEFAULT_LOCALE, **kwargs: Any) -> Any:
    loc = normalize_locale(locale)
    val = _lookup(_load_catalog(loc), key)
    if val is None and loc != DEFAULT_LOCALE:
        val = _lookup(_load_catalog(DEFAULT_LOCALE), key)
    if val is None:
        return key
    if isinstance(val, str) and kwargs:
        return val.format(**kwargs)
    return val


def day_long_names(locale: str = DEFAULT_LOCALE) -> dict[str, str]:
    return dict(t("days_long", locale))


def day_short_names(locale: str = DEFAULT_LOCALE) -> dict[str, str]:
    return dict(t("days_short", locale))


def shift_label(shift: str, locale: str = DEFAULT_LOCALE) -> str:
    shifts = t("shifts", locale)
    return shifts.get(shift, shift) if isinstance(shifts, dict) else shift


def room_type_label(tipo: str, locale: str = DEFAULT_LOCALE) -> str:
    types = t("room_types", locale)
    return types.get(tipo, tipo) if isinstance(types, dict) else tipo


def solver_status_label(status: str, locale: str = DEFAULT_LOCALE) -> str:
    statuses = t("solver_status", locale)
    return statuses.get(status, status) if isinstance(statuses, dict) else status


def regime_semester_label(aloc: dict[str, Any], locale: str = DEFAULT_LOCALE) -> str:
    if aloc.get("regime") == "ANUAL":
        return str(t("regime.annual", locale))
    sem = aloc.get("semestre")
    sem_aloc = aloc.get("semestre_alocado", 1)
    if sem == "1" or sem_aloc == 1:
        return str(t("regime.semester_1", locale))
    if sem == "2" or sem_aloc == 2:
        return str(t("regime.semester_2", locale))
    return str(t("regime.semester", locale))


def semester_allocated_label(sem_aloc: int, locale: str = DEFAULT_LOCALE) -> str:
    if sem_aloc == 3:
        return str(t("semester_allocated.full_year", locale))
    if sem_aloc == 2:
        return str(t("semester_allocated.sem_2", locale))
    return str(t("semester_allocated.sem_1", locale))
