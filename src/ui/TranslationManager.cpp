/**
 * @file TranslationManager.cpp
 * @brief Implementation of JsonTranslator and TranslationManager for Qt 6 runtime i18n.
 */

#include "ui/TranslationManager.h"

#include <QEvent>
#include <QFile>
#include <QJsonDocument>
#include <QJsonObject>
#include <QLibraryInfo>
#include <QLocale>
#include <QSettings>
#include <QWidget>

namespace scheduler::ui {

JsonTranslator::JsonTranslator(QObject* parent)
    : QTranslator(parent) {}

bool JsonTranslator::loadFromResource(const QString& resourcePath) {
    contexts_.clear();
    global_.clear();

    QFile file(resourcePath);
    if (!file.open(QIODevice::ReadOnly)) {
        return false;
    }

    const QJsonDocument doc = QJsonDocument::fromJson(file.readAll());
    if (!doc.isObject()) {
        return false;
    }

    const QJsonObject root = doc.object();
    for (auto it = root.constBegin(); it != root.constEnd(); ++it) {
        if (!it.value().isObject()) {
            continue;
        }
        const QJsonObject entries = it.value().toObject();
        QHash<QString, QString> table;
        for (auto eit = entries.constBegin(); eit != entries.constEnd(); ++eit) {
            if (eit.value().isString()) {
                table.insert(eit.key(), eit.value().toString());
            }
        }
        if (it.key() == "_global") {
            global_ = std::move(table);
        } else {
            contexts_.insert(it.key(), std::move(table));
        }
    }
    return !isEmpty();
}

bool JsonTranslator::isEmpty() const {
    return contexts_.isEmpty() && global_.isEmpty();
}

QString JsonTranslator::translate(const char* context,
                                  const char* sourceText,
                                  const char* /*disambiguation*/,
                                  int /*n*/) const {
    if (!sourceText) {
        return {};
    }
    const QString src = QString::fromUtf8(sourceText);

    if (context && *context != '\0') {
        const QString ctx = QString::fromUtf8(context);
        if (auto it = contexts_.constFind(ctx); it != contexts_.constEnd()) {
            if (auto sit = it->constFind(src); sit != it->constEnd()) {
                return sit.value();
            }
        }
        // Fallback for stripped namespace (e.g., "MainWindow" when context is "scheduler::ui::MainWindow")
        const int sep = ctx.lastIndexOf("::");
        if (sep >= 0) {
            const QString shortCtx = ctx.mid(sep + 2);
            if (auto it = contexts_.constFind(shortCtx); it != contexts_.constEnd()) {
                if (auto sit = it->constFind(src); sit != it->constEnd()) {
                    return sit.value();
                }
            }
        }
    }

    if (auto git = global_.constFind(src); git != global_.constEnd()) {
        return git.value();
    }
    return {};
}

TranslationManager& TranslationManager::instance() {
    static TranslationManager mgr;
    return mgr;
}

void TranslationManager::initialize(QApplication& app, const QString& cliLangOverride) {
    i18n::Locale resolved = i18n::Locale::En;
    if (!cliLangOverride.trimmed().isEmpty()) {
        resolved = i18n::parseLocale(cliLangOverride.toStdString());
    } else {
        QSettings settings;
        const QString saved = settings.value("ui/language", "auto").toString();
        if (saved != "auto" && !saved.trimmed().isEmpty()) {
            resolved = i18n::parseLocale(saved.toStdString());
        } else {
            resolved = i18n::parseLocale(QLocale::system().name().toStdString());
        }
    }
    setLanguage(app, resolved, false);
}

bool TranslationManager::setLanguage(QApplication& app, i18n::Locale locale, bool persist) {
    if (app_translator_) {
        app.removeTranslator(app_translator_.get());
        app_translator_.reset();
    }
    if (qt_translator_) {
        app.removeTranslator(qt_translator_.get());
        qt_translator_.reset();
    }

    current_locale_ = locale;
    i18n::setLocale(locale);

    bool ok = true;
    if (locale == i18n::Locale::PtBr) {
        auto qt_tr = std::make_unique<QTranslator>();
        const QString qt_trans_dir = QLibraryInfo::path(QLibraryInfo::TranslationsPath);
        if (qt_tr->load(QLocale("pt_BR"), "qtbase", "_", qt_trans_dir)) {
            app.installTranslator(qt_tr.get());
            qt_translator_ = std::move(qt_tr);
        }

        auto app_tr = std::make_unique<JsonTranslator>();
        if (app_tr->loadFromResource(":/translations/desktop_pt_BR.json")) {
            app.installTranslator(app_tr.get());
            app_translator_ = std::move(app_tr);
        } else {
            ok = false;
        }
    }

    if (persist) {
        QSettings settings;
        settings.setValue("ui/language", QString::fromStdString(i18n::localeCode(locale)));
    }

    // Ensure all top-level widgets receive LanguageChange even when switching back to English (no translators installed)
    for (QWidget* w : QApplication::topLevelWidgets()) {
        QEvent ev(QEvent::LanguageChange);
        QApplication::sendEvent(w, &ev);
    }

    return ok;
}

i18n::Locale TranslationManager::currentLocale() const {
    return current_locale_;
}

} // namespace scheduler::ui
