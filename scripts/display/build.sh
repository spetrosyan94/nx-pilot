#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
mkdir -p build/display
cd build/display
checkout() {
    if [[ ! -d "$1/.git" ]]; then
        git clone --no-checkout "https://github.com/WerWolv/$2.git" "$1"
        git -C "$1" checkout --detach "$3"
    fi
    test "$(git -C "$1" rev-parse HEAD)" = "$3"
}
checkout template Tesla-Template 241558db2dc009a213d784d291b2547f1f148ef2
checkout libtesla libtesla f766e9b607a05e9756843cbd62b3bfb98be1646c
mkdir -p nx-pilot/{source,include}
cp ../../scripts/display/main.cpp nx-pilot/source/
cp -R libtesla/include/. nx-pilot/include/
version=$(cat ../../VERSION)
sed "s/Tesla Overlay Template/NX Pilot/;s/1[.]0[.]0/$version/" template/Makefile >nx-pilot/Makefile
docker run --rm -v "$PWD/nx-pilot:/nx-pilot" -w /nx-pilot devkitpro/devkita64@sha256:1fc388c3a0d34bd2045a6dadcb1020e069d5f876a187fd705de14b4440c00282 bash -ec 'make -B'
