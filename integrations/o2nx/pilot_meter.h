#pragma once
#include <stdint.h>
#include <stdbool.h>

// One writer, one sampler. No PCM leaves the submitting thread.
typedef struct {
    uint64_t writes, frames, energy, clips, gaps, late_us, drains, ticks, last, ac_energy;
} PilotCounts;
typedef struct { uint64_t seq; PilotCounts counters; } PilotMeter;
#define PILOT_FIELDS(F) F(writes) F(frames) F(energy) F(clips) F(gaps) F(late_us) F(drains) F(ticks) F(last) F(ac_energy)
static inline void pilot_sample(PilotCounts *v, const int16_t *pcm, unsigned frames,
                                uint64_t now, uint64_t previous, unsigned queued) {
    // Bound both squared channel sums and the supported wire frame count.
    if (!frames || frames>2048) return;
    int64_t sum[2]={0,0};
    uint64_t power=0;
    for (unsigned i=0;i<frames*2;i++) {
        int32_t x=pcm[i];
        sum[i&1]+=x;
        power+=(uint64_t)(x*x);
        v->clips+=(x==32767 || x==-32768);
    }
    // Sum of squared deviations from each channel's own block mean.
    v->energy+=power;
    v->ac_energy+=power-(uint64_t)(sum[0]*sum[0]+sum[1]*sum[1])/frames;
    if (previous && now>previous) {
        // 19.2 MHz clock, 48 kHz stereo. Queue size before reaping includes the playing buffer.
        uint64_t budget=(uint64_t)queued*400;
        if (now-previous>budget+96000) {
            v->gaps++;
            v->late_us+=(now-previous-budget)*10/192;
        }
    }
    v->frames+=frames;
    v->writes++;
    v->last=now;
}
static inline void pilot_publish(PilotMeter *m, const PilotCounts *v) {
    __atomic_add_fetch(&m->seq,1,__ATOMIC_ACQ_REL);
#define PUT(f) __atomic_store_n(&m->counters.f,v->f,__ATOMIC_RELAXED);
    PILOT_FIELDS(PUT)
#undef PUT
    __atomic_add_fetch(&m->seq,1,__ATOMIC_RELEASE);
}
static inline bool pilot_read(PilotMeter *m, PilotCounts *v) {
    uint64_t seq=__atomic_load_n(&m->seq,__ATOMIC_ACQUIRE);
    if (seq&1) return false;
#define GET(f) v->f=__atomic_load_n(&m->counters.f,__ATOMIC_RELAXED);
    PILOT_FIELDS(GET)
#undef GET
    __atomic_thread_fence(__ATOMIC_ACQUIRE);
    return seq==__atomic_load_n(&m->seq,__ATOMIC_RELAXED);
}
#undef PILOT_FIELDS
