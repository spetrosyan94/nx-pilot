---
name: nx-pilot-recovery
description: Handle a lost NX Pilot connection, failed capture, stalled route or controller handoff.
---

# NX Pilot Recovery

Read [the shared checks](../../../docs/prompts.md#before-a-run) before using the console.

1. Stop sending inputs. Record the last acknowledged action. On owner takeover, end automation. If requested, use `handoff` on supported modules and verify the display and detached controller. Never resume on a timer.
2. For uncertain input delivery, request `info` and a fresh `screen` before deciding anything. HOME can retain a suspended title. A black frame or capture timeout alone is inconclusive. Never replay an unconfirmed press automatically.
3. Follow [end of run](../../../docs/agents.md#завершение-прогона) for an authorized restart. Verify the target, HOME and close dialog. Stop for saving, a PIN, an unexpected prompt or another active session. Avoid Power and reboot as recovery shortcuts.
4. If unreachable, report the last confirmed state and the smallest physical action needed. Record whether control was actually released.
