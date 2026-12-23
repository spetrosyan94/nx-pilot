#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build/desktop
# Never reuse the user's build directory or copy a personalized executable.
work=$(mktemp -d "$PWD/build/desktop.XXXXXX")
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/scripts/autotest" "$work/build/autotest"
cp VERSION "$work/"
cp scripts/autotest/{bridge.c,idle.h,capture.h,build.sh} "$work/scripts/autotest/"
if [[ -d build/autotest/upstream/.git ]]; then
    ln -s "$PWD/build/autotest/upstream" "$work/build/autotest/upstream"
fi
python3 -c 'import sys;sys.stdout.buffer.write(bytes(range(64)))' > "$work/build/autotest/pair.bin"
bash "$work/scripts/autotest/build.sh"
python3 desktop/template.py "$work/build/autotest/bridge/nx-pilot.nsp"
