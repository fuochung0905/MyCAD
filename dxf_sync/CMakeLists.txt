cmake_minimum_required(VERSION 3.16)
project(MyCAD_DXF_Sync VERSION 1.0.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# Include directories
include_directories(
    ${CMAKE_CURRENT_SOURCE_DIR}
    ${CMAKE_CURRENT_SOURCE_DIR}/Core
    ${CMAKE_CURRENT_SOURCE_DIR}/Exchange/DXF
    ${CMAKE_CURRENT_SOURCE_DIR}/Synchronization
    ${CMAKE_CURRENT_SOURCE_DIR}/Application
)

# Core DXF Sync Library
add_library(dxf_sync_core STATIC
    Exchange/DXF/DXFReader.cpp
    Exchange/DXF/DXFWriter.cpp
    Exchange/DXF/EntityMapper.cpp
)

# Test Executable
add_executable(test_dxf_sync
    tests/test_dxf_sync.cpp
)

target_link_libraries(test_dxf_sync PRIVATE dxf_sync_core)
