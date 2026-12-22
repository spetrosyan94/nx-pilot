#!/bin/bash
set -euo pipefail
mkdir -p build/NX.AppDir
cp -a dist/nx-pilot/. build/NX.AppDir/
cd build/NX.AppDir
ln -sf nx-pilot AppRun
cat >nx-pilot.desktop <<'ENTRY'
[Desktop Entry]
Type=Application
Name=NX Pilot
Exec=nx-pilot
Icon=nx-pilot
Categories=Development;
ENTRY
cat >nx-pilot.svg <<'ICON'
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128">
<rect width="128" height="128" rx="28" fill="#102031"/>
<path d="M28 96V32L92 96V32" stroke="#69e2c7" stroke-width="16" fill="none"/>
</svg>
ICON
cd ..
curl --fail -LsS https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage -o appimagetool
echo 'e8c1169c4af66c3184d7ee110713d4be04befe671fa358e2c1591ee840553b03  appimagetool' | sha256sum -c -
chmod +x appimagetool
ARCH=x86_64 ./appimagetool --appimage-extract-and-run NX.AppDir ../dist/NX-Pilot.AppImage
../dist/NX-Pilot.AppImage --appimage-extract-and-run --self-test
