from __future__ import annotations

import io
import csv
from typing import Any

from jinja2 import Template

from app.i18n import (
    DEFAULT_LOCALE,
    day_long_names,
    day_short_names,
    normalize_locale,
    regime_semester_label,
    room_type_label,
    semester_allocated_label,
    shift_label,
    solver_status_label,
    t,
)
from app.services.conflict_engine import ProjectSnapshot
from app.services.time_utils import (
    ALL_DAYS,
    compute_implicit_breaks,
    format_duration_ms,
    minutes_to_time_str,
    time_str_to_minutes,
)


def export_csv_report(snap: ProjectSnapshot, locale: str = DEFAULT_LOCALE) -> str:
    loc = normalize_locale(locale)
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";", lineterminator="\n")
    writer.writerow(t("csv.header", loc))
    day_shorts = day_short_names(loc)
    yes_label = t("bool.yes", loc)
    no_label = t("bool.no", loc)
    for a in snap.alocacoes:
        sem_aloc = a.get("semestre_alocado", 1)
        sem_label = semester_allocated_label(int(sem_aloc), loc)
        profs = ", ".join(snap.professores.get(p, {}).get("nome", p) for p in a.get("professores", []))
        turmas = ", ".join(snap.turmas.get(t_code, {}).get("nome", t_code) for t_code in a.get("turmas", []))
        salas = ", ".join(snap.salas.get(s, {}).get("nome", s) for s in a.get("salas", []))
        dur = int(a["end_min"]) - int(a["start_min"])
        writer.writerow([
            a["aula_id"],
            a["disciplina_nome"],
            a.get("tipo", "TEORICA"),
            regime_semester_label(a, loc),
            sem_label,
            day_shorts.get(a["dia"], a["dia"]),
            minutes_to_time_str(a["start_min"]),
            minutes_to_time_str(a["end_min"]),
            dur,
            profs,
            turmas,
            salas,
            yes_label if a.get("is_pinned") else no_label,
        ])
    return buf.getvalue()


HTML_TEMPLATE = Template("""<!DOCTYPE html>
<html lang="{{ html_lang }}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{{ labels.title }}</title>
<style>
  :root {
    --bg: #f8fafc; --card: #ffffff; --border: #cbd5e1; --text: #0f172a;
    --muted: #475569; --accent: #2563eb; --break-bg: #fef3c7; --break-text: #92400e;
  }
  * { box-sizing: border-box; }
  body { font-family: system-ui, -apple-system, sans-serif; background: var(--bg); color: var(--text); margin: 0; padding: 24px; }
  .header { margin-bottom: 24px; }
  .kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; margin-bottom: 24px; }
  .kpi { background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 12px 16px; }
  .kpi-label { font-size: 12px; color: var(--muted); text-transform: uppercase; }
  .kpi-val { font-size: 20px; font-weight: 700; margin-top: 4px; }
  .section-card { background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 18px; margin-bottom: 24px; break-inside: avoid; }
  h2 { margin: 0 0 6px; font-size: 18px; }
  .subtitle { margin: 0 0 12px; color: var(--muted); font-size: 13px; }
  table.timetable { width: 100%; border-collapse: collapse; font-size: 12px; }
  table.timetable th, table.timetable td { border: 1px solid var(--border); padding: 6px 8px; vertical-align: top; text-align: left; }
  table.timetable th { background: #e2e8f0; font-weight: 600; text-align: center; }
  .time-col { width: 105px; font-weight: 600; text-align: center !important; background: #f1f5f9; white-space: nowrap; }
  .break-row td { background: var(--break-bg); color: var(--break-text); text-align: center !important; font-weight: 600; }
  .lesson-card { border-left: 4px solid var(--accent); background: #eff6ff; padding: 4px 6px; border-radius: 4px; margin-bottom: 4px; }
  .lesson-card.lab { border-left-color: #db2777; background: #fdf2f8; }
  .lesson-card.esp { border-left-color: #7c3aed; background: #f5f3ff; }
  .badge { display: inline-block; font-size: 10px; padding: 1px 5px; border-radius: 999px; background: #e2e8f0; margin-top: 2px; }
  @media print {
    body { background: #fff; padding: 8px; }
    .section-card { box-shadow: none; page-break-inside: avoid; }
  }
</style>
</head>
<body>
  <div class="header">
    <h1>{{ project_name }}</h1>
    <p class="subtitle">{{ labels.subtitle }}</p>
  </div>
  <div class="kpis">
    <div class="kpi"><div class="kpi-label">{{ labels.kpi_status }}</div><div class="kpi-val">{{ status_label }}</div></div>
    <div class="kpi"><div class="kpi-label">{{ labels.kpi_time }}</div><div class="kpi-val">{{ tempo_execucao_formatado }}</div></div>
    <div class="kpi"><div class="kpi-label">{{ labels.kpi_allocated }}</div><div class="kpi-val">{{ stats.get("total_aulas_alocadas", 0) }} / {{ stats.get("total_aulas_esperadas", 0) }}</div></div>
    <div class="kpi"><div class="kpi-label">{{ labels.kpi_gaps }}</div><div class="kpi-val">{{ stats.get("penalidade_janelas_J", 0) }} min</div></div>
    <div class="kpi"><div class="kpi-label">{{ labels.kpi_days }}</div><div class="kpi-val">{{ stats.get("penalidade_dias_D", 0) }}</div></div>
    <div class="kpi"><div class="kpi-label">{{ labels.kpi_class_gaps }}</div><div class="kpi-val">{{ stats.get("penalidade_lacunas_turma_JG", 0) }} min</div></div>
  </div>

  {% for section in sections %}
  <div class="section-card">
    <h2>{{ section.title }}</h2>
    <p class="subtitle">{{ section.subtitle }}</p>
    <table class="timetable">
      <thead>
        <tr>
          <th>{{ labels.col_time }}</th>
          {% for d in days %}<th>{{ day_names[d] }}</th>{% endfor %}
        </tr>
      </thead>
      <tbody>
        {% for row in section.rows %}
        <tr class="{{ 'break-row' if row.is_break else '' }}">
          <td class="time-col">{{ row.label }}</td>
          {% if row.is_break %}
            <td colspan="5">{{ labels.break_label }}</td>
          {% else %}
            {% for d in days %}
            <td>
              {% for card in row.cells[d] %}
              <div class="lesson-card {{ 'lab' if card.tipo == 'LABORATORIO' else ('esp' if card.tipo == 'ESPECIAL' else '') }}">
                <strong>{{ card.disciplina_nome }}</strong>{% if card.is_pinned %} 📌{% endif %}<br>
                <span>{{ card.meta }}</span><br>
                <span class="badge">{{ card.regime_label }}</span>
              </div>
              {% endfor %}
            </td>
            {% endfor %}
          {% endif %}
        </tr>
        {% endfor %}
      </tbody>
    </table>
  </div>
  {% endfor %}
</body>
</html>""")


