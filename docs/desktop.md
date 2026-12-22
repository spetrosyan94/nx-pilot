# NX Pilot Desktop 0.6.10

[Install in 3 steps](install.md#english) · [Установка в 3 шага](install.md#русский)

The packaged client includes Python, Qt, the USB libraries, an unpaired module template and overlay. All components use VERSION. No Docker or Python setup is required for end users. The [device report](device.md) covers removal, USB updates and preview on Switch hardware.

## First connection

1. Extract the **entire** Windows ZIP and launch nx-pilot.exe, open NX Pilot.app on macOS, or mark NX-Pilot.AppImage executable on Linux. These are development builds without publisher signing or notarization. Linux needs a graphical session and the system libraries for Qt and AppImage.
2. **Already paired?** Choose **Advanced settings → Import pair.bin** and select the original build/autotest/pair.bin. Skip installation. If Desktop already has a key, skip import. Keep your old project and backups.
3. **New Switch setup** requires Atmosphère and ovlSysmodules in Tesla or Ultrahand. Close competing MTP tools, connect a single Switch, start DBI → Run MTP responder and choose **Install / Update NX Pilot**. Exit DBI after verification. If the OS owns the MTP interface or USB access is denied, use the card option below.
4. Alternatively, power down the Switch, mount the microSD on the computer and choose **Advanced settings → Install on microSD**. Select the card root. Wait for verification, safely eject, reinsert and start Atmosphère. The card installer is for fresh installations only. Use DBI for updates.
5. Enable NX Pilot under **Sysmodules → Dynamic**. Connect both devices to the same trusted LAN. Click **Show Switch screen**. Preview starts off. It refreshes every two seconds without saving frames. Hide Switch screen stops requests. Discovery uses UDP 6215 and control uses TCP 6215. Check the console screen before sending inputs.

The installer generates a local pair, personalizes an unpaired module in memory and verifies the files after writing. Never share the installed exefs.nsp or ~/.nx-pilot. Keep ~/.nx-pilot/build/autotest/pair.bin backed up privately. A template alone cannot accept commands. No module installation over FTP.

## USB maintenance

Use [the USB instructions](install.md#english). The installer checks the pairing key before replacing an existing Desktop module. An older compressed CLI module may fail this check. Stop and keep the original card and key if it does. The installer verifies a private backup under ~/.nx-pilot/backups before modifying existing files. Never share this folder. If USB is interrupted, power down and restore the matching backup paths on the card before restarting. Keep the matching computer key.

## CLI and rollback

Run the packaged executable with --help. On macOS use the executable inside Contents/MacOS/NX Pilot. The original shell launcher keeps using the checkout's build directory. The desktop client's captures and logs live under ~/.nx-pilot/build. Copy your calibrated refs into its autotest/refs folder for Orbitals. For audio setup see [setup](setup.md). The app does not install games.

For rollback stop the module and disable Auto Start. With the console powered off, move only the new atmosphere/contents/4300000053544553 folder off the card and restore your previous backup with its matching key. Keep the old client until you verify the replacement.

## Building

Use Python 3.13 in a virtual environment. Run pip install -r desktop/requirements.txt. On Linux or macOS with Docker, run bash desktop/template.sh and bash scripts/display/build.sh. Only transfer build/desktop/module.template and build/display/nx-pilot/nx-pilot.ovl to the packaging host. Never transfer a private build directory.
Run python desktop/package.py on each target OS and python desktop/smoke.py with the resulting executable path. On Linux x86_64 run bash desktop/linux.sh for AppImage. See the [workflow](../.github/workflows/desktop.yml) for exact steps.

## Package checks

Run `python desktop/check_preview.py` with the desktop dependencies installed. It uses generated frames and checks the timer, stopping and connection failure. The packaged smoke test uses an isolated home and a simulated card. A passing smoke test does not verify USB drivers or hardware pairing. On a real console, compare the installed files after reconnecting to DBI and check preview after restarting the module.

## Publishing

Push a version tag such as `0.6.10` or `v0.6.10` matching the Desktop version and a single `## 0.6.10` heading in CHANGELOG.md. Desktop packages publishes a GitHub Release after all three platforms pass. Branch builds and manual runs only produce Actions artifacts.
