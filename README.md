![NX Pilot • On-device testing](docs/cover.png)

# NX Pilot 0.1

Test homebrew on a real Nintendo Switch from macOS. Replay a menu sequence, see the last screen before an exit, and compare diagnostic logs across builds.

[Установка](docs/setup.md) · [Сценарии](docs/testing.md) · [Проверки на консоли](docs/device.md) · [Для ИИ-агентов](AGENTS.md)

**Experimental.** A paired Mac can send controller input in HOME and applications. Use a trusted local network and a console you control. Keep build artifacts private.

## What it does

| Component | Purpose |
| --- | --- |
| [Console module](scripts/autotest/bridge.c) | Sends JPEG frames and system status over Wi-Fi. Emulates controller buttons and sticks. |
| [Mac client](scripts/autotest/control.py) | Checks the expected screen and application before scripted input. Saves intermediate frames for review. |
| [USB collector](scripts/pilot_logs.py) | Reads SD logs via DBI MTP, records SHA-256 hashes and summarizes recognized Ounce2NX messages. |
| [Test profiles](profiles) | Describe screen regions, expected transitions and timeouts. Reference images stay on your Mac. |

The [Orbitals example](docs/orbitals.md) has 17 checkpoints from MTP to level loading and 13 for returning to MTP after an exit. On one calibrated console, the runner reached loading and collected logs automatically after the application exited. [Hardware notes](docs/device.md). A timeout, unknown screen or missing reference stops the script. Reaching a loading screen does not mean the level passed.

## Quick start

Requirements include Python 3.11+, Git, Docker, Atmosphère and ovlSysmodules. For USB collection use DBI with its MTP responder active. Follow the [setup guide](docs/setup.md) for pairing and installation.

```sh
git clone --branch 0.1 https://github.com/spetrosyan94/nx-pilot.git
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
