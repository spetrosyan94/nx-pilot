---
name: nx-pilot-benchmark
description: Compare NX Pilot runs, frame timing, sound or memory across builds or settings.
---

# NX Pilot Benchmark

Read [the shared checks](../../../docs/prompts.md#before-a-run) before using the console.

1. Match the route, clocks, display mode, workload and capture cadence. Change one factor. Confirm it took effect. For existing runs record mismatches before comparing.
2. Align equal intervals at the same visible milestone. Separate loading, cinematics and gameplay. If only a loading interval is comparable, limit the conclusion to loading.
3. Use [audio and runtime metrics](../../../docs/audio.md) only when supported and present. Use `audio-report FILE` on an existing JSONL recording. JPEG capture rate cannot establish game FPS. Separate missing packets, silent audio and queue starvation. A counter increase alone cannot prove audible clicks.
4. Report baseline, variant, units, repeat count, range and visual cost. Mark absent data unavailable. If repeats disagree, keep the baseline pending further evidence.
