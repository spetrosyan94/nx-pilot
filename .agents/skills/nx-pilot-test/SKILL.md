---
name: nx-pilot-test
description: Run or calibrate an NX Pilot gameplay route and verify the result on screen.
---

# NX Pilot Test

Read [the shared checks](../../../docs/prompts.md#before-a-run) before using the console.

1. Inspect the [plan](../../../docs/testing.md) and its local references. Check the first screen, menu language, title and save slot. A missing reference blocks that step. During calibration verify the selection against a neighboring item before allowing clicks.
2. Run `run --plan PATH`. For an array with in-game clicks add `--game HEX_TITLE_ID`. An object plan carries its own game ID. The bundled HOME example changes selection and needs local references.
3. Check the resulting frame. For a control test, verify motion after a planned input. A cutscene alone proves only that playback began. On mismatch stop input and use [recovery](../nx-pilot-recovery/SKILL.md).
4. Report the final confirmed step, first mismatch and local evidence. Release control as described in the shared checks.
