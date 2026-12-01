from __future__ import annotations

import json
from pathlib import Path

import pytest
from httpx import AsyncClient

from app.i18n import normalize_locale
from tests.conftest import register_and_login


def _leaf_keys(obj: dict, prefix: str = "") -> list[str]:
    keys: list[str] = []
    for k, v in obj.items():
        path = f"{prefix}.{k}" if prefix else k
        if isinstance(v, dict):
            keys.extend(_leaf_keys(v, path))
        else:
            keys.append(path)
    return sorted(keys)


def test_normalize_locale():
    assert normalize_locale(None) == "en"
    assert normalize_locale("") == "en"
    assert normalize_locale("en-US") == "en"
    assert normalize_locale("pt") == "pt-BR"
    assert normalize_locale("pt-BR") == "pt-BR"
    assert normalize_locale("pt_PT") == "pt-BR"
    assert normalize_locale("fr-FR") == "en"
    assert normalize_locale("pt-BR,pt;q=0.9,en-US;q=0.8") == "pt-BR"
    assert normalize_locale("en-US,en;q=0.9,pt-BR;q=0.5") == "en"
    assert normalize_locale("es-ES;q=0.9,pt-BR;q=0.8") == "pt-BR"


def test_backend_locale_catalogs_parity():
    locales_dir = Path(__file__).resolve().parent.parent / "app" / "i18n" / "locales"
    en_data = json.loads((locales_dir / "en.json").read_text(encoding="utf-8"))
    pt_data = json.loads((locales_dir / "pt-BR.json").read_text(encoding="utf-8"))
    assert _leaf_keys(en_data) == _leaf_keys(pt_data)


@pytest.mark.asyncio
async def test_localized_csv_and_html_exports(client: AsyncClient):
    auth = await register_and_login(client, email="i18n_exports@inst.br")
    headers = {"Authorization": f"Bearer {auth['access_token']}"}

    proj = (
        await client.post(
            "/api/v1/projects",
            headers=headers,
            json={"name": "Localized Exports", "load_default_example": True},
        )
    ).json()
    pid = proj["id"]

    # Default / explicit English export
    csv_en = await client.get(f"/api/v1/projects/{pid}/export/csv?lang=en", headers=headers)
    assert csv_en.status_code == 200
    en_header = csv_en.text.splitlines()[0].split(";")
    assert len(en_header) == 13
    assert en_header[0] == "Lesson_ID"
    assert en_header[1] == "Subject"

    html_en = await client.get(f"/api/v1/projects/{pid}/export/html?lang=en", headers=headers)
    assert html_en.status_code == 200
    assert '<html lang="en">' in html_en.text
    assert "Allocated Lessons" in html_en.text
    assert '<table class="timetable">' in html_en.text

    # Portuguese via query param
    csv_pt = await client.get(f"/api/v1/projects/{pid}/export/csv?lang=pt-BR", headers=headers)
    assert csv_pt.status_code == 200
    pt_header = csv_pt.text.splitlines()[0].split(";")
    assert len(pt_header) == 13
    assert pt_header[0] == "Aula_ID"
    assert pt_header[1] == "Disciplina"

    # Portuguese via Accept-Language header
    html_pt = await client.get(
        f"/api/v1/projects/{pid}/export/html",
        headers={**headers, "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8"},
    )
    assert html_pt.status_code == 200
    assert '<html lang="pt-BR">' in html_pt.text
    assert "Aulas Alocadas" in html_pt.text
    assert '<table class="timetable">' in html_pt.text
