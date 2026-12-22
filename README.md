![NX Pilot • On-device testing](docs/cover.png)

# NX Pilot 0.5

**Run repeatable tests on a real Nintendo Switch from your Mac.** NX Pilot gives developers and AI agents a command-line interface to launch an installed build, replay controller input, check what appears on screen and collect diagnostic logs after a crash.

[Установка](docs/setup.md) · [Сценарии](docs/testing.md) · [Проверки на консоли](docs/device.md) · [Для ИИ-агентов](AGENTS.md)

**Experimental.** A paired Mac can send controller input in HOME and applications. Use a trusted local network and a console you control. Keep build artifacts private.

## New in 0.5

**Check for sound while a game runs.** Enable **Audio analysis** in the Switch overlay for an instrumented Ounce2NX build. The Mac shows signal level, late buffers and gaps in telemetry alongside frame rate and available process memory. Only counters leave the console. No audio is recorded.

[Set up live audio](docs/audio.md) · [Integrate a runtime](integrations/o2nx/README.md) · [Release notes](CHANGELOG.md#05)

The overlay defaults to Off. Use a trusted private network. Audio telemetry is separate from the paired control connection and travels over unencrypted UDP. The 0.3 background module still works.

## Diagnostics in 0.4.2

Track black frames separately from still images and extend observation with `--watch-seconds`. [Compare runtime diagnostics](docs/orbitals.md) for audio activity in logs, fourth-core scheduling, GPU cache settings and CPU memory requests. The client distinguishes a requested fourth core from a runtime refusal.

## Upgrading from 0.4

The Mac client checks the DBI 921 FTP submenu before selecting SD browsing. **Recalibrate the DBI references for both USB and FTP** using the [upgrade notes](CHANGELOG.md#041). Keep the 0.4 overlay and paired module.

## New in 0.4

- Choose **USB** (default) or **FTP** in the optional Switch overlay. DBI handles files. The background module keeps its existing permissions.
- Let an agent [open DBI FTP and check the first screen](docs/testing.md#ftp) from the paired Mac. A calibrated Orbitals cycle can start and stop FTP around each archive. This path is experimental. Use a trusted LAN only.
- Track identical frames, changed system reports, memory pressure, scene dimensions, sampler filters and application sleep requests in run comparisons.

The 0.3 module remains compatible. Update the Mac client and rebuild the overlay for the new selector. See the [upgrade guide](docs/setup.md#проверка-и-обновление).

## Display preference

Enable **Screen off during tests** in the optional NX Pilot overlay on the Switch. The screen stays lit during setup. The Orbitals runner reads the setting from the SD card via DBI and requests panel blanking when the test starts. It restores the screen on exit. A console-side timer handles lost connections while the module is running.

[Setup and limitations](docs/testing.md#экран-во-время-автотеста) · [Changelog](CHANGELOG.md)

## What it does

| Component | Purpose |
| --- | --- |
| [Console module](scripts/autotest/bridge.c) | Sends JPEG frames and system status over Wi-Fi. Emulates controller buttons and sticks. |
| [Mac client](scripts/autotest/control.py) | Checks the expected screen and application before scripted input. Saves intermediate frames for review. |
| [Audio receiver](scripts/pilot_audio.py) | Reports Active, Silent, Stalled or Unknown. Review suspected interruptions with `audio-report`. |
| [Log collector](scripts/pilot_logs.py) | Reads SD logs via DBI MTP or FTP, records SHA-256 hashes and summarizes recognized Ounce2NX messages. |
| [Test profiles](profiles) | Describe screen regions, expected transitions and timeouts. Reference images stay on your Mac. |

## A test run with Orbitals

Once the build is installed and the [test profile is calibrated](docs/orbitals.md), a developer or an AI agent can run `./nx-pilot orbitals` from macOS.

1. **Record a baseline.** NX Pilot reads the current logs through DBI, then returns to HOME.
2. **Replay the test.** The Mac checks screen images over Wi-Fi before sending controller input. The Orbitals profile follows 17 checkpoints through character selection to level loading.
3. **Capture the failure.** If the application exits and HOME appears, the runner follows a calibrated route back to DBI and retrieves the new logs.
4. **Compare runs.** Check the last confirmed screen and the log hashes to see what changed. An agent can repeat the same scenario after you install the next build.

The runner stops on an unexpected screen, a missing reference or a timeout. The Orbitals test resumes an existing save and may trigger autosave.

**[Verified on one console](docs/device.md)** — NX Pilot reached the loading screen and collected logs automatically after the game exited. Gameplay remains unverified.

## Quick start

Requirements include Python 3.11+, Git, Docker, Atmosphère and ovlSysmodules. For USB collection use DBI with its MTP responder active. Follow the [setup guide](docs/setup.md) for pairing and installation.

```sh
git clone --branch 0.5 https://github.com/spetrosyan94/nx-pilot.git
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

For a first test, inspect the captured JPEG and calibrate [HOME](profiles/home-check.json) with your own screenshots before running it. Manual input acts immediately. To collect logs, open DBI MTP and run `./nx-pilot pull`.

## Scope and license

An independent testing tool for software you have permission to test. This repository includes source code, documentation, configuration examples and original artwork. It contains no games, console firmware, pairing keys or game captures. No affiliation with Nintendo or the referenced projects. Product names identify compatible software and test cases.

NX Pilot source is distributed under [GPL-3.0-only](LICENSE). The build uses the Makefile and NPDM template from [sys-botbase v2.5](https://github.com/olliz0r/sys-botbase/tree/45b6a6419624ed1a1f34aabc9f37336d5f130e61) and [libnx](https://github.com/switchbrew/libnx). The USB helpers adapted from Ounce2NX retain the [MIT notice](LICENSE.Ounce2NX). The cover is an AI-generated illustration.
