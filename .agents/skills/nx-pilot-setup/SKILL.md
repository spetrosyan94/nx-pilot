---
name: nx-pilot-setup
description: Check NX Pilot installation, pairing or first connection when setting up a Switch for testing.
---

# NX Pilot Setup

Read [the shared checks](../../../docs/prompts.md#before-a-run) before using the console.

Desktop 0.9.5 offers to download and verify missing ovlSysmodules. Use `--with-sysmodules` for authorized CLI installation only. Preserve existing copies. Follow the [manual steps](../../../docs/install.md#english) if downloading fails.

1. Follow [installation](../../../docs/install.md). Identify the installed client and run `--version`. Desktop and the source launcher keep separate pairing files. Reuse the paired client. Never print or copy a key into chat.
2. A saved key selects the Desktop hint and may survive removal. For a first install use USB and DBI MTP, then enable the module after verification. For an update close the overlay and keep the module running during DBI MTP. Exit DBI after verification. Restart the module to activate the update and verify with `info`. Stop the module before removal. Use the labels in the selected language.
3. For a paired console, use `info` and inspect a fresh `screen` JPEG. Report client and module versions separately. A successful DBI transfer only verifies file access.
4. If discovery fails, check the active module and LAN using [setup](../../../docs/setup.md). Preserve pairing. Reinstall or re-pair only when requested. For a connection check, finish without controller input.
