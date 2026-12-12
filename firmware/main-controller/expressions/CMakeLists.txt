cmake_minimum_required(VERSION 3.17)
project(expr_preview LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

# ---------------------------------------------------------------------------
# Host-side preview binary (no Arduino / ESP-IDF / hardware dependencies)
# ---------------------------------------------------------------------------
add_executable(expr_preview
    preview_main.cpp
    # canvas.hpp, expressions.hpp, gesture.hpp are header-only
)

target_include_directories(expr_preview PRIVATE ${CMAKE_CURRENT_SOURCE_DIR})

# Portable warning flags
if(MSVC)
    target_compile_options(expr_preview PRIVATE /W4 /WX /utf-8)
else()
    target_compile_options(expr_preview PRIVATE -Wall -Wextra -Wpedantic)
endif()

# Modern standard libraries include filesystem. libc++ has no stdc++fs.
if(CMAKE_CXX_COMPILER_ID STREQUAL "GNU" AND CMAKE_CXX_COMPILER_VERSION VERSION_LESS 9)
    target_link_libraries(expr_preview PRIVATE stdc++fs)
endif()

# ---------------------------------------------------------------------------
# The preview validates the contact sheet and fails on incomplete exports.
# ---------------------------------------------------------------------------
enable_testing()

add_test(NAME preview_runs
    COMMAND expr_preview --out "${CMAKE_BINARY_DIR}/test_out"
    WORKING_DIRECTORY "${CMAKE_BINARY_DIR}")

set_tests_properties(preview_runs PROPERTIES TIMEOUT 30)
