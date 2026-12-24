# Diagnostics plan

The Switch returns counters on request. Desktop calculates measurements and saves local files. An agent checks the scene, compares runs and investigates causes. No background recorder, database or charts.

## Status in 0.9.4

**Available on the computer since 0.9.0.** The CLI imports sys-clk and frame CSVs, calculates FPS and frame time percentiles, and skips known reports by hash and labels the rest by time and title ID. Commands and file formats are listed below. Versions 0.9.1 and 0.9.2 refine setup and update guidance. The installed 0.9.0 module can stay in place.

**[Tested on one Switch](device.md#nx-pilot-091).** Module 0.9.1 returned counters for all four memory pools and core 3. Desktop recorded 61 samples over 60 seconds and summarized a separate 30-second run. System reports were collected through DBI before and after the test. Independent accuracy and overhead measurements are pending. The system report collector also needs an end-to-end DBI test without an Ounce2NX directory.

| Measurement | Available now | Next check |
| --- | --- | --- |
| CPU load per core | Idle ticks on core 3 only, including system activity | Test a separate build with access to cores 0–2 and measure scheduling overhead |
| GPU load | Planned | Test a bounded nvdrv buffer and compare memory before enabling polling |
| Free and used RAM | Physical application, applet, system and system-unsafe pools | Check against a second monitor on hardware |
| CPU, GPU and memory clock targets | Import sys-clk CSV | Evaluate direct clkrst reads |
| Measured frequencies | Import sys-clk real frequency columns when present | Check sys-clk IPC compatibility and sampling age |
| SoC, board and skin temperatures | Import available sys-clk columns | Check skin temperature via tc independently |
| Power | Import available sys-clk readings | Compare dock and battery conditions separately |
| Game FPS | Offline frame timestamps and existing O2NX audio counters | Validate an optional SaltyNX reader on supported games |
| Frame times and lows | Offline analysis of consecutive frame records | Test stall detection, frame loss and recording overhead before live capture |
| System errors | Collect Atmosphère reports through DBI and match local evidence | Check clock skew, restarts and multiple launches |
| Fan | Planned | Distinguish PWM duty from measured RPM |
| Run history and clock comparisons | Separate local files per run | Compare equal scenes with measured clocks, power mode and temperature recorded |

## Next steps in order

1. Repeat `metrics`, `monitor`, `benchmark` and `pull --system-only` on a game without Ounce2NX. For a 60-second run check 61 samples, the initial null CPU reading, stable PID, timestamps and controller release. Compare a game without Ounce2NX with a separate instrumented test. Verify the report window and clock offset.
2. Measure the cost of sampling before adding sources. Compare a stopped module, an idle module and an active session. Check memory recovery and responsiveness after repeated starts and stops.
3. Evaluate opt-in access to cores 0–2, then clock and temperature sources. Keep targets separate from measured rates. Compare stock and existing custom profiles without changing settings automatically.
4. Validate a read-only frame source on compatible games. Require continuous frame numbers before reporting lows or stalls. Investigate missing frames and lost connections separately.
5. Test GPU monitoring in isolation. Check transfer memory and service shutdown before deciding whether to include it. Evaluate fan data separately.

Hardware acceptance requires repeated runs with the module stopped, idle and sampling on the same route. Compare free physical memory, CPU time, frame pacing, input and handoff. Keep other components fixed. Stop on unexplained stalls. Avoid sleep tests on affected consoles.

## Commands in 0.9.0

Use the [paired executable](desktop.md) on macOS, Windows or Linux. Examples show arguments after the executable. Use absolute paths with the source launcher, which changes to the repository directory. Keep recordings private.

From the directory containing the unpacked app, check the available commands first.

| Platform | Command |
| --- | --- |
| macOS | `"./NX Pilot.app/Contents/MacOS/NX Pilot" --help` |
| Windows PowerShell | `.\nx-pilot.exe --help` |
| Linux | `./NX-Pilot.AppImage --help` |

### Live samples

```text
metrics
monitor --duration 60 --output scene.jsonl
benchmark --duration 180 --output run.jsonl
```

These experimental commands require module 0.9.0 or later. Check its version with `info`. Use a fresh screen to confirm the scene before and after recording. HOME can keep a suspended title. Use one client at a time. Stop with Ctrl+C before returning control. No new worker or service runs between requests.

- `metrics` returns one snapshot, so `cpu_pct` is always null. Use `monitor` or `benchmark` for CPU load.
- `monitor` streams JSONL. `benchmark` prints a JSON summary with count, minimum, maximum and mean of available values. Both sample at the start and then once a second for 1–3600 seconds. Optional `--output` writes raw JSONL and refuses to overwrite files. A failed command may leave a partial recording. Check exit status and sample count.
- Each row includes run ID, sequence, host send and receive times in Unix nanoseconds, console ticks at 19.2 MHz, firmware, module, title, PID and physical pool sizes in bytes. Core 3 load includes system work. Pool space is shared and does not indicate the game heap limit. Missing readings are null. A title, PID or core change ends recording. No screenshots or input are sent during sampling.

### Offline benchmarks

```text
benchmark --sys-clk context.csv
benchmark --frames frames.csv
```

Use one scene and one power profile per file. For a [sys-clk export](https://github.com/retronx-team/sys-clk/blob/1fd95096eb08e21e390b50d8cc05223d0ebb6795/sysmodule/src/file_utils.cpp), keep the header and select the relevant rows. Desktop expects timestamp in milliseconds, profile and app_tid. It summarizes available columns ending in _hz, _milliC and _mw separately. Compare requested and measured frequencies. Check for clock changes within the same profile. NX Pilot does not change clocks or enable CSV logging.

For frame analysis supply your own CSV with header `frame,timestamp_ns`, sequential integer frame numbers and increasing timestamps in nanoseconds from one presentation source. Missing numbers invalidate the recording. JPEG cadence and display refresh cannot establish game FPS. No live frame reader is included in these commands.

FPS equals interval count divided by elapsed seconds. Frame time percentiles use nearest rank. Low FPS equals 1000 divided by the mean of the slowest 1% or 0.1% of intervals in milliseconds, rounding the tail count up. Results below 1000 or 10000 intervals respectively are null.

### System reports

```text
pull --system-only
diagnostics AFTER --baseline BEFORE --run run.jsonl
```

Use DBI MTP or append `--ftp-port PORT` to pull on a trusted network with FTP selected. Collect once before and once after the test. Use the printed archive paths for BEFORE and AFTER. This mode skips Ounce2NX directories. It copies available crash_reports, fatal_reports, fatal_errors and logs under /atmosphere. Missing and empty directories appear separately in the pull result. Transfer errors stop the command.

`diagnostics AFTER` works offline. The optional baseline skips known SHA-256 digests. The optional recording compares the leading Unix seconds in report filenames with host request times, assuming synchronized clocks. A matching Program ID yields `title_and_time` within that window. Other labels are `time_only`, `outside_window` and `unknown`. Verify clock offset, process and visible scene before attribution. Multiple files may describe one incident. A system report during a run cannot establish the cause.

### Upgrade and rollback

Offline analysis and system-only pull work without a module upgrade. For live samples [update over USB](install.md#english) and verify the running version after restarting the module. The overlay has no new settings. Keep pairing and preferences. To roll back, stop sampling, restore the previous paired module from a private backup and use the matching client. Avoid Power on [affected consoles](https://github.com/spetrosyan94/nx-pilot/issues/1).
