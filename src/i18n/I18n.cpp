/**
 * @file I18n.cpp
 * @brief Implementation of core C++20 i18n catalogs and domain display helpers.
 */

#include "i18n/I18n.h"
#include "CoreTranslations.h"

#include <algorithm>
#include <atomic>
#include <cctype>
#include <cstdlib>
#include <nlohmann/json.hpp>
#include <unordered_map>

namespace scheduler::i18n {

namespace {

std::atomic<Locale> g_current_locale{Locale::En};

std::string toLowerAscii(std::string s) {
    for (char& ch : s) {
        ch = static_cast<char>(std::tolower(static_cast<unsigned char>(ch)));
    }
    return s;
}

using Catalog = std::unordered_map<std::string, std::string>;

Catalog loadCatalogFromJson(const char* raw_json) {
    Catalog out;
    try {
        const auto parsed = nlohmann::json::parse(raw_json);
        if (parsed.is_object()) {
            for (auto it = parsed.begin(); it != parsed.end(); ++it) {
                if (it.value().is_string()) {
                    out.emplace(it.key(), it.value().get<std::string>());
                }
            }
        }
    } catch (...) {
        // Fallback to empty catalog if embedded JSON fails to parse
    }
    return out;
}

const Catalog& englishCatalog() {
    static const Catalog kEn = loadCatalogFromJson(detail::kCoreEnJson);
    return kEn;
}

const Catalog& ptBrCatalog() {
    static const Catalog kPtBr = loadCatalogFromJson(detail::kCorePtBrJson);
    return kPtBr;
}

std::string formatPlaceholders(std::string text, const std::vector<std::string>& args) {
    for (size_t i = 0; i < args.size(); ++i) {
        const std::string placeholder = "{" + std::to_string(i) + "}";
        size_t pos = 0;
        while ((pos = text.find(placeholder, pos)) != std::string::npos) {
            text.replace(pos, placeholder.size(), args[i]);
            pos += args[i].size();
        }
    }
    return text;
}

} // namespace

Locale parseLocale(const std::string& raw) {
    const std::string norm = toLowerAscii(raw);
    if (norm.rfind("pt", 0) == 0) {
        return Locale::PtBr;
    }
    return Locale::En;
}

std::string localeCode(Locale loc) {
    return loc == Locale::PtBr ? "pt-BR" : "en";
}

Locale detectSystemLocale() {
    const char* env_vars[] = {"SCHEDULER_LANG", "LC_ALL", "LC_MESSAGES", "LANG"};
    for (const char* name : env_vars) {
        if (const char* val = std::getenv(name)) {
            if (*val != '\0' && std::string(val) != "C" && std::string(val) != "POSIX") {
                return parseLocale(val);
            }
        }
    }
    return Locale::En;
}

void setLocale(Locale loc) {
    g_current_locale.store(loc, std::memory_order_relaxed);
}

Locale currentLocale() {
    return g_current_locale.load(std::memory_order_relaxed);
}

std::string tr(const std::string& key) {
    return tr(key, currentLocale());
}

std::string tr(const std::string& key, Locale loc) {
    if (loc == Locale::PtBr) {
        const auto& pt = ptBrCatalog();
        if (auto it = pt.find(key); it != pt.end()) {
            return it->second;
        }
    }
    const auto& en = englishCatalog();
    if (auto it = en.find(key); it != en.end()) {
        return it->second;
    }
    return key;
}

std::string trFmt(const std::string& key, const std::vector<std::string>& args) {
    return trFmt(key, args, currentLocale());
}

std::string trFmt(const std::string& key, const std::vector<std::string>& args, Locale loc) {
    return formatPlaceholders(tr(key, loc), args);
}

std::string dayShortLabel(model::DayOfWeek day, Locale loc) {
    if (loc == Locale::PtBr) {
        switch (day) {
            case model::DayOfWeek::SEG: return "Seg";
            case model::DayOfWeek::TER: return "Ter";
            case model::DayOfWeek::QUA: return "Qua";
            case model::DayOfWeek::QUI: return "Qui";
            case model::DayOfWeek::SEX: return "Sex";
        }
        return "Seg";
    }
    switch (day) {
        case model::DayOfWeek::SEG: return "Mon";
        case model::DayOfWeek::TER: return "Tue";
        case model::DayOfWeek::QUA: return "Wed";
        case model::DayOfWeek::QUI: return "Thu";
        case model::DayOfWeek::SEX: return "Fri";
    }
    return "Mon";
}

std::string dayLongLabel(model::DayOfWeek day, Locale loc) {
    if (loc == Locale::PtBr) {
        switch (day) {
            case model::DayOfWeek::SEG: return "Segunda-feira";
            case model::DayOfWeek::TER: return "Terça-feira";
            case model::DayOfWeek::QUA: return "Quarta-feira";
            case model::DayOfWeek::QUI: return "Quinta-feira";
            case model::DayOfWeek::SEX: return "Sexta-feira";
        }
        return "Segunda-feira";
    }
    switch (day) {
        case model::DayOfWeek::SEG: return "Monday";
        case model::DayOfWeek::TER: return "Tuesday";
        case model::DayOfWeek::QUA: return "Wednesday";
        case model::DayOfWeek::QUI: return "Thursday";
        case model::DayOfWeek::SEX: return "Friday";
    }
    return "Monday";
}

std::string shiftLabel(model::ShiftType shift, Locale loc) {
    if (loc == Locale::PtBr) {
        switch (shift) {
            case model::ShiftType::MANHA: return "Manhã";
            case model::ShiftType::TARDE: return "Tarde";
            case model::ShiftType::NOITE: return "Noite";
            case model::ShiftType::INTEGRAL: return "Integral";
        }
        return "Manhã";
    }
    switch (shift) {
        case model::ShiftType::MANHA: return "Morning";
        case model::ShiftType::TARDE: return "Afternoon";
        case model::ShiftType::NOITE: return "Evening";
        case model::ShiftType::INTEGRAL: return "Full-time";
    }
    return "Morning";
}

std::string roomTypeLabel(const std::string& tipo, Locale loc) {
    if (tipo == "LABORATORIO") {
        return loc == Locale::PtBr ? "Laboratório" : "Laboratory";
    }
    if (tipo == "ESPECIAL") {
        return loc == Locale::PtBr ? "Especial" : "Special";
    }
    if (tipo == "TEORICA") {
        return loc == Locale::PtBr ? "Teórica" : "Theoretical";
    }
    return tipo;
}

std::string regimeSemesterLabel(model::RegimeDisciplina regime,
                                model::SemestreLetivo sem,
                                int semestre_alocado,
                                Locale loc) {
    if (regime == model::RegimeDisciplina::ANUAL) {
        return loc == Locale::PtBr ? "Anual" : "Annual";
    }
    if (sem == model::SemestreLetivo::SEMESTRE_1 || semestre_alocado == 1) {
        return loc == Locale::PtBr ? "Semestral (1º Sem)" : "Semester (1st Sem)";
    }
    if (sem == model::SemestreLetivo::SEMESTRE_2 || semestre_alocado == 2) {
        return loc == Locale::PtBr ? "Semestral (2º Sem)" : "Semester (2nd Sem)";
    }
    return loc == Locale::PtBr ? "Semestral" : "Semester";
}

std::string semesterAllocatedLabel(int semestre_alocado, Locale loc) {
    if (semestre_alocado == 3) {
        return loc == Locale::PtBr ? "Ano Todo" : "Full Year";
    }
    if (semestre_alocado == 2) {
        return loc == Locale::PtBr ? "2º Sem" : "2nd Sem";
    }
    return loc == Locale::PtBr ? "1º Sem" : "1st Sem";
}

std::string yesNoLabel(bool value, Locale loc) {
    if (loc == Locale::PtBr) {
        return value ? "SIM" : "NAO";
    }
    return value ? "YES" : "NO";
}

std::string solverStatusLabel(const std::string& status, Locale loc) {
    if (status == "NAO_EXECUTADO") {
        return loc == Locale::PtBr ? "NÃO EXECUTADO" : "NOT RUN";
    }
    if (status == "DADOS_INVALIDOS") {
        return loc == Locale::PtBr ? "DADOS INVÁLIDOS" : "INVALID DATA";
    }
    if (status == "OPTIMAL") {
        return loc == Locale::PtBr ? "ÓTIMO" : "OPTIMAL";
    }
    if (status == "FEASIBLE") {
        return loc == Locale::PtBr ? "VIÁVEL" : "FEASIBLE";
    }
    if (status == "INFEASIBLE") {
        return loc == Locale::PtBr ? "INVIÁVEL" : "INFEASIBLE";
    }
    return status;
}

} // namespace scheduler::i18n
