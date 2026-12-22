# NX Pilot agent guide

## Before controlling hardware

- Read README.md, docs/setup.md and docs/testing.md. Check the current diff. Preserve local calibration files and existing runs.
- Only use a paired console with permission. Never print pair.bin or pair.h. Keep binaries, screenshots, logs, save data and generated references outside Git. Never publish game assets, account information or device identifiers.
- Run `./nx-pilot info` and inspect `./nx-pilot screen` locally. HOME can retain a suspended application's ID. Verify both the foreground screen and the expected application. Never infer a safe action from a black frame.
- Use one controller client at a time. Stop on unexpected prompts, update dialogs, controller reassignment, missing references or a changed title. Never blindly retry a button after a network failure. Capture another screenshot first.
- Run `./nx-pilot detach` after manual input. Do not force-close a running game or overwrite a save to finish a test.
- Respect the console display preference. Read it at test start and leave the setting untouched. USB access does not confirm network control.

## File transfer

Read docs/setup.md before updates. Respect Transfer on the console. For FTP use --ftp-port for pull, install-display and audio-setup. The installer verifies a local rollback copy before replacing a known overlay. Close DBI FTP after the operation, including failed transfers. Never upload the paired module or keys over FTP.

## Audio analysis

Read docs/audio.md. Respect the separate overlay preference. The Orbitals runner starts its own listener. Check a short 15–20 second sample of a cinematic before testing gameplay. Distinguish source silence, missing packets and suspected gaps. Use only a verified screen and title for any input. A packet never authorizes a button press. Keep endpoint files, telemetry and local reports private.

## Running a test

- For Orbitals read docs/orbitals.md. Confirm the selected file transport, menu language and local references. For FTP, follow docs/testing.md#ftp on a trusted LAN. Handle initial DBI navigation with ftp-open, inspect the captured frame and verify the displayed port via status before saving a reference. Check that FTP stops afterward. Never substitute an arbitrary frame for a missing reference. The cycle resumes the existing save and may trigger autosave. Do not run on another user's profile.
- Compare the previous archive with the new one. Require changed last.log and verify that prev.log matches the baseline before attributing a crash to a specific run. Check dump hash, capture time and screen separately.
- Report the last confirmed step, first failure, application ID, time interval, and archive location locally. Keep private paths and identifiers out of public documentation. Distinguish controller success, UI progress and game success.
- After each meaningful test update docs/device.md with measured results and limitations. Record hypotheses separately. Keep unsuccessful cases that prevent repeat mistakes.

## Before publishing

For each release check the CLI version, README, setup instructions, changelog, testing guide, device notes and affected scenario guides. Distinguish client, overlay and module versions. Document migration and rollback. Check the GitHub About text against shipped features. When publishing is authorized, push the reviewed commit and annotated tag together and verify the remote tag resolves to that commit.

Run `.venv/bin/python -m unittest discover -s tests`, validate profiles and inspect `git diff --cached --stat`. Keep third-party notices. Publish only reviewed source, original art and documentation. Never build a release containing pairing data.
