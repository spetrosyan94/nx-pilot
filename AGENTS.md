# NX Pilot agent guide

Choose a [skill and example prompt](docs/prompts.md) for setup, testing, diagnostics, benchmarking or recovery. These instructions apply to every skill.

## Before controlling hardware

- Read README.md, docs/setup.md and docs/testing.md. Check the current diff. Preserve local calibration files and existing runs.
- Only use a paired console with permission. Never print pair.bin or pair.h. Keep binaries, screenshots, logs, save data and generated references outside Git. Never publish game assets, account information or device identifiers.
- Run `./nx-pilot info` and inspect `./nx-pilot screen` locally. HOME can retain a suspended application's ID. Verify both the foreground screen and the expected application. A black frame alone does not establish a hang. Check the title and elapsed time against the test plan.
- Use one controller client at a time. Stop on unexpected prompts, update dialogs, controller reassignment, missing references or a changed title. Never blindly retry a button after a network failure. Capture another screenshot first.
- Run `./nx-pilot detach` after manual input. An authorized test includes closing and restarting the target game as needed, without separate permission. Follow the [recovery procedure](docs/agents.md#завершение-прогона) on timeout or a persistent black screen. Verify HOME and the close dialog before confirming. Leave other sessions and save files alone.
- Respect the console display preference. Read it at test start and leave the setting untouched. USB access does not confirm network control.

For USB updates, keep the module running during the DBI transfer. Close the overlay. After verification, exit DBI and distinguish the installed version from the running version in `info`.

A saved key can outlive the module. Follow [first installation](docs/install.md#english) when setting up a new Switch. Describe USB installation and Wi-Fi connection separately.

## File transfer

Read docs/setup.md before updates. Respect Transfer on the console. For FTP use --ftp-port for pull, install-display and audio-setup. The installer verifies a local rollback copy before replacing a known overlay. Close DBI FTP after the operation, including failed transfers. Never upload the paired module or keys over FTP.

## Diagnostics

Use [the command guide](docs/diagnostics.md) for system counters, CSV benchmarks and report matching. Prefer offline files when available. Keep measurements separate from your interpretation. Stop live sampling before handoff or another client session.

## Audio analysis

Read docs/audio.md. Respect the separate overlay preference. The Orbitals runner starts its own listener. Check a short 15–20 second sample of a cinematic before testing gameplay. Distinguish source silence, missing packets and suspected gaps. Use only a verified screen and title for any input. A packet never authorizes a button press. Keep endpoint files, telemetry and local reports private.

## Running a test

- For Orbitals read docs/orbitals.md. Confirm the selected file transport, menu language and local references. For FTP, follow docs/testing.md#ftp on a trusted LAN. Handle initial DBI navigation with ftp-open, inspect the captured frame and verify the displayed port via status before saving a reference. Check that FTP stops afterward. Never substitute an arbitrary frame for a missing reference. The cycle resumes the existing save and may trigger autosave. Do not run on another user's profile.
- Compare the previous archive with the new one. Require changed last.log and verify that prev.log matches the baseline before attributing a crash to a specific run. Check dump hash, capture time and screen separately.
- Report the last confirmed step, first failure, application ID, time interval, and archive location locally. Keep private paths and identifiers out of public documentation. Distinguish controller success, UI progress and game success.
- After each meaningful test update docs/device.md with measured results and limitations. Record hypotheses separately. Keep unsuccessful cases that prevent repeat mistakes.

## Maintaining workflows

When behavior changes, review the affected skills, [prompts](docs/prompts.md), README and runbooks together. Check each example against the CLI and keep game-specific findings in local project notes. If the workspace has a shared guide, update its corresponding skills, prompts and docs in the same task.

## Documentation only

For changes limited to documentation, links, written instructions, skills or prompts, review the diff and verify affected links and examples. Push the reviewed commit to main without bumping VERSION, adding a release entry to CHANGELOG.md, tagging, building packages, creating a GitHub Release or announcing a version. Verify published links as a guest.

Check what ships. For example, Desktop bundles `docs/cover.png`. If the changes also affect the software or its packages, follow the release steps below.

## Before publishing a release

For each release check the CLI version, README, setup instructions, changelog, testing guide, device notes and affected scenario guides. Distinguish client, overlay and module versions. Document migration and rollback. Check the GitHub About text against shipped features. When publishing is authorized, push the reviewed commit and annotated tag together and verify the remote tag resolves to that commit.

Run `.venv/bin/python -m unittest discover -s tests`, validate profiles and inspect `git diff --cached --stat`. Keep third-party notices. Publish only reviewed source, original art and documentation. Never build a release containing pairing data.

## Desktop and native port tests

Read [the agent runbook](docs/agents.md) first. Use the paired Desktop binary when the existing key is under ~/.nx-pilot. The source launcher has separate state. Check the application and current JPEG before input. When authorized and DBI is already open, start MTP from a verified selection, check the responder screen and close the session you opened. Do not ask the operator to repeat a step the paired client can perform. Ask for physical help only when the necessary control path is unavailable.

Keep a baseline and change one factor per run. Record the exact build, route, last confirmed milestone, first failure and rollback. Distinguish a cutscene from responsive gameplay. Keep device-specific evidence private.

## Releasing software and package changes

The repository owner authorizes publication of reviewed NX Pilot changes to this repository. For software and package changes, complete the following steps.

1. Update VERSION, the matching CHANGELOG.md section and affected guides. Use one version for Desktop, module and overlay. Keep the Sysmodules name exactly NX Pilot and store the version separately. Never move a published tag.
2. Run the unit suite and desktop/check_preview.py, validate profiles and inspect the staged diff. Test the package with desktop/smoke.py. State which checks used hardware.
3. Push the reviewed main commit and an annotated version tag together. Verify the remote tag resolves to that commit. Follow the tag run of Desktop packages through publication.
4. Check the GitHub Release body against CHANGELOG.md. Verify NX-Pilot-Mac.zip, NX-Pilot-Windows.zip, NX-Pilot.AppImage and SHA256SUMS. Confirm each digest. A tag or Actions artifact alone leaves the release incomplete.
5. Retry infrastructure failures for the same commit. For a code fix publish a new version and document the failed attempt. Never attach files from another commit. Report any missing package and the failed check.
6. On the release Mac, record the working Desktop version before replacing it. After verifying the published packages and launching the new app, automatically run the workspace cleanup script. Keep the working app and only two local release directories in `dist/`, the current version and the previous verified version for rollback. Remove temporary package copies from this run. Skip cleanup if verification fails or an older build is in use. Preserve sources, logs, pairing data and all GitHub releases.
