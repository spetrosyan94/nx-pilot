# O2NX audio sender

These two headers integrate with a cooperating O2NX runtime. They do not monitor other processes. The Mac client and the overlay cannot enable audio telemetry on their own. This integration assumes the libnx output service handles 48 kHz, interleaved stereo, signed 16-bit samples on a single writer thread. Other audio paths require separate integration.

## Integration points

1. Copy both headers into the runtime source directory. Include `pilot_sender.h` once in the output implementation after libnx, `o2n/log.h` and `o2n/gate.h`. The latter two supply the diagnostic logger and the registry for runtime-owned threads.
2. On the supported output path, call `pilot_audio_start(&g_o2n_gfx.game_frames)` once from boot, after audio initialization and before releasing the libnx service manager. Declare `void pilot_audio_start(const uint32_t *frames);` in the caller. The frame counter must outlive the sender. Review BSD service availability and session limits for each port. Do not initialize a second libnx BSD client over an existing one.
3. Insert the following after a successful buffer submission, before advancing the timestamp of the last accepted write. Use the actual submitted PCM. Keep the existing playback path independent of telemetry.

```c
if (__atomic_load_n(&pilot_running, __ATOMIC_ACQUIRE)) {
    uint64_t begin = armGetSystemTick();
    pilot_sample(&total_audio, pcm, frames, now, last_write, queued_before_reap);
    if (last_write && queued_before_reap && queued_after_submit == frames)
        total_audio.drains++;
    pilot_publish(&meter, &total_audio);
    total_audio.ticks += armGetSystemTick() - begin;
}
```

All times use the 19.2 MHz system counter. Use zero for last_write after stop, purge and reopen. Queue lengths are stereo frame counts. Late writes are a heuristic. Queries may already have reclaimed buffers. Unmeasured queue transitions, intentional pauses and thread scheduling can affect the estimate. The meter cost is visible one accepted write later.

4. Rebuild the port. Follow [setup and testing](../../docs/audio.md). Compare identical scenes with the preference off and on. Check for changes to game networking, process memory, frame rate, audio latency and stability. The sender assumes a single title per process and terminates with it. No network calls, waits for the receiver, allocations or disk writes occur in the sample loop.

## Transport

The flag file `/config/nx-pilot-audio.flag` must contain exactly `NX Pilot 1` plus LF. The 16-byte destination file contains ASCII NPA1, four IPv4 bytes in network order and an eight-byte stream identifier. The ID is for routing diagnostics only. A dedicated thread with a 16 KiB stack sends up to two 136-byte datagrams per second to UDP 6217. The BSD service also requires transfer memory. Missing or invalid settings leave the sender off. The sender has no command protocol.

Use both headers from the same version. Submit 1–2048 stereo frames per call. The meter ignores empty or oversized blocks. Upgrade Desktop before sending v2 packets. The 16-byte configuration file is unchanged.

Each v2 datagram consists of 17 little-endian uint64 values in this order.

| Index | Meaning |
| --- | --- |
| 0–3 | Magic 0x324155504e, stream ID, sequence, sender tick |
| 4–7 | Accepted buffers, stereo frames, sum of squared samples across both channels, full-scale sample count |
| 8–11 | Suspected late writes, estimated lateness in microseconds, observed queue drains during writes, meter elapsed ticks |
| 12–15 | Last write tick, sender thread CPU ticks, game frame counter, bytes remaining in process budget |
| 16 | Sum of squared deviations from each channel mean, computed per submitted block |

Desktop 0.6.8 also reads 128-byte v1 packets with magic 0x314155504e and no field 16. The receiver uses a fresh baseline when the format changes. Older receivers ignore v2. Both formats describe submitted PCM. Neither measures speaker output.

Counts are cumulative within one process. Differences in energy account for unsigned wraparound. Zero last-write tick indicates no submission seen. Do not expose the port to public networks. The datagrams do not carry PCM, credentials or control messages. They are unauthenticated. The receiver filters the source IP and stream ID. Never derive controller actions from a packet.

Run the portable meter checks with `cc -std=c11 -O2 -Wall -Werror -fsanitize=undefined tests/audio_meter.c -o build/test-meter && build/test-meter` from the repository root.
