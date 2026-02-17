#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
BUILD_DIR="$ROOT_DIR/build"

PYTHON_BIN="${PYTHON_BIN:-python3}"

mkdir -p "$BUILD_DIR"

PYBIND11_CMAKE_DIR="$($PYTHON_BIN -m pybind11 --cmakedir)"

cmake -S "$ROOT_DIR/cpp" -B "$BUILD_DIR" -Dpybind11_DIR="$PYBIND11_CMAKE_DIR" -DCMAKE_BUILD_TYPE=Release
cmake --build "$BUILD_DIR" --config Release -j

echo "Built quant_pricers into $ROOT_DIR/python"
