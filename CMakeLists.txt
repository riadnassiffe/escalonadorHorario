cmake_minimum_required(VERSION 3.20)
set(APP_VERSION "1.0.0" CACHE STRING "Application and package version (e.g. 0.9 or 1.0.0)")
string(REGEX MATCH "^[0-9]+(\\.[0-9]+)*" _PROJECT_NUMERIC_VERSION "${APP_VERSION}")
if(NOT _PROJECT_NUMERIC_VERSION)
    message(FATAL_ERROR "APP_VERSION ('${APP_VERSION}') must start with a numeric version (e.g. 0.9 or 1.0.0)")
endif()
project(escalonadorHorarios VERSION ${_PROJECT_NUMERIC_VERSION} LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

option(BUILD_DESKTOP_GUI "Build Qt6 Desktop GUI" ON)

if(MSVC)
    add_compile_options(/utf-8)
    add_compile_definitions(NOMINMAX WIN32_LEAN_AND_MEAN)
endif()

if(MINGW)
    # Objetos grandes (OR-Tools/protobuf) excedem o limite padrão de seções do formato PE/COFF
    add_compile_options(-Wa,-mbig-obj)
    add_compile_definitions(NOMINMAX)
    # Runtime GCC estático: evita depender de libgcc/libstdc++/winpthread DLLs externas
    add_link_options(-static-libgcc -static-libstdc++)
endif()

find_package(ortools REQUIRED)
find_package(highs QUIET)
find_package(scip QUIET)
find_package(nlohmann_json REQUIRED)

# Remove Boost test_exec_monitor that defines main/test_main
if(TARGET boost::boost)
    get_target_property(_boost_libs boost::boost INTERFACE_LINK_LIBRARIES)
    if(_boost_libs)
        list(FILTER _boost_libs EXCLUDE REGEX ".*(exec_monitor|unit_test_framework).*")
        set_target_properties(boost::boost PROPERTIES INTERFACE_LINK_LIBRARIES "${_boost_libs}")
    endif()
endif()

include_directories(include)

set(CORE_SOURCES
    src/model/TimeSlot.cpp
    src/model/Professor.cpp
    src/model/Room.cpp
    src/model/Turma.cpp
    src/model/Lesson.cpp
    src/model/Timetable.cpp
    src/model/InstitutionData.cpp
    src/solver/Preprocessor.cpp
    src/solver/ScheduleSolver.cpp
    src/solver/CpSatSolver.cpp
    src/solver/GreedyHeuristicSolver.cpp
    src/solver/MilpSolver.cpp
    src/solver/ScipSolver.cpp
    src/solver/HighsSolver.cpp
    src/solver/CuOptSolver.cpp
    src/serialization/JsonSerialization.cpp
    src/i18n/I18n.cpp
)

set(CORE_HEADERS
    include/model/TimeSlot.h
    include/model/Professor.h
    include/model/Room.h
    include/model/Turma.h
    include/model/Lesson.h
    include/model/OptimizationConfig.h
    include/model/Timetable.h
    include/model/InstitutionData.h
    include/solver/CandidateAllocation.h
    include/solver/Preprocessor.h
    include/solver/ScheduleSolver.h
    include/solver/SolverCommon.h
    include/solver/MilpModel.h
    include/serialization/JsonSerialization.h
    include/i18n/I18n.h
)

set(CORE_TRANSLATIONS_HEADER "${CMAKE_CURRENT_BINARY_DIR}/generated/CoreTranslations.h")
add_custom_command(
    OUTPUT "${CORE_TRANSLATIONS_HEADER}"
    COMMAND "${CMAKE_COMMAND}"
        "-DIN_EN=${CMAKE_CURRENT_SOURCE_DIR}/translations/core_en.json"
        "-DIN_PT_BR=${CMAKE_CURRENT_SOURCE_DIR}/translations/core_pt_BR.json"
        "-DOUT_HEADER=${CORE_TRANSLATIONS_HEADER}"
        -P "${CMAKE_CURRENT_SOURCE_DIR}/cmake/embed_core_translations.cmake"
    DEPENDS
        "${CMAKE_CURRENT_SOURCE_DIR}/translations/core_en.json"
        "${CMAKE_CURRENT_SOURCE_DIR}/translations/core_pt_BR.json"
        "${CMAKE_CURRENT_SOURCE_DIR}/cmake/embed_core_translations.cmake"
    COMMENT "Embedding Core JSON translation catalogs into CoreTranslations.h"
)

add_library(scheduler_core STATIC ${CORE_SOURCES} ${CORE_HEADERS} "${CORE_TRANSLATIONS_HEADER}")

target_include_directories(scheduler_core PUBLIC include)
target_include_directories(scheduler_core PRIVATE "${CMAKE_CURRENT_BINARY_DIR}/generated")

if(DEFINED highs_PACKAGE_FOLDER)
    target_include_directories(scheduler_core PUBLIC
        "${highs_PACKAGE_FOLDER}/include"
        "${highs_PACKAGE_FOLDER}/include/highs"
    )
elseif(DEFINED highs_PACKAGE_FOLDER_RELEASE)
    target_include_directories(scheduler_core PUBLIC
        "${highs_PACKAGE_FOLDER_RELEASE}/include"
        "${highs_PACKAGE_FOLDER_RELEASE}/include/highs"
    )
endif()

if(DEFINED scip_PACKAGE_FOLDER)
    target_include_directories(scheduler_core PUBLIC
        "${scip_PACKAGE_FOLDER}/include"
    )
elseif(DEFINED scip_PACKAGE_FOLDER_RELEASE)
    target_include_directories(scheduler_core PUBLIC
        "${scip_PACKAGE_FOLDER_RELEASE}/include"
    )
endif()

target_link_libraries(scheduler_core PUBLIC
    or-tools::or-tools
    highs::highs
    scip::scip
    nlohmann_json::nlohmann_json
    ${CMAKE_DL_LIBS}
)

add_executable(escalonador_solver_cli src/cli_main.cpp)
target_link_libraries(escalonador_solver_cli PRIVATE scheduler_core)

if(BUILD_DESKTOP_GUI)
    set(CMAKE_AUTOMOC ON)
    set(CMAKE_AUTORCC ON)
    set(CMAKE_AUTOUIC ON)

    find_package(Qt6 REQUIRED COMPONENTS Core Gui Widgets)

    set(UI_SOURCES
        src/main.cpp
        src/ui/ModernTheme.cpp
        src/ui/TimetableGridWidget.cpp
        src/ui/TimetableView.cpp
        src/ui/MoveLessonDialog.cpp
        src/ui/SwapLessonDialog.cpp
        src/ui/ChangeRoomDialog.cpp
        src/ui/AddLessonToScheduleDialog.cpp
        src/ui/ProfessorEditorDialog.cpp
        src/ui/TurmaEditorDialog.cpp
        src/ui/RoomEditorDialog.cpp
        src/ui/LessonEditorDialog.cpp
        src/ui/ConfigWidget.cpp
        src/ui/ScheduleReportExporter.cpp
        src/ui/TableSearchSortBar.cpp
        src/ui/OptimizeDialog.cpp
        src/ui/ResponsiveUi.cpp
        src/ui/TranslationManager.cpp
        src/ui/MainWindow.cpp
    )

    set(UI_HEADERS
        include/ui/ModernTheme.h
        include/ui/ResponsiveUi.h
        include/ui/TranslationManager.h
        include/ui/SmartTableWidgetItem.h
        include/ui/TableSearchSortBar.h
        include/ui/TimetableGridWidget.h
        include/ui/TimetableView.h
        include/ui/MoveLessonDialog.h
        include/ui/SwapLessonDialog.h
        include/ui/ChangeRoomDialog.h
        include/ui/AddLessonToScheduleDialog.h
        include/ui/ProfessorEditorDialog.h
        include/ui/TurmaEditorDialog.h
        include/ui/RoomEditorDialog.h
        include/ui/LessonEditorDialog.h
        include/ui/OptimizeDialog.h
        include/ui/ConfigWidget.h
        include/ui/ScheduleReportExporter.h
        include/ui/MainWindow.h
    )

    add_executable(escalonadorHorarios ${UI_SOURCES} ${UI_HEADERS} translations/translations.qrc)
    if(WIN32)
        target_sources(escalonadorHorarios PRIVATE src/win_console.cpp)
        set_target_properties(escalonadorHorarios PROPERTIES WIN32_EXECUTABLE ON)
    endif()
    target_link_libraries(escalonadorHorarios PRIVATE
        scheduler_core
        Qt6::Core
        Qt6::Gui
        Qt6::Widgets
    )
    target_compile_definitions(escalonadorHorarios PRIVATE
        APP_VERSION="${APP_VERSION}"
    )
endif()

include(GNUInstallDirs)

install(TARGETS escalonador_solver_cli
    RUNTIME DESTINATION "${CMAKE_INSTALL_BINDIR}"
)

if(BUILD_DESKTOP_GUI)
    install(TARGETS escalonadorHorarios
        RUNTIME DESTINATION "${CMAKE_INSTALL_BINDIR}"
    )

    file(GLOB APP_SVG_ICONS "${CMAKE_CURRENT_SOURCE_DIR}/img/*.svg")
    install(FILES ${APP_SVG_ICONS}
        DESTINATION "${CMAKE_INSTALL_DATADIR}/escalonadorHorarios/img"
    )

    file(GLOB APP_EXAMPLES "${CMAKE_CURRENT_SOURCE_DIR}/examples/*.json")
    install(FILES ${APP_EXAMPLES}
        DESTINATION "${CMAKE_INSTALL_DATADIR}/escalonadorHorarios/examples"
    )

    if(UNIX AND NOT APPLE)
        install(FILES "${CMAKE_CURRENT_SOURCE_DIR}/packaging/linux/escalonadorHorarios.desktop"
            DESTINATION "${CMAKE_INSTALL_DATADIR}/applications"
        )
        install(FILES "${CMAKE_CURRENT_SOURCE_DIR}/img/app_icon.svg"
            DESTINATION "${CMAKE_INSTALL_DATADIR}/icons/hicolor/scalable/apps"
            RENAME "escalonadorHorarios.svg"
        )
    endif()
endif()

set(CPACK_PACKAGE_NAME "escalonador-horarios")
set(CPACK_PACKAGE_VENDOR "Ríad M. Nassiffe")
set(CPACK_PACKAGE_VERSION "${APP_VERSION}")
set(CPACK_PACKAGE_DESCRIPTION_SUMMARY "Gerador e otimizador de grades horárias escolares e universitárias")
set(CPACK_PACKAGE_DESCRIPTION "Sistema completo de geração, edição e otimização de grades horárias escolares e universitárias com núcleo C++20 (OR-Tools CP-SAT, HiGHS, SCIP e heurística gulosa) e interface Qt 6.")
set(CPACK_STRIP_FILES ON)

if(UNIX AND NOT APPLE)
    set(CPACK_PACKAGING_INSTALL_PREFIX "/usr")
    set(CPACK_GENERATOR "DEB;TGZ")
    set(CPACK_DEBIAN_PACKAGE_MAINTAINER "Ríad M. Nassiffe <riad.nassiffe@gmail.com>")
    set(CPACK_DEBIAN_PACKAGE_SECTION "education")
    set(CPACK_DEBIAN_PACKAGE_PRIORITY "optional")
    set(CPACK_DEBIAN_FILE_NAME DEB-DEFAULT)
    # Evita travar nos nomes t64 do Ubuntu 24.04 (libqt6widgets6t64 / libqt6gui6t64),
    # incompatíveis com Ubuntu 26.04+ onde os pacotes voltaram a se chamar libqt6widgets6 / libqt6gui6.
    set(CPACK_DEBIAN_PACKAGE_SHLIBDEPS OFF)
    if(BUILD_DESKTOP_GUI)
        set(CPACK_DEBIAN_PACKAGE_DEPENDS
            "libc6 (>= 2.38), libgcc-s1 (>= 7), libstdc++6 (>= 13.1), libqt6core6t64 (>= 6.4.0) | libqt6core6 (>= 6.4.0), libqt6gui6 (>= 6.4.0) | libqt6gui6t64 (>= 6.4.0), libqt6widgets6 (>= 6.3.0) | libqt6widgets6t64 (>= 6.3.0), libqt6svg6 | qt6-svg-plugins"
        )
        set(CPACK_DEBIAN_PACKAGE_RECOMMENDS "qt6-wayland")
    else()
        set(CPACK_DEBIAN_PACKAGE_DEPENDS "libc6 (>= 2.38), libgcc-s1 (>= 7), libstdc++6 (>= 13.1)")
    endif()
endif()

include(CPack)
