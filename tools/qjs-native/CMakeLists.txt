cmake_minimum_required(VERSION 3.18)
set(CMAKE_C_STANDARD 99)
set(CMAKE_CXX_STANDARD 11)

# 与上游 cashapp/quickjs-java 0.9.2 (commit a738129cc) 的原生树一致：
# 递归收集根目录与 quickjs/ 子目录下的 C/C++ 源文件。
file(GLOB_RECURSE sources
    "${CMAKE_CURRENT_SOURCE_DIR}/*.c"
    "${CMAKE_CURRENT_SOURCE_DIR}/*.cpp")

add_library(quickjs SHARED ${sources})
target_include_directories(quickjs PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}")

target_compile_definitions(quickjs PRIVATE NDEBUG)

target_compile_options(quickjs PRIVATE
    -Os -fomit-frame-pointer -fvisibility=hidden -fstrict-aliasing)

# 16 KB ELF 页对齐：所有 LOAD 段按 0x4000 对齐，满足 Android 16KB 设备要求，
# 消除系统「Android 应用兼容性」警告中 libquickjs.so 区段未对齐的提示。
target_link_options(quickjs PRIVATE
    "-Wl,-z,max-page-size=16384"
    "-Wl,-z,common-page-size=16384")
