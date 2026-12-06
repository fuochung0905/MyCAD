cmake_minimum_required(VERSION 3.16)
project(MyCAD_Native_Core LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)

# Optimization flags
if(MSVC)
    add_compile_options(/O2 /W3 /EHsc /bigobj)
else()
    add_compile_options(-O3 -Wall -Wextra)
endif()

# Directories
include_directories(${CMAKE_CURRENT_SOURCE_DIR}/include)

# -------------------------------------------------------------------
# Target 1: cad_core (Shared Library for Math, Spatial & Memory)
# -------------------------------------------------------------------
set(CAD_CORE_SOURCES
    src/geometry_core.cpp
    src/spatial_core.cpp
    src/selection_core.cpp
    src/lod_core.cpp
    src/command_core.cpp
    src/cad_math_core.cpp
    src/cad_snap_core.cpp
    src/cad_core_c_api.cpp
)

add_library(cad_core SHARED ${CAD_CORE_SOURCES})
set_target_properties(cad_core PROPERTIES
    OUTPUT_NAME "cad_core"
    LIBRARY_OUTPUT_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}/bin"
    RUNTIME_OUTPUT_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}/bin"
)

# -------------------------------------------------------------------
# Target 2: cad_entities_cpp (pybind11 Python Extension Module)
# -------------------------------------------------------------------
find_package(Python3 COMPONENTS Interpreter Development REQUIRED)
find_package(pybind11 CONFIG QUIET)

if(NOT pybind11_FOUND)
    execute_process(
        COMMAND "${Python3_EXECUTABLE}" -m pybind11 --cmakedir
        OUTPUT_VARIABLE pybind11_DIR
        OUTPUT_STRIP_TRAILING_WHITESPACE
        ERROR_QUIET
    )
    if(pybind11_DIR)
        find_package(pybind11 CONFIG REQUIRED PATHS "${pybind11_DIR}")
    endif()
endif()

file(GLOB ENTITY_SOURCES "src/entities/*.cpp")

if(pybind11_FOUND)
    pybind11_add_module(cad_entities_cpp
        src/geometry_core.cpp
        ${ENTITY_SOURCES}
        src/entity_python_bind.cpp
    )

    set_target_properties(cad_entities_cpp PROPERTIES
        LIBRARY_OUTPUT_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}/bin"
    )

    # Post-build copy to MyCAD/core
    add_custom_command(TARGET cad_entities_cpp POST_BUILD
        COMMAND ${CMAKE_COMMAND} -E copy $<TARGET_FILE:cad_entities_cpp> "${CMAKE_CURRENT_SOURCE_DIR}/../core/"
        COMMAND ${CMAKE_COMMAND} -E copy $<TARGET_FILE:cad_entities_cpp> "${CMAKE_CURRENT_SOURCE_DIR}/../core/domain/"
        COMMENT "Copying cad_entities_cpp to MyCAD/core"
    )
endif()
