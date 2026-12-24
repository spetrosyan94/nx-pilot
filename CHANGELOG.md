# Changelog

## 0.9.5

- If ovlSysmodules is missing, Desktop now asks before downloading [WerWolv’s v1.3.1 release](https://github.com/WerWolv/ovl-sysmodules/releases/tag/v1.3.1). It checks the file size and SHA-256, installs the overlay and continues NX Pilot setup.
- This works over USB with DBI and directly on a microSD card. Desktop keeps existing copies of ovlSysmodules, even when you remove NX Pilot. If the download fails, follow the [manual steps](docs/install.md).

**Update Desktop only.** Keep your Switch module, NX Pilot overlay and pairing.

## 0.9.4

- If ovlSysmodules is missing, Desktop links to [WerWolv’s releases](https://github.com/WerWolv/ovl-sysmodules/releases/latest). Copy `ovlSysmodules.ovl` to `sd:/switch/.overlays/ovlSysmodules.ovl` and retry installation.
- The [English and Russian instructions](docs/install.md) cover both USB through DBI and direct microSD installation. Desktop reports an invalid NX Pilot package or an incorrect microSD root separately.

**Update Desktop only.** Keep your Switch module, NX Pilot overlay and pairing.

## 0.9.3

The README now links to the [NX Pilot thread on GBAtemp](https://gbatemp.net/threads/nx-pilot-automate-tests-on-a-real-switch-from-macos-windows-or-linux.687913/) for release notes, setup questions and bug reports.

**No update needed.** You can keep your current Desktop, Switch module, overlay and pairing.

## 0.9.2

- You can leave NX Pilot running during a [USB update](docs/install.md#english). Close the overlay and start DBI’s MTP responder.
- After verification, Desktop tells you to enable the module for a first install or restart it to load an update. The English and Russian prompts follow what the installer found on the card.
- The [diagnostics plan](docs/diagnostics.md) now includes the first console results for memory and core 3 sampling.

**Update Desktop only** for these instructions. Keep your Switch module, overlay and pairing. The [sleep issue](https://github.com/spetrosyan94/nx-pilot/issues/1) remains open.

## 0.9.1

- The [first install](docs/install.md#english) now starts with USB and DBI in both English and Russian. Desktop shows when to enable NX Pilot after it verifies the installation.
- With a saved key, Desktop explains both USB installation and Wi-Fi connection. The dialog reminds you to stop NX Pilot if it’s running.
- The [diagnostics plan](docs/diagnostics.md) separates available commands from measurements that still need a console test.

**Update Desktop only.** Keep your existing Switch module, overlay and pairing. The [sleep issue](https://github.com/spetrosyan94/nx-pilot/issues/1) remains open.

## 0.9.0

- Collect [system reports](docs/diagnostics.md#system-reports) with `pull --system-only`, even without Ounce2NX. Use `diagnostics AFTER --baseline BEFORE` to skip files already in an earlier archive. Add `--run FILE` to check report times and title IDs.
- Run [offline benchmarks](docs/diagnostics.md#offline-benchmarks) on macOS, Windows or Linux with a sys-clk export or your own frame timestamps.
- Try [live sampling](docs/diagnostics.md#live-samples) with `metrics`, `monitor` and `benchmark`. Desktop calculates free memory by pool and CPU load on core 3. These commands do not capture game FPS or GPU load.

**Upgrade** — Update Desktop for offline analysis and system report collection. Only live sampling requires module 0.9.0. Desktop calculations passed host tests. Live sampling still needs a console test. The [sleep issue](https://github.com/spetrosyan94/nx-pilot/issues/1) remains open.

## 0.8.8

- Use [five agent skills and short prompts](docs/prompts.md) to check pairing, run a calibrated test, inspect logs, compare runs and return control to the player.
- Open the repository in your agent to use the skills. You can keep your 0.8.7 Switch module and overlay. The [sleep issue](https://github.com/spetrosyan94/nx-pilot/issues/1) remains open.

## 0.8.7

- A separate timer disconnects the virtual controller 5 seconds after the last virtual input if no app was running or the app matched the bundled DBI profile’s title ID. Other apps keep the 60-second timeout.
- If a button stays down a second past its requested duration, the timer sends neutral input and disconnects the controller. This also works while the main loop waits for a network or display request, provided the controller service responds.
- Update the module over USB to get this change. The [sleep crash](https://github.com/spetrosyan94/nx-pilot/issues/1) remains open.

## 0.8.6

- [Known issue](https://github.com/spetrosyan94/nx-pilot/issues/1) — On firmware 23.6.0, pressing Power with NX Pilot active can crash the system. On affected consoles, stop NX Pilot in Sysmodules → Dynamic before sleep.
- This release documents the issue. It does not fix sleep or require a console update.

## 0.8.5

- Click the Russian or US flag next to the version number to switch between Russian and English on macOS, Windows and Linux. Desktop remembers your choice.
- [Update Desktop](docs/desktop.md) to use the language switch. You can keep your current Switch module and overlay.

## 0.8.4

- NX Pilot now reserves about 1.7 MiB less memory on the Switch. It uses smaller TCP buffers and captures screenshots directly into the reply buffer. The JPEG limit stays at 512 KiB.
- One Switch on firmware 23.6.0 crashed twice after the Power button was pressed with NX Pilot 0.8.3 active. Sleep worked with the module stopped. The cause is still under investigation. Stop NX Pilot before sleep on affected systems.
- [Update the module over USB](docs/install.md#english) and restart it to use the smaller buffers. Your pairing and screen timer stay the same.

## 0.8.3

- **Auto screen off** now waits 20 seconds. The 15-second pause for remote input after you take control stays the same.
- When the timer has turned the screen off, NX Pilot checks for a flash in DBI during virtual input and for one second afterward. It turns the screen back off if needed. You may still see a brief flash.
- [Update Desktop, the module and the overlay](docs/install.md#english), then restart the module. Run `display` to check the [timer](docs/desktop.md#screen-off-session).

## 0.8.2

- The Switch overlay now shows how to turn the screen back on just above **Auto screen off (15s)**. Press **− and + together** while the Switch is awake.
- [Update the overlay and module over USB](docs/install.md#english), then restart the module. The shortcut requires module 0.8.1 or later. Your settings stay the same.

## 0.8.1

- If NX Pilot turned off the screen, press **− on the left Joy-Con and + on the right Joy-Con together** to turn it back on and release the virtual controller. The [virtual shortcut](docs/desktop.md#local-control) also returns control without sending the buttons to the game.
- When the system turns the screen back on after automatic blanking, NX Pilot starts a fresh 15-second timer.
- The module retries failed socket setup and reopens its listeners after a network polling error. This does not wake a sleeping Switch.
- [Update over USB](docs/install.md#english) and restart the module. Keep your pairing. See the [test notes](docs/device.md) for hardware coverage.

## 0.8.0

- If NX Pilot turned off the screen, press a Joy-Con button to wake it. The module releases the virtual controller and pauses remote input for 15 seconds. Each detected Joy-Con press during the pause resets the timer. You can also choose **Return to Joy-Con** in Desktop.
- **Restart Switch** asks for confirmation and requires all applications to be closed. Use `reboot --confirm --resume` to wait for the module to reconnect and save a screenshot.
- The optional [unlock command](docs/desktop.md#local-control) compares the live screen with your own screenshots before each button press on the standard lock screen. It cannot wake a sleeping console or enter a PIN.
- [Update the module and overlay over USB](docs/install.md#english) and restart the module. Keep your pairing. See the [test notes](docs/device.md) for hardware coverage.

## 0.7.3

- Run `info` to check which NX Pilot module is running on the Switch. The new `module_version` field is `null` if an older module omits its version. Use `--version` for the desktop client.
- [Update over USB](docs/install.md#english) and restart the module to see its version. This release includes the JPEG retries from 0.7.2.
- Corrected the [capture test notes](docs/device.md). The test used Desktop 0.7.1. The SD card contained module 0.6.6.

## 0.7.2

- On a slow frame, NX Pilot can now retry a screenshot without repeating controller input. If JPEG capture returns `0xdcce`, the Switch module raises the timeout from 200 ms to 500 ms, then to 1 second.
- If capture still fails, the [client](docs/desktop.md) reports the stage, attempt count and last timeout. If the capture service fails to start, NX Pilot skips retries.
- [Update the module and overlay over USB](docs/install.md#english) and restart the module. Keep your existing pairing. The longer timeouts can delay the next command. Their effect on capture reliability still needs a console test.

## 0.7.1

- **Auto screen off (15s)** runs on Switch across games, HOME and DBI, even without a computer. Controller buttons wake the screen. The saved preference now applies outside test sessions.
- Update the module and overlay over USB and restart the module. The [local timer](docs/desktop.md#screen-off-session) uses HID and SD access to read the screen preference. Desktop remains compatible with 0.7.0 sessions.
- Host tests cover timing and injected input. Physical button wake and idle behavior still need hardware verification.

## 0.7.0

- Keep the handheld screen off across HOME, DBI, file transfers, gameplay and pauses with a [bounded session](docs/desktop.md#screen-off-session). JPEG capture still works on the computer.
- Read **Screen off in tests** via DBI USB or FTP with `status` or `session`. The Orbitals runner checks it before the baseline transfer.
- Renew the display lease independently of input and file reads. Stop early with `display --set on`. The module retains its 20-second disconnect safeguard.
- Update Desktop only if the installed module already supports display control. No new pairing, SD permissions or overlay settings required.

## 0.6.10

- Added README links to the demo, GBAtemp discussion and Boosty.
- Documentation only. No update or re-pairing needed.

## 0.6.9

- The [agent guide](docs/agents.md) now covers closing and restarting the game under test without a second approval, including recovery from a persistent black screen.
- Verify the game on HOME, check the close dialog and record agent-initiated exits separately from crashes. [Orbitals](docs/orbitals.md) hands control back to the agent on timeout.
- Documentation update. Desktop, module and overlay share version 0.6.9. Existing installations need no console update or new pairing.

## 0.6.8

- [Audio analysis](docs/audio.md) now separates weak PCM from stronger signals and reports suspected gaps independently. Speaker output remains unverified.
- The shared Ounce2NX meter removes per-channel DC offset from each submitted buffer. Only counters are transmitted.
- Update Desktop first. Existing games and recordings remain readable as legacy data. Rebuild compatible ports with both new headers for corrected levels. No module or overlay update is required.

## 0.6.7

- Updated the [installation guide](docs/install.md), [native port test procedure](docs/agents.md) and [hardware results](docs/device.md).
- Documented pairing locations, DBI navigation, log comparison and release checks for agents. No console update required for users of 0.6.6.

## 0.6.6

- Fixed the duplicate version in Sysmodules. The module name is **NX Pilot** and the version appears separately. Use **Install / Update NX Pilot** via DBI to refresh the existing entry without removing settings or pairing.

## 0.6.5

- Use **Show Switch screen** to start a preview that refreshes every two seconds. **Hide Switch screen** stops requests and restores the cover. Preview is off at launch and stores no screenshots.
- No Switch update is necessary for preview on a compatible paired module. All new installs bundle version 0.6.5.

## 0.6.4

- Fixed Windows console output during USB maintenance checks. This includes the 0.6.3 changes, which failed Windows CI before publication.
- Desktop, module and overlay share the same version. Use **Install / Update NX Pilot** via DBI to preserve pairing and settings. **Advanced settings → Remove NX Pilot from Switch** removes the module, overlay, Auto Start and known preferences after a private backup. See [instructions](docs/install.md).

## 0.6.3

- Desktop, the Switch module and the overlay share one version. Use **Install / Update NX Pilot** with DBI to update a paired Desktop installation while retaining settings and Auto Start.
- Added **Remove NX Pilot from Switch** under Advanced settings. It removes the paired module, overlay and known settings after confirmation and backup. The computer keeps its key.
- See [USB instructions](docs/install.md) and [rollback](docs/desktop.md). Removal was tested on hardware and updates against a backup with simulated DBI.

## 0.6.2

- Version tags now publish the matching changelog and tested macOS, Windows and Linux packages together with SHA256SUMS.
- Added smoke tests after extracting both ZIPs. See [installation instructions](docs/install.md).
- No console update required. Keep module 0.3, overlay 0.5.1 and your existing pairing.

## 0.6.1

- Simplified Desktop setup. USB and microSD install the module and overlay together. Paired clients try to capture the Switch screen at startup.
- Existing module 0.3 and overlay 0.5.1 remain compatible. No console update required. See [migration and rollback](docs/desktop.md).

## 0.6.0

- Added a desktop preview with local pairing, USB and microSD installation, discovery, device information and screenshots.
- Added platform builds and packaged CLI checks. Existing module 0.3 and overlay 0.5.1 remain compatible. No console update required. See [migration and rollback](docs/desktop.md).

## 0.5.1

- Reduced the overlay to three rows. **Screen off in tests**, **Transfer** and **Audio analysis** keep the existing SD preferences. Write failures appear on the affected row.
- Added `--ftp-port PORT` to `install-display` and `audio-setup`. After pairing, these operations can use DBI FTP over a trusted LAN.
- Added optional `install-display --replace` with a verified local backup and readback. FTP checks the staged file before renaming it.
- Documented both transports for logs and existing frame dumps. Controller input, screenshots and live audio metrics still use Wi-Fi.

**Upgrade** — Use client and overlay 0.5.1. Keep module 0.3 and your pairing. The [upgrade guide](docs/setup.md#проверка-и-обновление) includes rollback instructions.

## 0.5

- Added an opt-in **Audio analysis** overlay switch for compatible Ounce2NX builds. The setting applies at game launch.
- Added live signal levels, estimated buffer delays, frame rate, process memory and measurement costs. The console sends aggregate counters over the trusted LAN. No PCM is sent.
- Added `audio-setup`, `audio` and `audio-report`. The Orbitals runner records telemetry automatically when enabled. Reports separate input silence, stalled writes and missing data.
- Recognize an additional fourth-core scheduling message in runtime logs.

**Upgrade** — Keep the paired 0.3 module. Install the Mac client 0.5 and optional overlay 0.5.0. Use a [compatible runtime](integrations/o2nx/README.md), [register the Mac](docs/audio.md) over DBI MTP and enable analysis. Turn it off before the next launch to stop transmission. Earlier games and clients remain usable without telemetry.

## 0.4.2

- Measure consecutive black frames separately from unchanged images. Set the observation window with `--watch-seconds` (default 900, maximum 3600).
- Summarize audio queue gaps and source PCM variation from existing P5/P6 logs on the Mac. This does not capture or stream audio.
- Added runtime evidence for fourth-core scheduling and GPU L2 settings to log summaries and run comparisons.
- Pair CPU reserve decisions with the following mapping result only when request sizes agree. Missing diagnostics stay unknown.
- Updated the [Orbitals guide](docs/orbitals.md) with interpretation and examples.

**Mac client only.** No new reference images or console updates are required when upgrading from 0.4.1. From 0.4, follow the calibration steps below.

## 0.4.1

- Corrected the DBI 921 FTP and HTTP menu order. The FTP route checks both installation entries and selects **Browse SD** only after matching its frame.
- On first use, `ftp-open` stops at the submenu if any submenu reference is missing. The automated cycle requires the complete set.
- Improved Orbitals menu recognition by comparing the label in a smaller region over the animated background.

**Mac client only.** Keep the 0.4 overlay, paired 0.3 module and local keys. For both USB and FTP capture fresh `dbi-ftp-selected.jpg` and `dbi-http-selected.jpg`. Older labels may be reversed. For FTP also verify `ftp-install-sd.jpg`, `ftp-install-nand.jpg`, `ftp-browse.jpg` and `ftp-active.jpg`. Follow the [calibration guide](docs/testing.md#ftp). Keep screenshots private.

## 0.4

- Added **File transfer** to the English overlay. USB is the default. FTP is opt-in and requires the Mac client to request it explicitly.
- Added agent-assisted first use with `ftp-open` and `ftp-close`, optional DBI FTP log collection and a calibrated FTP route for Orbitals. The runner checks the application and matched frames before input. See [first use and recovery](docs/testing.md#ftp).
- Improved recognition of animated menus. Extended observation to 900 seconds and recorded identical-frame intervals and changed system reports separately.
- Added comparisons for GPU and CPU mapping failures, memory reuse, scene and output dimensions, sleep state and sampler filters when the runtime reports them.

**Upgrade** — Keep the paired 0.3 module, keys and references. Update the client and rebuild the optional overlay. USB works without the overlay. The module needs no additional SD access.

**Validation** — Host tests and overlay build passed. The FTP transport and its first-run route still need a complete console test. DBI may expose SD contents without authentication. Use a trusted network and verify shutdown.

## 0.3

- Added authenticated UDP discovery on port 6215 for paired consoles. The client verifies replies over TCP and retains the saved address and ARP fallback for 0.2 modules.
- Switched the console overlay to English. The test runner can blank the panel again after HOME wakes it while the lease is active. A manual release ends that behavior.
- Added graphics pool restore timing, admission and failure counters, SD read waits, slot adjacency and cooldown statistics to Orbitals comparisons. Missing measurements remain unavailable.
- Added regression tests for discovery replies, display wake handling and mixed successful and failed restores.

**Upgrade** — Keep your existing pairing data and local references. Rebuild both sides and restart the module for discovery. Updating the overlay is optional. See [setup](docs/setup.md#проверка-и-обновление).

**Validation** — The module built and its transfer was verified through DBI. Discovery on physical hardware remains unconfirmed. USB access alone does not establish LAN reachability.

## 0.2

- Added **Screen off during tests**, an optional on-console toggle in the NX Pilot Tesla overlay. Changing the setting leaves the screen on. The Orbitals runner reads the preference through DBI and requests screen-off at test start.
- Added panel status, automatic restoration on test exit and a 20-second renewable timeout on the console for lost connections. The module must remain running.
- Added a capture check before input, plus an explicit `--screen-off` option for standalone `watch` and `run` sessions.
- Added graphics-pool failure details and SD queue metrics to comparison reports. Updated Orbitals reference regions for animated backgrounds. Recalibrate local JPEGs when upgrading.

**Upgrade** — Rebuild and restart the 0.2 module with your existing pairing data. Install the optional overlay with `./nx-pilot install-display`. Physical panel behavior remains experimental. See [setup](docs/setup.md) and [testing](docs/testing.md).

## 0.1

Initial paired controller, screenshot capture, calibrated test plans and DBI log collection.
