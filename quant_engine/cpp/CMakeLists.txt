cmake_minimum_required(VERSION 3.18)
project(quant_pricers LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)
set(CMAKE_LIBRARY_OUTPUT_DIRECTORY "${CMAKE_SOURCE_DIR}/../python")
set(CMAKE_LIBRARY_OUTPUT_DIRECTORY_RELEASE "${CMAKE_SOURCE_DIR}/../python")
set(CMAKE_LIBRARY_OUTPUT_DIRECTORY_DEBUG "${CMAKE_SOURCE_DIR}/../python")
set(PYBIND11_FINDPYTHON ON)

find_package(pybind11 CONFIG REQUIRED)

pybind11_add_module(
    quant_pricers
    bindings.cpp
    bs.cpp
    merton.cpp
    dupire.cpp
    calibration.cpp
)

if(MSVC)
    target_compile_options(quant_pricers PRIVATE /O2 /W4)
else()
    target_compile_options(quant_pricers PRIVATE -O3 -Wall -Wextra -Wpedantic)
endif()
