import os
from conan.tools.files import replace_in_file


def pre_build(conanfile):
    if conanfile.name == "or-tools":
        header = os.path.join(
            conanfile.source_folder,
            "ortools",
            "constraint_solver",
            "routing_filter_committables.h",
        )
        if os.path.exists(header):
            replace_in_file(
                conanfile,
                header,
                "CommittableArray<T>(size_t num_elements, const T& value)",
                "CommittableArray(size_t num_elements, const T& value)",
                strict=False,
            )
