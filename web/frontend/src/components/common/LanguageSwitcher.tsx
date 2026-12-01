import { useTranslation } from "react-i18next";
import i18n, { type AppLanguage } from "../../i18n";
import { useUiStore } from "../../store/uiStore";

export function LanguageSwitcher({ className = "" }: { className?: string }) {
  const { t } = useTranslation("common");
  const language = useUiStore((s) => s.language);
  const setLanguage = useUiStore((s) => s.setLanguage);

  const handleChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const next = e.target.value as AppLanguage;
    setLanguage(next);
    void i18n.changeLanguage(next);
  };

  return (
    <select
      aria-label={t("language")}
      value={language}
      onChange={handleChange}
      className={`rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700 ${className}`}
    >
      <option value="en">EN</option>
      <option value="pt-BR">PT-BR</option>
    </select>
  );
}
