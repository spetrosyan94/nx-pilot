---
name: nx-pilot-benchmark
description: Compare NX Pilot runs, frame timing, sound or memory across builds or settings.
---

# NX Pilot Benchmark

Read [the shared checks](../../../docs/prompts.md#before-a-run) before using the console.

Use [benchmark modes](../../../docs/diagnostics.md) separately. For a local export run `benchmark --sys-clk FILE` or `benchmark --frames FILE`. Check source, sequence, profile and units. With exclusive access and module 0.9.0, use `benchmark --duration 180 --output NEW.jsonl` for memory pools and core 3 only. Check for 181 samples and a successful exit. Stop sampling before handoff.

1. Match the route, clocks, display mode, workload and capture cadence. Change one factor. Confirm it took effect. For existing runs record mismatches before comparing.
2. Align equal intervals at the same visible milestone. Separate loading, cinematics and gameplay. If only a loading interval is comparable, limit the conclusion to loading.
3. Use [audio and runtime metrics](../../../docs/audio.md) only when supported and present. Use `audio-report FILE` on an existing JSONL recording. JPEG capture rate cannot establish game FPS. Separate missing packets, silent audio and queue starvation. A counter increase alone cannot prove audible clicks.
4. Report baseline, variant, units, repeat count, range and visual cost. Mark absent data unavailable. If repeats disagree, keep the baseline pending further evidence.
