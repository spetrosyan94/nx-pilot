# NX Pilot Desktop 0.7.3

Run `info` to check the running module after a USB update. A 0.7.3 module reports `module_version` to the new client. An older module may return no version, shown as `null`. Use `--version` to check Desktop separately.

[Install in 3 steps](install.md#english) · [Установка в 3 шага](install.md#русский)

The packaged client includes Python, Qt, the USB libraries, an unpaired module template and overlay. All components use VERSION. No Docker or Python setup is required for end users. The [device report](device.md) covers removal, USB updates and preview on Switch hardware.

## Screenshot retries

Since 0.7.2 the Switch module retries only JPEG reads that return `0xdcce`. The three timeouts add up to 1.7 seconds. A successful JPEG (including a black frame) ends the request. No button is repeated. The next command may wait while the module captures a frame. The CLI reports the failed stage, number of JPEG attempts and final timeout with module 0.7.2 or later. A 0.7.1 module still returns the original error without details.

[Update over USB](install.md#english), restart the module and keep the same pairing. To revert, restore the previous module and overlay from the matching private backup as described below.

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

Push a version tag such as `0.7.3` or `v0.7.3` matching the Desktop version and a single `## 0.7.3` heading in CHANGELOG.md. Desktop packages publishes a GitHub Release after all three platforms pass. Branch builds and manual runs only produce Actions artifacts.

## Screen off session

**0.7.1 requires a module and overlay update via DBI USB**, followed by a module restart. The existing setting carries over and now applies outside tests. To avoid automatic blanking after an upgrade, turn it off first. With **Auto screen off (15s)** enabled, the module reads the local preference every two seconds. The timer starts when it detects the setting. The built-in panel wakes for controller buttons. These presses also reach the active software. Commands from Pilot are filtered by button mask during injection and briefly after release. An identical physical press at that instant can be missed. A long network operation may delay button handling. System transitions may briefly light the panel. The setting does not change sleep, brightness or TV output.

Use `display` to check for `auto_off_seconds: 15` once after updating. No Mac session is needed. Use `display --set on` for a temporary wake or disable the toggle for normal display behavior. If necessary stop the module and remove only the screen flag while it is stopped. For rollback restore the previous module and overlay together.

The module requests HID and the [SD permission](https://github.com/Atmosphere-NX/Atmosphere/blob/master/libraries/libstratosphere/include/stratosphere/fssrv/impl/fssrv_access_control_bits.hpp). This permission covers reads and writes. The code opens only `/config/nx-pilot-screen-off.flag` for reading. No file command is exposed over the network.

### Legacy 0.7.0

Enable **Screen off in tests** on the Switch. With DBI MTP active, start `nx-pilot session --seconds 1800`. For an already open DBI FTP server on a trusted LAN, add `--ftp-port PORT`. A disabled preference leaves the panel unchanged. The setting is sampled once. Use the same paired client for every command.

To cover navigation **before** DBI opens, first confirm the current setting in the overlay or via DBI. Only if enabled, run `nx-pilot session --screen-off --seconds 1800` from a recognizable, lit screen. This explicit mode skips the SD read. Wait for `Screen off session active` and confirm `display` reports an off, leased panel. The helper sends no controller input. Keep it running in one terminal while a single controller uses another. Run ordinary commands without a second screen flag. The automated Orbitals runner manages its own lease, so use it separately.

Stop with Ctrl+C or `nx-pilot display --set on`. The session expires after 300 seconds by default, at most 3600. On a network failure the running module restores the panel roughly 20 seconds after the last renewal. HOME may briefly wake the panel before the next renewal. This affects the built-in display only. Sleep settings and external displays are unchanged. To roll back, end the session and reopen the previous Desktop version with the same pairing.
