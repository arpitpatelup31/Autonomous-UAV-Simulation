#!/bin/bash
set -eo pipefail
cd "$(dirname "$0")"
source /opt/ros/jazzy/setup.bash
export GZ_VERSION=harmonic
if ! pkg-config --exists gstreamer-app-1.0; then
  mkdir -p deps
  (cd deps
   if ! test -f usr/include/elfutils/libdw.h; then
     apt download libgstreamer1.0-dev libgstreamer-plugins-base1.0-dev libdw-dev libelf-dev libunwind-dev
     for f in lib*.deb; do dpkg-deb -x "$f" .; done
   fi
   lib=usr/lib/x86_64-linux-gnu
   sed -i "s|^prefix=.*|prefix=$PWD/usr|" "$lib"/pkgconfig/gstreamer*.pc
   for f in "$lib"/libgst*.so; do
     runtime=/usr/lib/x86_64-linux-gnu/$(basename "$f").0
     if test -f "$runtime"; then ln -sfn "$runtime" "$f"; fi
   done)
  export PKG_CONFIG_PATH="$PWD/deps/usr/lib/x86_64-linux-gnu/pkgconfig:$PKG_CONFIG_PATH"
fi
cmake -S ardupilot_gazebo -B plugin-build -DCMAKE_BUILD_TYPE=Release
cmake --build plugin-build -j2
