---
name: nx-pilot-diagnostics
description: Collect NX Pilot logs through DBI or investigate a crash using existing archives and screenshots.
---

# NX Pilot Diagnostics

Read [the shared checks](../../../docs/prompts.md#before-a-run) before using the console.

1. Prefer supplied archives for offline review. For a live collection record the run interval, title, last frame and who closed the app. Use [DBI transfer](../../../docs/agents.md) when the game is no longer active.
2. For [system reports](../../../docs/diagnostics.md#system-reports) use `pull --system-only` before and after the run, then `diagnostics AFTER --baseline BEFORE --run RUN.jsonl`. Omit unavailable optional arguments. Check clock skew, report process and repeated files before attribution. Use `pull` for available system reports and game logs. Scope with `pull --game NAME` only for an existing Ounce2NX log directory. NAME is its folder name. For DBI FTP add `--ftp-port PORT` using the displayed port. Close the session you opened and verify the DBI screen.
3. Compare SHA-256 digests in each archive’s `summary.json`. For Ounce2NX run `compare BASELINE_LOG NEW_LOG` on the actual log files. For rotating logs, expect a changed last.log and a prev.log matching the prior last.log. Flag ambiguous rotation. Check each system report's time and title separately.
4. Distinguish a confirmed crash, an agent exit and a lost connection. Missing reports leave the cause open. Keep raw evidence local.
