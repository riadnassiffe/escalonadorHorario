import os
from conan.tools.files import replace_in_file


def pre_build(conanfile):
    if conanfile.name == "or-tools":
        fp_utils = os.path.join(conanfile.source_folder, "ortools", "util", "fp_utils.h")
        if os.path.exists(fp_utils):
            replace_in_file(
                conanfile,
                fp_utils,
                "!defined(__ANDROID__)",
                "!defined(__ANDROID__) && !defined(__MINGW32__)",
                strict=False,
            )
