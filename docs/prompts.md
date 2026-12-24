# Test your Switch with an AI agent

Open the NX Pilot repository in Codex, Claude Code or another agent with terminal access. The skills live in [the source tree](../.agents/skills/). If your agent does not discover them, give it the linked SKILL.md and the prompt below. Desktop users can use their existing pairing.

## Copy a prompt

Replace the bracketed text with your local paths or test goal.

| Skill | Prompt |
| --- | --- |
| [Setup](../.agents/skills/nx-pilot-setup/SKILL.md) | Check my NX Pilot connection and show the current screen without pressing anything. |
| [Test](../.agents/skills/nx-pilot-test/SKILL.md) | Run [calibrated plan] once. Verify [milestone] with a screenshot and report where the run stopped. |
| [Diagnostics](../.agents/skills/nx-pilot-diagnostics/SKILL.md) | Compare [baseline archive] with [latest archive]. Which reports belong to this run? |
| [Benchmark](../.agents/skills/nx-pilot-benchmark/SKILL.md) | Compare [run A] and [run B] over [same scene]. Show measured changes and missing data. |
| [Recovery](../.agents/skills/nx-pilot-recovery/SKILL.md) | Stop automated input and return control to my Joy-Con. Verify the result. |

## Setup prompt

> Help me check whether NX Pilot is installed or only the pairing key remains. Explain the next step in my Desktop language. Do not install anything or change pairing.

> Install NX Pilot and, if missing, let Desktop download and verify ovlSysmodules. Keep any existing copy. Show the [manual steps](install.md#english) if the download fails.

> Update NX Pilot over USB using my paired Desktop. Keep the module running during DBI MTP. Report the version on the card separately from the version running after activation.

## Diagnostics prompts

- Summarize [sys-clk CSV] and [frame CSV] offline. Check the time range, missing frames and clock changes before comparing the results.
- With exclusive access, record [scene] for 60 seconds using [live sampling](diagnostics.md#live-samples). Report core 3 activity, memory pools and any missing samples. Do not infer game FPS from screenshots.

## Before a run

- Follow [AGENTS.md](../AGENTS.md). For offline comparisons keep the console untouched. For live tests confirm authorization and exclusive access. Stop if the owner takes control.
- [Pair once](install.md#english) and use the [paired client](agents.md#выбрать-клиент). Commands in the skills are arguments to that executable. Keep keys, captures and logs local.
- Check `info` and inspect a fresh `screen` before input. Calibrate each [plan](testing.md) with your own screenshots. The included examples require local references. Start with a read-only screen check.
- After manual input run `detach`. When returning control to the player use `handoff` on supported modules and check the display and controller state. Report any failed cleanup.

DBI provides file access over USB or FTP. System reports depend on what Atmosphère saved. Detailed game logs require a compatible runtime. [System sampling](diagnostics.md) works independently. See [supported features](../README.md#choose-a-connection).
