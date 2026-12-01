#pragma once

/**
 * @file I18n.h
 * @brief Pure C++20 internationalization (i18n) catalog and locale helpers for core, CLI, and reports.
 */

#include "model/Lesson.h"
#include "model/TimeSlot.h"
#include <string>
#include <vector>

namespace scheduler::i18n {

/**
 * @enum Locale
 * @brief Supported application locales. English (En) is the base language.
 */
enum class Locale {
    En,
    PtBr
};

/**
 * @brief Parses a locale string (e.g., "en", "en-US", "pt", "pt-BR", "pt_BR") into Locale.
 * Unknown or empty values default to Locale::En.
 */
Locale parseLocale(const std::string& raw);

/**
 * @brief Returns the canonical BCP-47 code ("en" or "pt-BR") for a Locale.
 */
std::string localeCode(Locale loc);

/**
 * @brief Detects the system locale from SCHEDULER_LANG, LC_ALL, LC_MESSAGES, or LANG.
 */
Locale detectSystemLocale();

/**
 * @brief Sets the active process-wide core/report locale (thread-safe).
 */
void setLocale(Locale loc);

/**
 * @brief Returns the active process-wide core/report locale (thread-safe).
 */
Locale currentLocale();

/**
 * @brief Translates a message key using the active locale (falls back to English, then key).
 */
std::string tr(const std::string& key);

/**
 * @brief Translates a message key using an explicit locale (falls back to English, then key).
 */
std::string tr(const std::string& key, Locale loc);

/**
 * @brief Translates a message key and substitutes {0}, {1}, ... placeholders using active locale.
 */
std::string trFmt(const std::string& key, const std::vector<std::string>& args);

/**
 * @brief Translates a message key and substitutes {0}, {1}, ... placeholders using explicit locale.
 */
std::string trFmt(const std::string& key, const std::vector<std::string>& args, Locale loc);

/**
 * @brief Returns localized short weekday label (e.g., "Mon"/"Seg").
 */
std::string dayShortLabel(model::DayOfWeek day, Locale loc = currentLocale());

/**
 * @brief Returns localized full weekday label (e.g., "Monday"/"Segunda-feira").
 */
std::string dayLongLabel(model::DayOfWeek day, Locale loc = currentLocale());

/**
 * @brief Returns localized shift label (e.g., "Morning"/"Manhã").
 */
std::string shiftLabel(model::ShiftType shift, Locale loc = currentLocale());

/**
 * @brief Returns localized room/lesson type label from canonical code ("TEORICA", "LABORATORIO", "ESPECIAL").
 */
std::string roomTypeLabel(const std::string& tipo, Locale loc = currentLocale());

/**
 * @brief Returns localized regime and semester label for a lesson allocation.
 */
std::string regimeSemesterLabel(model::RegimeDisciplina regime,
                                model::SemestreLetivo sem,
                                int semestre_alocado,
                                Locale loc = currentLocale());

/**
 * @brief Returns localized label for semestre_alocado (3 -> Full Year, 2 -> 2nd Sem, 1 -> 1st Sem).
 */
std::string semesterAllocatedLabel(int semestre_alocado, Locale loc = currentLocale());

/**
 * @brief Returns localized boolean label ("YES"/"NO" or "SIM"/"NAO").
 */
std::string yesNoLabel(bool value, Locale loc = currentLocale());

/**
 * @brief Returns localized solver status display label.
 */
std::string solverStatusLabel(const std::string& status, Locale loc = currentLocale());

} // namespace scheduler::i18n
