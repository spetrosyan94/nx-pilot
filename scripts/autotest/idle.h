// SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include <stdbool.h>
#include <stdint.h>
typedef struct {
    uint64_t last_ms, ignore_until, injected, local_until, remote_until;
    bool enabled, dark;
} PilotIdle;
enum { PILOT_IDLE_MS = 20000, PILOT_LOCAL_MS = 15000 };
typedef enum { KEEP_PANEL, WAKE_PANEL, BLANK_PANEL } PanelDecision;

// Check before filtering injected buttons. Both keys must be down in one sample.
static inline bool handoff_chord(uint64_t buttons) {
    const uint64_t pair=(1ULL<<10)|(1ULL<<11);
    return (buttons & pair)==pair;
}

static inline void start_handoff(PilotIdle *s, uint64_t now) {
    s->last_ms=now;
    s->local_until=now+PILOT_LOCAL_MS;
    s->remote_until=0;
}

// A panel already lit by the system gets a new idle interval.
static inline bool system_relight(PilotIdle *s, uint64_t now) {
    if (!s->dark || now < s->remote_until) return false;
    s->dark=false;
    s->last_ms=now;
    return true;
}

// Only the FullKey/system stream can contain NX Pilot input. Never mask a
// Joy-Con press just because the virtual pad happens to hold the same key.
static inline uint64_t local_buttons(const PilotIdle *s, uint64_t now,
                                     uint64_t joy, uint64_t mixed) {
    if (now <= s->ignore_until) mixed &= ~s->injected;
    return (joy | mixed) & 0xf00ffffULL;
}

static inline bool local_wake(PilotIdle *s, uint64_t now, bool leased, uint64_t buttons) {
    if (!buttons || !(leased || s->dark || now < s->local_until)) return false;
    start_handoff(s,now);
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

// HOME and DBI need short navigation bursts. Keep the existing game
// timeout so loading a level does not cause controller reassignment.
static inline uint64_t pad_idle_ms(uint64_t title) {
    return title==0 || title==0x03db12780bd84000ULL ? 5000 : 60000;
}
