# Generates CoreTranslations.h by embedding translations/core_*.json as C++ raw string literals.
if(NOT DEFINED IN_EN OR NOT DEFINED IN_PT_BR OR NOT DEFINED OUT_HEADER)
    message(FATAL_ERROR "IN_EN, IN_PT_BR, and OUT_HEADER must be defined")
endif()

file(READ "${IN_EN}" _EN_CONTENT)
file(READ "${IN_PT_BR}" _PT_BR_CONTENT)

get_filename_component(_OUT_DIR "${OUT_HEADER}" DIRECTORY)
file(MAKE_DIRECTORY "${_OUT_DIR}")

file(WRITE "${OUT_HEADER}" "#pragma once

namespace scheduler::i18n::detail {

inline constexpr const char* kCoreEnJson = R\"I18N_JSON(
${_EN_CONTENT}
)I18N_JSON\";

inline constexpr const char* kCorePtBrJson = R\"I18N_JSON(
${_PT_BR_CONTENT}
)I18N_JSON\";

} // namespace scheduler::i18n::detail
")
