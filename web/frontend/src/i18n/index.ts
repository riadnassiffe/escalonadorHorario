import i18n from "i18next";
import { initReactI18next } from "react-i18next";

import enCommon from "./locales/en/common.json";
import enAuth from "./locales/en/auth.json";
import enDashboard from "./locales/en/dashboard.json";
import enWorkspace from "./locales/en/workspace.json";

import ptBrCommon from "./locales/pt-BR/common.json";
import ptBrAuth from "./locales/pt-BR/auth.json";
import ptBrDashboard from "./locales/pt-BR/dashboard.json";
import ptBrWorkspace from "./locales/pt-BR/workspace.json";

export type AppLanguage = "en" | "pt-BR";

export function normalizeLanguage(raw?: string | null): AppLanguage {
  if (!raw) return "en";
  const lower = raw.trim().toLowerCase();
  if (lower.startsWith("pt")) return "pt-BR";
  return "en";
}

export function detectInitialLanguage(): AppLanguage {
  try {
    if (typeof window !== "undefined" && window.localStorage) {
      const saved = window.localStorage.getItem("escalonador-ui");
      if (saved) {
        const parsed = JSON.parse(saved);
        const lang = parsed?.state?.language;
        if (typeof lang === "string" && lang.trim().length > 0) {
          return normalizeLanguage(lang);
        }
      }
    }
  } catch {
    // ignore storage errors
  }
  if (typeof navigator !== "undefined" && navigator.language) {
    return normalizeLanguage(navigator.language);
  }
  return "en";
}

export const resources = {
  en: {
    common: enCommon,
    auth: enAuth,
    dashboard: enDashboard,
    workspace: enWorkspace,
  },
  "pt-BR": {
    common: ptBrCommon,
    auth: ptBrAuth,
    dashboard: ptBrDashboard,
    workspace: ptBrWorkspace,
  },
} as const;

if (!i18n.isInitialized) {
  i18n.use(initReactI18next).init({
    resources,
    lng: detectInitialLanguage(),
    fallbackLng: "en",
    defaultNS: "common",
    ns: ["common", "auth", "dashboard", "workspace"],
    interpolation: {
      escapeValue: false,
    },
  });
}

export default i18n;
