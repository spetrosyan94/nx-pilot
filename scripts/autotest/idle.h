// SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include <stdbool.h>
#include <stdint.h>
typedef struct {
    uint64_t last_ms, ignore_until, injected;
    bool enabled, dark;
} PilotIdle;
enum { PILOT_IDLE_MS = 15000 };
typedef enum { KEEP_PANEL, WAKE_PANEL, BLANK_PANEL } PanelDecision;

static inline PanelDecision idle_decide(PilotIdle *s, uint64_t now, bool enabled,
                                        uint64_t buttons, bool lit) {
    if (enabled && !s->enabled) s->last_ms = now;
    s->enabled = enabled;
    if (!enabled) return s->dark ? WAKE_PANEL : KEEP_PANEL;
    if (now <= s->ignore_until) buttons &= ~s->injected;
    if (buttons) s->last_ms = now;
    if (now - s->last_ms < PILOT_IDLE_MS)
        return s->dark ? WAKE_PANEL : KEEP_PANEL;
    return lit ? BLANK_PANEL : KEEP_PANEL;
}