def export_html_report(
    project_name: str,
    snap: ProjectSnapshot,
    stats: dict[str, Any],
    salas_designadas: dict[str, str],
    locale: str = DEFAULT_LOCALE,
) -> str:
    loc = normalize_locale(locale)
    sections = []

    # 1. Turmas
    for t_code, turma_obj in snap.turmas.items():
        intervals_set: set[tuple[int, int]] = set()
        break_set: set[tuple[int, int]] = set()
        for a in snap.alocacoes:
            if t_code in a.get("turmas", []):
                intervals_set.add((int(a["start_min"]), int(a["end_min"])))
        for d in turma_obj.get("dias_letivos", ALL_DAYS):
            exc = (turma_obj.get("excecoes_por_dia") or {}).get(d)
            slots = exc.get("slots", []) if exc else (turma_obj.get("jornada_padrao") or {}).get("slots", [])
            for s in slots:
                intervals_set.add((time_str_to_minutes(s["inicio"]), time_str_to_minutes(s["fim"])))
            for br in compute_implicit_breaks(slots):
                intervals_set.add(br)
                break_set.add(br)

        rows = []
        for s_m, e_m in sorted(intervals_set):
            is_brk = (s_m, e_m) in break_set and not any(
                t_code in a.get("turmas", []) and int(a["start_min"]) == s_m and int(a["end_min"]) == e_m
                for a in snap.alocacoes
            )
            cells = {d: [] for d in ALL_DAYS}
            if not is_brk:
                for a in snap.alocacoes:
                    if t_code in a.get("turmas", []) and int(a["start_min"]) == s_m and int(a["end_min"]) == e_m:
                        profs = ", ".join(snap.professores.get(p, {}).get("nome", p) for p in a.get("professores", []))
                        salas = ", ".join(snap.salas.get(s, {}).get("nome", s) for s in a.get("salas", []))
                        cells[a["dia"]].append({
                            "disciplina_nome": a["disciplina_nome"],
                            "tipo": a.get("tipo", "TEORICA"),
                            "is_pinned": a.get("is_pinned", False),
                            "meta": f"{profs} | {salas}",
                            "regime_label": regime_semester_label(a, loc),
                        })
            rows.append({
                "label": f"{minutes_to_time_str(s_m)} - {minutes_to_time_str(e_m)}",
                "is_break": is_brk,
                "cells": cells,
            })

        sala_teo = turma_obj.get("sala_teorica_id") or salas_designadas.get(t_code, "Auto")
        sections.append({
            "title": t("html.class_title", loc, name=turma_obj["nome"], code=t_code),
            "subtitle": t(
                "html.class_subtitle",
                loc,
                shift=shift_label(turma_obj.get("turno", "MANHA"), loc),
                room=sala_teo,
            ),
            "rows": rows,
        })

    # 2. Professores
    for p_code, p in snap.professores.items():
        p_alocs = [a for a in snap.alocacoes if p_code in a.get("professores", [])]
        intervals_set = {(int(a["start_min"]), int(a["end_min"])) for a in p_alocs}
        rows = []
        for s_m, e_m in sorted(intervals_set):
            cells = {d: [] for d in ALL_DAYS}
            for a in p_alocs:
                if int(a["start_min"]) == s_m and int(a["end_min"]) == e_m:
                    turmas = ", ".join(snap.turmas.get(tc, {}).get("nome", tc) for tc in a.get("turmas", []))
                    salas = ", ".join(snap.salas.get(s, {}).get("nome", s) for s in a.get("salas", []))
                    cells[a["dia"]].append({
                        "disciplina_nome": a["disciplina_nome"],
                        "tipo": a.get("tipo", "TEORICA"),
                        "is_pinned": a.get("is_pinned", False),
                        "meta": f"{turmas} | {salas}",
                        "regime_label": regime_semester_label(a, loc),
                    })
            rows.append({
                "label": f"{minutes_to_time_str(s_m)} - {minutes_to_time_str(e_m)}",
                "is_break": False,
                "cells": cells,
            })
        sections.append({
            "title": t("html.prof_title", loc, name=p["nome"], code=p_code),
            "subtitle": t("html.prof_subtitle", loc, count=len(p_alocs)),
            "rows": rows,
        })

    # 3. Salas
    for r_code, r in snap.salas.items():
        r_alocs = [a for a in snap.alocacoes if r_code in a.get("salas", [])]
        intervals_set = {(int(a["start_min"]), int(a["end_min"])) for a in r_alocs}
        rows = []
        for s_m, e_m in sorted(intervals_set):
            cells = {d: [] for d in ALL_DAYS}
            for a in r_alocs:
                if int(a["start_min"]) == s_m and int(a["end_min"]) == e_m:
                    turmas = ", ".join(snap.turmas.get(tc, {}).get("nome", tc) for tc in a.get("turmas", []))
                    profs = ", ".join(snap.professores.get(p, {}).get("nome", p) for p in a.get("professores", []))
                    cells[a["dia"]].append({
                        "disciplina_nome": a["disciplina_nome"],
                        "tipo": a.get("tipo", "TEORICA"),
                        "is_pinned": a.get("is_pinned", False),
                        "meta": f"{turmas} | {profs}",
                        "regime_label": regime_semester_label(a, loc),
                    })
            rows.append({
                "label": f"{minutes_to_time_str(s_m)} - {minutes_to_time_str(e_m)}",
                "is_break": False,
                "cells": cells,
            })
        sections.append({
            "title": t("html.room_title", loc, name=r["nome"], code=r_code),
            "subtitle": t(
                "html.room_subtitle",
                loc,
                room_type=room_type_label(r.get("tipo", "TEORICA"), loc),
                capacity=r.get("capacidade", 40),
            ),
            "rows": rows,
        })

    labels = {
        "title": t("html.title", loc, project_name=project_name),
        "subtitle": t("html.subtitle", loc),
        "kpi_status": t("html.kpi_status", loc),
        "kpi_time": t("html.kpi_time", loc),
        "kpi_allocated": t("html.kpi_allocated", loc),
        "kpi_gaps": t("html.kpi_gaps", loc),
        "kpi_days": t("html.kpi_days", loc),
        "kpi_class_gaps": t("html.kpi_class_gaps", loc),
        "col_time": t("html.col_time", loc),
        "break_label": t("html.break_label", loc),
    }
    raw_status = str((stats or {}).get("status", "NAO_EXECUTADO"))
    return HTML_TEMPLATE.render(
        html_lang=loc,
        labels=labels,
        project_name=project_name,
        stats=stats or {},
        status_label=solver_status_label(raw_status, loc),
        tempo_execucao_formatado=format_duration_ms(float((stats or {}).get("tempo_execucao_ms", 0) or 0)),
        sections=sections,
        days=ALL_DAYS,
        day_names=day_long_names(loc),
    )
