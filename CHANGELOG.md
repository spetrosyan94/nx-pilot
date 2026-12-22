# Changelog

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
