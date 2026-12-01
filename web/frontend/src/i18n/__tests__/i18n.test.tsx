import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { apiFetch } from "../../api/client";
import { KpiBanner } from "../../components/layout/KpiBanner";
import i18n, { normalizeLanguage, resources } from "../index";
import { LoginPage } from "../../pages/LoginPage";
import { useUiStore } from "../../store/uiStore";
import type { TimetableResponse } from "../../types";

function collectLeafKeys(obj: Record<string, unknown>, prefix = ""): string[] {
  const keys: string[] = [];
  for (const [k, v] of Object.entries(obj)) {
    const path = prefix ? `${prefix}.${k}` : k;
    if (v !== null && typeof v === "object" && !Array.isArray(v)) {
      keys.push(...collectLeafKeys(v as Record<string, unknown>, path));
    } else {
      keys.push(path);
    }
  }
  return keys.sort();
}

describe("Frontend i18n", () => {
  beforeEach(() => {
    useUiStore.setState({ language: "en" });
    void i18n.changeLanguage("en");
  });

  it("normalizes browser/input locales to supported AppLanguage", () => {
    expect(normalizeLanguage("pt")).toBe("pt-BR");
    expect(normalizeLanguage("pt-BR")).toBe("pt-BR");
    expect(normalizeLanguage("pt_PT")).toBe("pt-BR");
    expect(normalizeLanguage("en-US")).toBe("en");
    expect(normalizeLanguage("fr-FR")).toBe("en");
    expect(normalizeLanguage(undefined)).toBe("en");
  });

  it("maintains 100% key parity between en and pt-BR catalogs across all namespaces", () => {
    for (const ns of ["common", "auth", "dashboard", "workspace"] as const) {
      const enKeys = collectLeafKeys(resources.en[ns]);
      const ptKeys = collectLeafKeys(resources["pt-BR"][ns]);
      expect(ptKeys).toEqual(enKeys);
    }
  });

  it("switches LoginPage and KpiBanner between English and Portuguese", () => {
    const timetable: TimetableResponse = {
      version_id: "v1",
      version_number: 1,
      label: "v1",
      alocacoes: [],
      salas_teoricas_designadas: {},
      estatisticas: { status: "NAO_EXECUTADO", tempo_execucao_ms: 0 },
      mensagens_diagnostico: [],
      conflitos: {},
    };

    render(
      <MemoryRouter>
        <LoginPage />
        <KpiBanner timetable={timetable} />
      </MemoryRouter>
    );

    expect(screen.getByText("Multi-Institution Web Platform")).toBeTruthy();
    expect(screen.getByText("Allocated Lessons")).toBeTruthy();
    expect(screen.getByText("NOT RUN")).toBeTruthy();

    fireEvent.change(screen.getByLabelText("Language"), { target: { value: "pt-BR" } });

    expect(screen.getByText("Sistema Web Multi-Institucional")).toBeTruthy();
    expect(screen.getByText("Aulas Alocadas")).toBeTruthy();
    expect(screen.getByText("NAO_EXECUTADO")).toBeTruthy();
  });

  it("sends Accept-Language header matching active store language in apiFetch", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ ok: true }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      })
    );
    vi.stubGlobal("fetch", fetchMock);

    useUiStore.setState({ language: "pt-BR" });
    await apiFetch("/health");

    const [, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    const headers = init.headers as Headers;
    expect(headers.get("Accept-Language")).toBe("pt-BR");

    vi.unstubAllGlobals();
  });
});
