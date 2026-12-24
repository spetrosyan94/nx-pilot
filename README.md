# NX Pilot 0.9.3

**Pair your Switch once. Run a calibrated test with one prompt.**

[Download for macOS, Windows or Linux](https://github.com/spetrosyan94/nx-pilot/releases/latest) · [Install](docs/install.md#english) · [Установка](docs/install.md#русский) · [Agent instructions](AGENTS.md) · [Проверка порта](docs/agents.md) · [Changelog](CHANGELOG.md)

> **[Open sleep bug](https://github.com/spetrosyan94/nx-pilot/issues/1)** — On firmware 23.6.0, pressing Power with NX Pilot active can crash the system. On affected consoles, stop NX Pilot in Sysmodules → Dynamic before sleep.

![NX Pilot • On-device testing](docs/cover.png)

NX Pilot lets you control a Nintendo Switch running Atmosphère, capture frames and collect logs from your computer.

## AI agent quick start

Open this repository in Codex, Claude Code or another terminal agent. After [setup](docs/install.md#english), try this first.

> Check my NX Pilot connection and show the current screen without pressing anything.

With a calibrated plan, replace the path below with yours.

> Run my-plan.json once and show the last confirmed screen.

[Five skills and copyable prompts](docs/prompts.md) cover setup, testing, diagnostics, benchmarking and recovery. You can keep your existing pairing.

## Diagnostics without Ounce2NX

[Record a run or analyze local files](docs/diagnostics.md#commands-in-090) from the command line. On macOS, Windows and Linux, Desktop can summarize sys-clk exports and frame timestamps or check which system reports match a run.

Experimental live sampling requires module 0.9.0 or later. It reports physical memory pools and core 3 activity. See the [plan for live game FPS and GPU monitoring](docs/diagnostics.md).

[Watch a 32-second demo](https://boosty.to/solidhard1/posts/61bba97b-f61f-4e6f-9aa1-2062ceee0c59) · [GBAtemp discussion](https://gbatemp.net/threads/nx-pilot-automate-tests-on-a-real-switch-from-macos-windows-or-linux.687913/) · [Support NX Pilot on Boosty](https://boosty.to/solidhard1)

## Desktop

For a [first install](docs/install.md#english), connect via USB and start DBI’s MTP responder. After verification, enable NX Pilot in Sysmodules → Dynamic and connect over Wi-Fi. Existing users only need to update Desktop for the new instructions.

Use the Russian or US flag to change languages. Press **− and + together** or use [Return to Joy-Con](docs/desktop.md#local-control) to restore the screen and release virtual input. See [screenshot retries](docs/desktop.md#screenshot-retries) for capture timeouts.

- **Install / Update NX Pilot** writes the module and overlay over USB and reads them back. You can leave the module running during the transfer. Restart it after verification to load an update. Pairing and settings are preserved.
- **Show Switch screen** starts a two-second preview over Wi-Fi. **Hide Switch screen** stops it. Use the CLI to save images.
- **Advanced settings** contains fresh microSD installation, key import, console information and removal. [Backup and recovery](docs/desktop.md#usb-maintenance).

The command examples below use the source checkout. To use the installed app and its pairing, replace `./nx-pilot` with the [packaged executable](docs/agents.md#выбрать-клиент).

## Choose a connection

| Task | USB · DBI MTP | Wi-Fi · local network |
| --- | :---: | :---: |
| Download game logs and crash reports | ✓ | ✓ FTP |
| Download existing frame dumps from game log folders | ✓ | ✓ FTP |
| Install or update the settings overlay | ✓ | ✓ FTP |
| Register the computer for audio analysis | ✓ | ✓ FTP |
| Install the paired background module | ✓ | — |
| View the screen and send controller input | — | ✓ NX Pilot |
| Sample memory pools and core 3 activity | — | ✓ NX Pilot 0.9.0 |
| Monitor sound, FPS and free memory in a compatible Ounce2NX build | — | ✓ UDP |

**After pairing**, you can run a calibrated test and retrieve its files without a cable. Select **FTP** on the Switch and follow the [Wi-Fi guide](docs/testing.md#ftp). USB is the default for file transfers. Control and live monitoring use Wi-Fi in both modes. Use a trusted LAN. DBI FTP can expose the SD card to other devices and audio metrics are unencrypted.

## Three settings on the Switch

| Setting | When it takes effect |
| --- | --- |
| **Auto screen off (20s)** | The Switch turns its panel off after 20 seconds without a button press. Press a controller button to wake it. Works offline in HOME, DBI and games. [Update the module and overlay](docs/desktop.md#screen-off-session). |
| **Transfer** | Choose USB or FTP for DBI. The switch does not start a server. Use the matching client command. |
| **Audio analysis** | At the next launch of a [compatible build](integrations/o2nx/README.md). Off by default. |

### What does the audio meter measure?

[Live analysis](docs/audio.md) distinguishes **Active** (at least −36 dBFS), **Weak** (−60 to below −36 dBFS), **Silent** (quiet buffers), **Stalled** (writes stopped) and **Unknown** (insufficient data). It flags possible interruptions. A signal does not confirm speaker output. Only counters leave the console. No audio is recorded.

Desktop reads legacy data and [updated Ounce2NX builds](integrations/o2nx/README.md). Rebuild each compatible port with both headers to exclude constant offsets from its signal level. Existing installations work for audio. The local display timer requires the updated module and overlay.

### Collect logs and frame dumps

Open DBI MTP for USB or [DBI FTP in SD browsing mode](docs/testing.md#ftp) for Wi-Fi. Use one command with the port shown by DBI. The example uses 5000.

```sh
./nx-pilot pull --game orbitals                       # USB
./nx-pilot pull --game orbitals --ftp-port 5000       # Wi-Fi
```

Close the FTP server with `./nx-pilot ftp-close` after the transfer. The archive in `build/logs/` includes SHA-256 hashes. A runtime has to create `draw-dump.bin` before NX Pilot can download it. Compare its hash and the corresponding log entry to rule out an old dump. Live JPEG screenshots are separate.

## Components

| Component | Purpose |
| --- | --- |
| [Console module](scripts/autotest/bridge.c) | Sends JPEG frames and system status over Wi-Fi. Emulates controller buttons and sticks. |
| [CLI](scripts/autotest/control.py) | Checks the expected screen and application before scripted input. Saves intermediate frames for review. |
| [Audio receiver](scripts/pilot_audio.py) | Reports Active, Weak, Silent, Stalled or Unknown. Review suspected interruptions with `audio-report`. |
| [Log collector](scripts/pilot_logs.py) | Reads SD logs via DBI MTP or FTP, records SHA-256 hashes and summarizes recognized Ounce2NX messages. |
| [Test profiles](profiles) | Describe screen regions, expected transitions and timeouts. Reference images stay on your computer. |

## A test run with Orbitals

Once the build is installed and the [test profile is calibrated](docs/orbitals.md), a developer or an AI agent can run `./nx-pilot orbitals` from macOS.

1. **Record a baseline.** NX Pilot reads the current logs through DBI, then returns to HOME.
2. **Replay the test.** The Mac checks screen images over Wi-Fi before sending controller input. The Orbitals profile follows the configured checkpoints through character selection to level loading.
3. **Capture the failure.** If the application exits and HOME appears, the runner follows a calibrated route back to DBI and retrieves the new logs.
4. **Compare runs.** Check the last confirmed screen and the log hashes to see what changed. An agent can repeat the same scenario after you install the next build.

The runner stops on an unexpected screen, a missing reference or a timeout. The Orbitals test resumes an existing save and may trigger autosave.

[Hardware tests](docs/device.md) record the last confirmed screen for each run. A loading screen or cutscene alone does not establish playable gameplay.

## Build from source

For the graphical installer, see [Desktop](docs/desktop.md). The commands below build the original macOS client from source.

Requirements include Python 3.11+, Git, Docker, Atmosphère and ovlSysmodules. For USB collection use DBI with its MTP responder active. Follow the [setup guide](docs/setup.md) for pairing and installation.

```sh
git clone --branch 0.9.3 https://github.com/spetrosyan94/nx-pilot.git
cd nx-pilot
./nx-pilot setup
```

Start DBI → Run MTP responder on the connected console and close competing MTP clients. On the Mac run

```sh
./nx-pilot status
./nx-pilot install-module
```

Start NX Pilot in Sysmodules. Connect the console and Mac to the same trusted network.

```sh
./nx-pilot find
./nx-pilot info
./nx-pilot screen
./nx-pilot watch --seconds 30
./nx-pilot detach
```

For a first test, inspect the captured JPEG and calibrate [HOME](profiles/home-check.json) with your own screenshots before running it. Manual input acts immediately. See [file collection](#collect-logs-and-frame-dumps) for either transport.

## Scope and license

An independent testing tool for software you have permission to test. This repository includes source code, documentation, configuration examples and original artwork. It contains no games, console firmware, pairing keys or game captures. No affiliation with Nintendo or the referenced projects. Product names identify compatible software and test cases.

NX Pilot source is distributed under [GPL-3.0-only](LICENSE). The build uses the Makefile and NPDM template from [sys-botbase v2.5](https://github.com/olliz0r/sys-botbase/tree/45b6a6419624ed1a1f34aabc9f37336d5f130e61) and [libnx](https://github.com/switchbrew/libnx). The USB helpers adapted from Ounce2NX retain the [MIT notice](LICENSE.Ounce2NX). The cover is an AI-generated illustration.
