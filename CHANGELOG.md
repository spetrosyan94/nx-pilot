# Changelog

## 0.2

- Added **Гасить экран**, an optional on-console toggle in the NX Pilot Tesla overlay. Changing the setting leaves the screen on. The Orbitals runner reads the preference through DBI and requests screen-off at test start.
- Added panel status, automatic restoration on test exit and a 20-second renewable timeout on the console for lost connections. The module must remain running.
- Added a capture check before input, plus an explicit `--screen-off` option for standalone `watch` and `run` sessions.
- Added graphics-pool failure details and SD queue metrics to comparison reports. Updated Orbitals reference regions for animated backgrounds. Recalibrate local JPEGs when upgrading.

**Upgrade** — Rebuild and restart the 0.2 module with your existing pairing data. Install the optional overlay with `./nx-pilot install-display`. Physical panel behavior remains experimental. See [setup](docs/setup.md) and [testing](docs/testing.md).

## 0.1

Initial paired controller, screenshot capture, calibrated test plans and DBI log collection.
