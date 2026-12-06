#!/bin/bash
# ==============================================================================
# MyCAD High-Performance Native C++ Engine - Linux Build Script
# Compiles:
#   1. libcad_core.so        (C++ High-Speed Math, Spatial & Memory Engine)
#   2. cad_entities_cpp.so   (pybind11 AutoCAD Entity System bindings)
# ==============================================================================

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

mkdir -p bin

echo "=========================================================="
echo ">> [1/2] Compiling Native C++ Core Engine (libcad_core.so)..."
echo "=========================================================="

g++ -O3 -shared -fPIC -std=c++17 -Wall -Wextra \
    -Iinclude \
    src/geometry_core.cpp \
    src/spatial_core.cpp \
    src/selection_core.cpp \
    src/lod_core.cpp \
    src/command_core.cpp \
    src/cad_math_core.cpp \
    src/cad_snap_core.cpp \
    src/cad_core_c_api.cpp \
    -o bin/libcad_core.so

echo ">> libcad_core.so compiled successfully!"

echo "=========================================================="
echo ">> [2/2] Compiling Entity Extension with pybind11..."
echo "=========================================================="

# Detect active python binary
if command -v python &> /dev/null; then
    PY_BIN="python"
else
    PY_BIN="python3"
fi

PYBIND_INCLUDES=$($PY_BIN -m pybind11 --includes 2>/dev/null || $PY_BIN -c "import pybind11; print('-I' + pybind11.get_include())" 2>/dev/null || true)
PYTHON_INCLUDES=$($PY_BIN -c "import sysconfig; print('-I' + sysconfig.get_path('include'))" 2>/dev/null || python3-config --includes 2>/dev/null || true)
EXT_SUFFIX=$($PY_BIN -c "import sysconfig; print(sysconfig.get_config_var('EXT_SUFFIX') or '.so')" 2>/dev/null || python3-config --extension-suffix 2>/dev/null || echo ".so")

echo "Using Python: $(which $PY_BIN)"
echo "Python Includes: $PYTHON_INCLUDES"
echo "Pybind11 Includes: $PYBIND_INCLUDES"
echo "Extension Suffix: $EXT_SUFFIX"

if [ -z "$PYBIND_INCLUDES" ]; then
    echo ">> [Warning] pybind11 not found yet. Please run: pip install pybind11"
    exit 1
fi

g++ -O3 -shared -fPIC -std=c++17 \
    $PYTHON_INCLUDES \
    $PYBIND_INCLUDES \
    -Iinclude \
    src/geometry_core.cpp \
    src/entities/*.cpp \
    src/entity_python_bind.cpp \
    -o "bin/cad_entities_cpp${EXT_SUFFIX}"

# Also create standard symlink / copy for easy import
cp "bin/cad_entities_cpp${EXT_SUFFIX}" bin/cad_entities_cpp.so 2>/dev/null || true

echo "=========================================================="
echo ">> Deploying compiled binaries to MyCAD/core..."
echo "=========================================================="

cp -v bin/libcad_core.so ../core/
cp -v bin/libcad_core.so ../core/bin/ 2>/dev/null || true
cp -v "bin/cad_entities_cpp"* ../core/
cp -v "bin/cad_entities_cpp"* ../core/domain/
cp -v "bin/cad_entities_cpp"* ../

echo "=========================================================="
echo ">> BUILD SUCCESSFUL! All Linux C++ binaries generated."
echo "=========================================================="
