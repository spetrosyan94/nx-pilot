#pragma once
#include <switch.h>
#include <switch/services/bsd.h>
#include <netinet/in.h>
#include <stdio.h>
#include <string.h>
#include "pilot_meter.h"

static PilotMeter meter;
static PilotCounts total_audio;
static Thread reporter;
static int pilot_fd=-1;
static struct sockaddr_in target;
static uint64_t stream_id;
static const uint32_t *pilot_frames;
static bool pilot_running;
static void pilot_report(void *unused) {
    (void)unused;
    uint64_t seq=0;
    for (;;) {
        svcSleepThread(500000000);
        PilotCounts v;
        if (!pilot_read(&meter,&v)) continue;
        u64 cpu=0,used=0,limit=0;
        svcGetInfo(&cpu,InfoType_ThreadTickCount,CUR_THREAD_HANDLE,UINT64_MAX);
        svcGetInfo(&used,InfoType_UsedMemorySize,CUR_PROCESS_HANDLE,0);
        svcGetInfo(&limit,InfoType_TotalMemorySize,CUR_PROCESS_HANDLE,0);
        uint64_t msg[]={0x324155504eULL,stream_id,++seq,armGetSystemTick(),v.writes,
            v.frames,v.energy,v.clips,v.gaps,v.late_us,v.drains,v.ticks,v.last,cpu,
            __atomic_load_n(pilot_frames,__ATOMIC_RELAXED),limit>used?limit-used:0,
            v.ac_energy};
        bsdSendTo(pilot_fd,msg,sizeof(msg),MSG_DONTWAIT,(struct sockaddr *)&target,sizeof(target));
    }
}
static bool pilot_file(const char *path,void *buf,size_t n) {
    FILE *f=fopen(path,"rb");
    if (!f) return false;
    bool ok=fread(buf,1,n,f)==n && fgetc(f)==EOF && !ferror(f);
    fclose(f);
    return ok;
}
void pilot_audio_start(const uint32_t *frames) {
    char flag[11];
    unsigned char cfg[16];
    if (!pilot_file("sdmc:/config/nx-pilot-audio.flag",flag,sizeof(flag)) ||
        memcmp(flag,"NX Pilot 1\n",11) ||
        !pilot_file("sdmc:/config/nx-pilot-audio.bin",cfg,sizeof(cfg)) ||
        memcmp(cfg,"NPA1",4)) return;
    if (!(cfg[4]==10 || (cfg[4]==172 && cfg[5]>=16 && cfg[5]<=31) ||
          (cfg[4]==192 && cfg[5]==168)) || cfg[7]==255 || !cfg[7]) return;
    memcpy(&stream_id,cfg+8,8);
    if (!stream_id) return;
    target.sin_family=AF_INET;
    target.sin_port=__builtin_bswap16(6217);
    memcpy(&target.sin_addr,cfg+4,4);
    pilot_frames=frames;
    BsdInitConfig b={.version=1,.tcp_tx_buf_size=4096,.tcp_rx_buf_size=4096,
        .udp_tx_buf_size=4096,.udp_rx_buf_size=4096,.sb_efficiency=2};
    Result rc=bsdInitialize(&b,1,BsdServiceType_User);
    if (rc) { O2N_INFO("Pilot audio: bsd rc %x",rc); return; }
    pilot_fd=bsdSocket(AF_INET,SOCK_DGRAM,IPPROTO_UDP);
    if (pilot_fd<0) { bsdExit(); O2N_INFO("Pilot audio: UDP unavailable"); return; }
    rc=threadCreate(&reporter,pilot_report,NULL,NULL,0x4000,0x30,-2);
    if (!rc) {
        rc=threadStart(&reporter);
        if (rc) threadClose(&reporter);
    }
    if (rc) { bsdClose(pilot_fd); bsdExit(); O2N_INFO("Pilot audio: thread rc %x",rc); return; }
    o2n_gate_note_own_thread("audio metrics",reporter.handle);
    __atomic_store_n(&pilot_running,true,__ATOMIC_RELEASE);
    O2N_INFO("Pilot audio: 2 Hz metrics enabled");
}
