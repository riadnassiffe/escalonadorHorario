#pragma once

/**
 * @file TranslationManager.h
 * @brief Qt 6 JSON-backed QTranslator and runtime language switching manager.
 */

#include "i18n/I18n.h"
#include <QApplication>
#include <QHash>
#include <QString>
#include <QTranslator>
#include <memory>

namespace scheduler::ui {

/**
 * @class JsonTranslator
 * @brief Lightweight QTranslator loading translations from an embedded JSON catalog.
 *
 * Avoids requiring Qt6::LinguistTools (lupdate/lrelease) at build time while supporting
 * Qt's standard QObject::tr() and dynamic QEvent::LanguageChange switching.
 */
class JsonTranslator : public QTranslator {
public:
    explicit JsonTranslator(QObject* parent = nullptr);

    bool loadFromResource(const QString& resourcePath);
    bool isEmpty() const override;
    QString translate(const char* context,
                      const char* sourceText,
                      const char* disambiguation = nullptr,
                      int n = -1) const override;

private:
    QHash<QString, QHash<QString, QString>> contexts_;
    QHash<QString, QString> global_;
};

/**
 * @class TranslationManager
 * @brief Singleton managing active desktop language, QSettings persistence, and core locale sync.
 */
class TranslationManager {
public:
    static TranslationManager& instance();

    /**
     * @brief Initializes desktop and core locale from CLI override, QSettings, or system locale.
     */
    void initialize(QApplication& app, const QString& cliLangOverride = QString());

    /**
     * @brief Switches active language at runtime, updates QTranslator and scheduler::i18n.
     */
    bool setLanguage(QApplication& app, i18n::Locale locale, bool persist = true);

    /**
     * @brief Returns the currently active locale.
     */
    i18n::Locale currentLocale() const;

private:
    TranslationManager() = default;

    std::unique_ptr<JsonTranslator> app_translator_;
    std::unique_ptr<QTranslator> qt_translator_;
    i18n::Locale current_locale_{i18n::Locale::En};
};

} // namespace scheduler::ui
