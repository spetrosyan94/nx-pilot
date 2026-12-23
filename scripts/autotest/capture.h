// SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include <stdint.h>
#include <stddef.h>

enum { CAP_INIT = 1, CAP_JPEG, CAP_SIZE };
typedef struct {
    uint32_t stage, attempts, timeout_ms;
} CaptureFailure;

// Keep one service session. Only repeat the read, never an input command.
static Result capture_frame(u8 *jpg, size_t capacity, u64 *size, CaptureFailure *failure) {
    static const uint32_t waits[] = {200, 500, 1000};
    *failure = (CaptureFailure){CAP_INIT, 0, 0};
    *size = 0;
    Result rc = capsscInitialize();
    if (rc) return rc;
    for (unsigned i = 0; i < sizeof(waits)/sizeof(waits[0]); ++i) {
        *failure = (CaptureFailure){CAP_JPEG, i+1, waits[i]};
        *size = 0;
        rc = capsscCaptureJpegScreenShot(size, jpg, capacity, ViLayerStack_Default,
                                         (int64_t)waits[i] * 1000000);
        if (rc != 0xdcce) break;
    }
    capsscExit();
    if (!rc && (!*size || *size > capacity)) {
        failure->stage = CAP_SIZE;
        rc = 1;
    }
    if (rc) *size = 0;
    return rc;
}
