#!/usr/bin/env bash
# 在 CI 中从上游锁定提交重编 16KB 对齐的 arm64 libquickjs.so，放入 app jniLibs。
# 上游：cashapp/quickjs-java 0.9.2（commit a738129cc），仅作引擎源码来源；
# 编译旗标与两处兼容补丁由本仓库 tools/qjs-native 提供。
set -euo pipefail

UPSTREAM_COMMIT="a738129cc"   # quickjs-android 0.9.2 release 提交
UPSTREAM_TARBALL="https://codeload.github.com/cashapp/quickjs-java/tar.gz/${UPSTREAM_COMMIT}"

WORKSPACE="${GITHUB_WORKSPACE:-$(pwd)}"
WORK="/tmp/qjs-native-build"
DEST_DIR="${WORKSPACE}/app/src/main/jniLibs/arm64-v8a"
PATCH_DIR="${WORKSPACE}/tools/qjs-native/patches"
CMAKE_SRC="${WORKSPACE}/tools/qjs-native/CMakeLists.txt"

NDK="${ANDROID_NDK_HOME:-${ANDROID_NDK_ROOT:-${ANDROID_HOME:-/usr/local/lib/android/sdk}/ndk/27.0.12077973}}"
TOOLCHAIN="${NDK}/build/cmake/android.toolchain.cmake"

echo "==> NDK: ${NDK}"
rm -rf "${WORK}"
mkdir -p "${WORK}" "${DEST_DIR}"

# 1. 下载上游锁定提交源码包（按 SHA 归档，避免浅克隆取不到历史提交）
echo "==> 下载上游 ${UPSTREAM_COMMIT}"
curl -fsSL "${UPSTREAM_TARBALL}" -o "${WORK}/src.tar.gz"
tar -xzf "${WORK}/src.tar.gz" -C "${WORK}"
NATIVE="$(ls -d "${WORK}"/*/quickjs/common/native)"
echo "==> 源码树: ${NATIVE}"

# 2. 套用两处兼容补丁（新 NDK 编译器所需头文件；版本串字面化）
echo "==> 应用补丁"
patch -p1 -d "${NATIVE}" < "${PATCH_DIR}/A-context-includes.patch"
patch -p1 -d "${NATIVE}" < "${PATCH_DIR}/B-version.patch"

# 3. 置入本仓库的 CMake 配置（含 16KB 对齐链接旗标）
cp "${CMAKE_SRC}" "${NATIVE}/CMakeLists.txt"

# 4. NDK 重编 arm64-v8a
BUILD="${WORK}/build"
echo "==> cmake 配置 / 编译"
cmake -S "${NATIVE}" -B "${BUILD}" \
  -DCMAKE_TOOLCHAIN_FILE="${TOOLCHAIN}" \
  -DANDROID_ABI=arm64-v8a \
  -DANDROID_PLATFORM=android-24 \
  -DANDROID_STL=c++_static \
  -DCMAKE_MAKE_PROGRAM=ninja \
  -G Ninja
cmake --build "${BUILD}" -j4

# 5. 裁剪符号并放入 jniLibs
STRIP="${NDK}/toolchains/llvm/prebuilt/linux-x86_64/bin/llvm-strip"
"${STRIP}" --strip-unneeded "${BUILD}/libquickjs.so"
cp "${BUILD}/libquickjs.so" "${DEST_DIR}/libquickjs.so"

# 6. 校验：LOAD 段 Align 必须为 0x4000（16KB）
echo "==> 校验 16KB 对齐"
readelf -l "${DEST_DIR}/libquickjs.so" | grep LOAD
readelf -l "${DEST_DIR}/libquickjs.so" | grep -q "0x4000" || {
  echo "!! 对齐校验失败：未发现 0x4000 段对齐"; exit 1; }

echo "==> 完成: ${DEST_DIR}/libquickjs.so ($(wc -c < "${DEST_DIR}/libquickjs.so") bytes)"
