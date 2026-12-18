cmake_minimum_required(VERSION 3.21)
project(SlintThHello LANGUAGES CXX)
find_package(Slint 1.18.1 EXACT REQUIRED)
find_program(CARGO cargo REQUIRED)
get_filename_component(ROOT "${CMAKE_CURRENT_SOURCE_DIR}/../.." ABSOLUTE)
set(CARGO_OUT "${CMAKE_CURRENT_BINARY_DIR}/cargo")
set(RUNTIME "${CARGO_OUT}/release/libslintth_runtime.so")
set(HEADER "${CMAKE_CURRENT_BINARY_DIR}/hello.h")

add_custom_command(OUTPUT "${HEADER}"
    COMMAND "${CARGO}" run --locked --manifest-path "${ROOT}/tools/cpp/Cargo.toml"
        --target-dir "${CARGO_OUT}" -- "${ROOT}/examples/hello.slint" "${HEADER}"
    DEPENDS "${ROOT}/examples/hello.slint" "${ROOT}/tools/cpp/src/main.rs"
            "${ROOT}/tools/sdk_edits.py" "${ROOT}/tools/widgets.py"
    VERBATIM)
add_custom_command(OUTPUT "${RUNTIME}"
    COMMAND "${CARGO}" build --release --locked --manifest-path "${ROOT}/runtime/Cargo.toml"
        --target-dir "${CARGO_OUT}"
    DEPENDS "${ROOT}/runtime/src/lib.rs" "${ROOT}/runtime/Cargo.toml"
    VERBATIM)
add_custom_target(theme_runtime DEPENDS "${RUNTIME}")
add_executable(hello main.cpp "${HEADER}")
add_dependencies(hello theme_runtime)
target_include_directories(hello PRIVATE "${CMAKE_CURRENT_BINARY_DIR}")
target_link_libraries(hello PRIVATE Slint::Slint "${RUNTIME}")
