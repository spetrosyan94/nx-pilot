// SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include <stdbool.h>
#include <stdint.h>
typedef struct {
    uint64_t last_ms, ignore_until, injected, local_until;
    bool enabled, dark;
} PilotIdle;
enum { PILOT_IDLE_MS = 15000 };
typedef enum { KEEP_PANEL, WAKE_PANEL, BLANK_PANEL } PanelDecision;

// Only the FullKey/system stream can contain NX Pilot input. Never mask a
// Joy-Con press just because the virtual pad happens to hold the same key.
static inline uint64_t local_buttons(const PilotIdle *s, uint64_t now,
                                     uint64_t joy, uint64_t mixed) {
    if (now <= s->ignore_until) mixed &= ~s->injected;
    return (joy | mixed) & 0xf00ffffULL;
}

static inline bool local_wake(PilotIdle *s, uint64_t now, bool leased, uint64_t buttons) {
    if (!buttons || !(leased || s->dark || now < s->local_until)) return false;
    s->last_ms=now;
    s->local_until=now+PILOT_IDLE_MS;
    return true;
}

static inline PanelDecision idle_decide(PilotIdle *s, uint64_t now, bool enabled,
                                        uint64_t buttons, bool lit) {
    if (enabled && !s->enabled) s->last_ms = now;
    s->enabled = enabled;
    if (!enabled) return s->dark ? WAKE_PANEL : KEEP_PANEL;
    if (buttons) s->last_ms = now;
    if (now - s->last_ms < PILOT_IDLE_MS)
        return s->dark ? WAKE_PANEL : KEEP_PANEL;
    return lit ? BLANK_PANEL : KEEP_PANEL;
}
