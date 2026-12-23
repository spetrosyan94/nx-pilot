// SPDX-License-Identifier: GPL-3.0-only
// Controller and JPEG capture via libnx. No file or process memory commands.
#include <switch.h>
#include <mbedtls/gcm.h>
#include <mbedtls/md.h>
#include <sys/socket.h>
#include <arpa/inet.h>
#include <unistd.h>
#include <errno.h>
#include <string.h>
#include <sys/time.h>
#include "pair.h"
#include "version.h"
#include "idle.h"
#include "capture.h"
static const char pilot_version[] __attribute__((used,retain)) = "NX Pilot " PILOT_VERSION;

u32 __nx_applet_type = AppletType_None;
void __libnx_initheap(void) {
    static u8 heap[0x100000];
    extern void *fake_heap_start, *fake_heap_end;
    fake_heap_start = heap;
    fake_heap_end = heap + sizeof(heap);
}

void __appInit(void) {
    // A distribution template must never open a socket before personalization.
    const volatile unsigned char *slot = pair;
    unsigned i = 0;
    while (i < sizeof(pair) && slot[i] == i) ++i;
    if (i == sizeof(pair)) svcExitProcess();
    svcSleepThread(1500000000ULL);
    if (R_FAILED(smInitialize())) svcExitProcess();
    if (R_FAILED(setsysInitialize())) svcExitProcess();
    SetSysFirmwareVersion fw;
    if (R_FAILED(setsysGetFirmwareVersion(&fw))) svcExitProcess();
    hosversionSet(MAKEHOSVERSION(fw.major, fw.minor, fw.micro));
    setsysExit();
    if (R_FAILED(csrngInitialize()) ||
        R_FAILED(pmdmntInitialize()) || R_FAILED(pminfoInitialize())) svcExitProcess();
}
// No persistent brightness changes. Only restore a panel switched off by this lease.
static bool panel_owned;
static u64 panel_tick;
// A local preference only. No path or file content comes from the network.
static PilotIdle idle;
static bool fs_ready, hid_ready, preference;
static u64 next_flag, next_panel;
static PadState pads;
static bool release_requested, pressing;
static void detach(void);
static bool start_hid(void) {
    if (!hid_ready && R_SUCCEEDED(hidInitialize())) {
        padInitializeAny(&pads);
        hid_ready=true;
    }
    return hid_ready;
}
static u64 millis(void) { return armTicksToNs(armGetSystemTick())/1000000ULL; }

static bool read_idle_flag(void) {
    static const char marker[] = "NX Pilot 1\n";
    if (!fs_ready) fs_ready = R_SUCCEEDED(fsInitialize());
    FsFileSystem sd;
    if (!fs_ready || R_FAILED(fsOpenSdCardFileSystem(&sd))) return false;
    FsFile file;
    bool ok=false;
    if (R_SUCCEEDED(fsFsOpenFile(&sd,"/config/nx-pilot-screen-off.flag",FsOpenMode_Read,&file))) {
        char data[sizeof(marker)];
        u64 count=0;
        ok=R_SUCCEEDED(fsFileRead(&file,0,data,sizeof(data),0,&count)) &&
           count==sizeof(marker)-1 && !memcmp(data,marker,sizeof(marker)-1);
        fsFileClose(&file);
    }
    fsFsClose(&sd);
    return ok;
}

static void idle_poll(void) {
    u64 now=millis();
    if (!pressing && now>=next_flag) {
        next_flag=now+2000;
        preference=read_idle_flag();
        if (preference) start_hid();
    }
    if (!panel_owned && !preference && !idle.dark && !idle.enabled && now>=idle.local_until) return;
    u64 mixed=0, physical=0;
    if (hid_ready) {
        padUpdate(&pads);
        mixed=padGetButtons(&pads);
        for (int i=0;i<=8;i++) {
            HidNpadIdType id=i==8 ? HidNpadIdType_Handheld : HidNpadIdType_No1+i;
            u32 style=hidGetNpadStyleSet(id);
            HidNpadCommonState st;
            size_t got=0;
            if (id==HidNpadIdType_Handheld)
                got=hidGetNpadStatesHandheld(id,&st,1);
            else if (style & HidNpadStyleTag_NpadJoyDual)
                got=hidGetNpadStatesJoyDual(id,&st,1);
            else if (style & HidNpadStyleTag_NpadJoyLeft)
                got=hidGetNpadStatesJoyLeft(id,&st,1);
            else if (style & HidNpadStyleTag_NpadJoyRight)
                got=hidGetNpadStatesJoyRight(id,&st,1);
            if (got && (st.attributes & HidNpadAttribute_IsConnected)) physical|=st.buttons;
            if (style & (HidNpadStyleTag_NpadSystemExt | HidNpadStyleTag_NpadSystem)) {
                got=(style & HidNpadStyleTag_NpadSystemExt)
                    ? hidGetNpadStatesSystemExt(id,&st,1) : hidGetNpadStatesSystem(id,&st,1);
                if (got && (st.attributes & HidNpadAttribute_IsConnected)) {
                    if (id==HidNpadIdType_Handheld) physical|=st.buttons;
                    else mixed|=st.buttons;
                }
            }
        }
    }
    if (handoff_chord(physical | mixed)) {
        start_handoff(&idle,now);
        release_requested=true;
    }
    u64 buttons=local_buttons(&idle,now,physical,mixed);
    bool takeover=release_requested || local_wake(&idle,now,panel_owned,buttons);
    if (takeover) release_requested=true;
    if (panel_owned && !takeover) return;
    // Avoid an lbl round trip on every HID sample. Probe after system wakes.
    bool check=now>=next_panel || (idle.dark && now<idle.remote_until);
    PanelDecision action=panel_owned ? WAKE_PANEL : idle_decide(&idle,now,preference && hid_ready,buttons,check);
    if (action==KEEP_PANEL || R_FAILED(lblInitialize())) return;
    LblBacklightSwitchStatus state;
    if (action==WAKE_PANEL) {
        if (R_SUCCEEDED(lblSwitchBacklightOn(0))) idle.dark=panel_owned=false;
    } else {
        next_panel=now+500;
        if (R_SUCCEEDED(lblGetBacklightSwitchStatus(&state)) &&
            state==LblBacklightSwitchStatus_Enabled &&
            !system_relight(&idle,now) &&
            R_SUCCEEDED(lblSwitchBacklightOff(0))) idle.dark=true;
    }
    lblExit();
}

static Result panel(u8 action, u32 *status) {
    Result rc=lblInitialize();
    if (R_FAILED(rc)) return rc;
    LblBacklightSwitchStatus state;
    rc=lblGetBacklightSwitchStatus(&state);
    if (R_SUCCEEDED(rc)) {
        *status=(u32)state;
        if ((idle.enabled || idle.dark || panel_owned) && action==2) {
            idle.last_ms=millis();
            if (idle.dark || panel_owned) {
                rc=lblSwitchBacklightOn(0);
                if (R_SUCCEEDED(rc)) idle.dark=panel_owned=false;
            }
        } else if (idle.enabled && action!=0) rc=1;
        else if (action==1 && !panel_owned && state==LblBacklightSwitchStatus_Enabled) {
            if (!start_hid() || millis()<idle.local_until) { lblExit(); return 1; }
            rc=lblSwitchBacklightOff(0);
            if (R_SUCCEEDED(rc)) { panel_owned=true; panel_tick=armGetSystemTick(); }
        } else if (action==3 && panel_owned &&
                   (state==LblBacklightSwitchStatus_Disabled || state==LblBacklightSwitchStatus_Disabling)) {
            panel_tick=armGetSystemTick();
        } else if (action!=0 && action!=2) rc=1;
    }
    lblExit();
    return rc;
}
static void panel_restore(void) {
    u32 ignored;
    if (panel_owned || idle.dark) panel(2,&ignored);
}
void __appExit(void) { panel_restore(); smExit(); }

static HiddbgHdlsHandle device;
static HiddbgHdlsSessionId session;
static u8 work[4096] __attribute__((aligned(4096)));
static bool attached;
// Only HDLS operations run under this lock. Neither network, SD, capture
// nor panel requests can hold up the controller deadline.
static Mutex pad_lock;
static CondVar pad_changed;
static Thread guard_thread;
static u8 guard_stack[0x4000] __attribute__((aligned(4096)));
static u64 deadline_ms;
static Result guard_error;

static bool pad_attached(void) {
    mutexLock(&pad_lock);
    bool active=attached;
    mutexUnlock(&pad_lock);
    return active;
}

static void detach_locked(void) {
    if (!attached) return;
    HiddbgHdlsState neutral={.battery_level=4};
    hiddbgSetHdlsState(device,&neutral);
    hiddbgDetachHdlsVirtualDevice(device);
    hiddbgReleaseHdlsWorkBuffer(session);
    hiddbgExit();
    attached = false;
    deadline_ms=0;
}

static void detach(void) {
    mutexLock(&pad_lock);
    detach_locked();
    condvarWakeOne(&pad_changed);
    mutexUnlock(&pad_lock);
}

static void pad_guard(void *arg) {
    (void)arg;
    mutexLock(&pad_lock);
    for (;;) {
        if (!attached) {
            condvarWait(&pad_changed,&pad_lock);
            continue;
        }
        u64 now=millis();
        if (now>=deadline_ms) detach_locked();
        else condvarWaitTimeout(&pad_changed,&pad_lock,(deadline_ms-now)*1000000ULL);
    }
}

static void start_guard(void) {
    mutexInit(&pad_lock);
    condvarInit(&pad_changed);
    guard_error=threadCreate(&guard_thread,pad_guard,NULL,guard_stack,sizeof(guard_stack),42,3);
    if (R_SUCCEEDED(guard_error)) guard_error=threadStart(&guard_thread);
}

static Result handoff(u32 *status) {
    detach();
    start_handoff(&idle,millis());
    return panel(2,status);
}

static Result attach_locked(void) {
    Result rc;
    if (!attached) {
        if (R_FAILED(rc = hiddbgInitialize())) return rc;
        if (R_FAILED(rc = hiddbgAttachHdlsWorkBuffer(&session, work, sizeof(work)))) {
            hiddbgExit();
            return rc;
        }
        HiddbgHdlsDeviceInfo info = {.deviceType=HidDeviceType_FullKey3,
                                    .npadInterfaceType=HidNpadInterfaceType_Bluetooth};
        if (R_FAILED(rc = hiddbgAttachHdlsVirtualDevice(&device, &info))) {
            hiddbgReleaseHdlsWorkBuffer(session);
            hiddbgExit();
            return rc;
        }
        attached = true;
        svcSleepThread(300000000);
    }
    return 0;
}

static Result input(u8 index, const u8 *packed, u64 title) {
    // Consume the virtual shortcut here, before attaching or sending input.
    if (packed && handoff_chord((u64)packed[2]<<8)) {
        u32 ignored;
        return handoff(&ignored);
    }
    idle_poll();
    if (release_requested || millis()<idle.local_until) return 0x801;
    static const u64 buttons[] = {HidNpadButton_A, HidNpadButton_B, HidNpadButton_Plus,
        HidNpadButton_Minus, HidNpadButton_Left, HidNpadButton_Right,
        HidNpadButton_Up, HidNpadButton_Down, HidNpadButton_X, HidNpadButton_Y,
        HidNpadButton_L, HidNpadButton_R, HidNpadButton_StickL | HidNpadButton_StickR,
        HidNpadButton_Minus | HidNpadButton_A, HidNpadButton_ZL, HidNpadButton_ZR,
        HidNpadButton_StickL, HidNpadButton_StickR, HiddbgNpadButton_Home, HiddbgNpadButton_Capture};
    if (index >= sizeof(buttons)/sizeof(*buttons)) return 1;
    Result rc;
    HiddbgHdlsState state = {.battery_level=4, .buttons=buttons[index]};
    u64 duration = 120000000;
    if (packed) {
        state.buttons = packed[1] | (packed[2]<<8) | ((packed[3]&15)<<16);
        state.analog_stick_l.x = (s8)packed[4] * 258;
        state.analog_stick_l.y = (s8)packed[5] * 258;
        state.analog_stick_r.x = (s8)packed[6] * 258;
        state.analog_stick_r.y = (s8)packed[7] * 258;
        duration = (packed[8] ? packed[8] : 1) * 10000000ULL;
    }
    // DBI can relight the panel on a virtual menu transition. Limit the
    // faster probes to the input and a brief window after its release.
    if (idle.dark) idle.remote_until=millis()+duration/1000000ULL+1000;
    if (R_FAILED(guard_error)) return guard_error;
    mutexLock(&pad_lock);
    rc=attach_locked();
    if (R_SUCCEEDED(rc)) {
        rc=hiddbgSetHdlsState(device,&state);
        if (R_FAILED(rc)) detach_locked();
        else {
            deadline_ms=millis()+duration/1000000ULL+1000;
            condvarWakeOne(&pad_changed);
        }
    }
    mutexUnlock(&pad_lock);
    if (R_FAILED(rc)) return rc;
    pressing=true;
    idle.injected=state.buttons;
    if (!idle.enabled && !panel_owned) { svcSleepThread(duration); duration=0; }
    while (duration) {
        u64 part=duration>40000000ULL ? 40000000ULL : duration;
        svcSleepThread(part);
        duration-=part;
        idle.ignore_until=millis()+100;
        idle_poll();
        if (release_requested) break;
    }
    state = (HiddbgHdlsState){.battery_level=4};
    pressing=false;
    mutexLock(&pad_lock);
    Result off=attached ? hiddbgSetHdlsState(device,&state) : 0x1001;
    if (release_requested || off) detach_locked();
    else deadline_ms=millis()+pad_idle_ms(title);
    condvarWakeOne(&pad_changed);
    mutexUnlock(&pad_lock);
    idle.ignore_until=millis()+100;
    if (release_requested) rc=0x801;
    return rc ? rc : off;
}

static bool transfer(int fd, u8 *p, size_t n, bool output) {
    while (n) {
        ssize_t k = output ? send(fd,p,n,0) : recv(fd,p,n,0);
        if (k <= 0) return false;
        p += k;
        n -= k;
    }
    return true;
}

// One fresh challenge per connection. Distinct keys in each direction.
// Authenticated command = opcode, button, expected application ID (little endian).
static void serve(int fd) {
    // Leave room for the reply header before the page-aligned capture.
    enum { JPEG_LIMIT=0x80000, PAGE_SIZE_PILOT=4096 };
    static u8 reply[PAGE_SIZE_PILOT + JPEG_LIMIT] __attribute__((aligned(PAGE_SIZE_PILOT)));
    static u8 wire[JPEG_LIMIT + 12 + 16];
    u8 *plain=reply+PAGE_SIZE_PILOT-12;
    u8 nonce[12], cmd[10], req[38];
    struct timeval tv = {.tv_sec=3};
    setsockopt(fd,SOL_SOCKET,SO_RCVTIMEO,&tv,sizeof(tv));
    setsockopt(fd,SOL_SOCKET,SO_SNDTIMEO,&tv,sizeof(tv));
    if (R_FAILED(csrngGetRandomBytes(nonce,sizeof(nonce))) ||
        !transfer(fd,nonce,12,true) || !transfer(fd,req,sizeof(req),false)) return;
    mbedtls_gcm_context g;
    mbedtls_gcm_init(&g);
    if (mbedtls_gcm_setkey(&g, MBEDTLS_CIPHER_ID_AES,pair,256) ||
        mbedtls_gcm_auth_decrypt(&g,10,req,12,nonce,12,req+22,16,req+12,cmd)) goto done;
    u64 title=0,pid=0,expected=0,n=0;
    memcpy(&expected,cmd+2,8);
    Result rc = pmdmntGetApplicationProcessId(&pid);
    bool no_application = rc==MAKERESULT(15,1);
    if (!rc) rc = pminfoGetProgramId(&title,pid);
    if (rc) title = 0;
    if (cmd[0]==0) rc=0;
    else if (cmd[0]==1) {
        CaptureFailure failure;
        rc=capture_frame(plain+12,JPEG_LIMIT,&n,&failure);
        if (rc) {
            memcpy(plain+12,&failure,sizeof(failure));
            n=sizeof(failure);
        }
    } else if (cmd[0]==2 && title==expected) {
        rc=input(cmd[1],NULL,title);
    } else if (cmd[0]==3) { detach(); rc=0; }
    else if (cmd[0]==4) {
        u32 battery=UINT32_MAX;
        PsmChargerType charger=(PsmChargerType)UINT32_MAX;
        if (R_SUCCEEDED(psmInitialize())) {
            psmGetBatteryChargePercentage(&battery);
            psmGetChargerType(&charger);
            psmExit();
        }
        u32 stats[]={hosversionGet(),battery,(u32)charger,(u32)pad_attached()};
        memcpy(plain+12,stats,sizeof(stats));
        n=sizeof(stats);
        // Legacy clients expect exactly four words. Version is opt-in.
        if (cmd[1]==1) {
            memcpy(plain+12+n,PILOT_VERSION,sizeof(PILOT_VERSION)-1);
            n+=sizeof(PILOT_VERSION)-1;
        }
        rc=0;
    } else if (cmd[0]==5 && !cmd[9] && !(cmd[3]&0xf0)) {
        rc=input(0,cmd,title);
    } else if (cmd[0]==6 && cmd[1]<=4 && !expected) {
        u32 state=0;
        rc=cmd[1]==4 ? handoff(&state) : panel(cmd[1],&state);
        if (!rc) {
            u32 result[]={state,idle.enabled ? PILOT_IDLE_MS/1000u : (u32)panel_owned};
            memcpy(plain+12,result,sizeof(result));
            n=sizeof(result);
        }
    }
    else if (cmd[0]==7 && !expected && cmd[1]==1) {
        // Fail closed on an application, including a suspended game, or an
        // unknown PM error. Only ProcessNotFound allows a restart.
        if (!no_application || millis()<idle.local_until) rc=1;
        else if (R_SUCCEEDED(rc=spsmInitialize())) {
            detach();
            panel_restore();
            rc=spsmShutdown(true);
            spsmExit();
        }
    } else if (cmd[0]==8 && !expected && cmd[1]==0) {
        u64 tick=millis();
        memcpy(plain+12,&tick,sizeof(tick));
        n=sizeof(tick);
        rc=0;
    } else if (cmd[0]==9 && cmd[1]==1 && !expected) {
        // Return PM failures unchanged unless there is no application.
        if (!rc || no_application) {
            // v1: PID, ticks, idle counter on the current core, total/used per pool.
            // No service sessions, thread migration, heap allocation or input lease.
            u64 sample[12]={no_application ? 0 : pid, armGetSystemTick(),
                            svcGetCurrentProcessorNumber(), 0};
            if (R_FAILED(svcGetInfo(&sample[3],InfoType_IdleTickCount,INVALID_HANDLE,-1)))
                sample[3]=UINT64_MAX;
            for (unsigned pool=0;pool<4;pool++) {
                u64 *pair_bytes=&sample[4+2*pool];
                if (R_FAILED(svcGetSystemInfo(pair_bytes,0,INVALID_HANDLE,pool)) ||
                    R_FAILED(svcGetSystemInfo(pair_bytes+1,1,INVALID_HANDLE,pool)))
                    pair_bytes[0]=pair_bytes[1]=UINT64_MAX;
            }
            memcpy(plain+12,sample,sizeof(sample));
            n=sizeof(sample);
            rc=0;
        }
    } else rc=1;
    memcpy(plain,&rc,4);
    memcpy(plain+4,&title,8);
    if (mbedtls_gcm_setkey(&g,MBEDTLS_CIPHER_ID_AES,pair+32,256) ||
        mbedtls_gcm_crypt_and_tag(&g,MBEDTLS_GCM_ENCRYPT,n+12,nonce,12,req,sizeof(req),
                                  plain,wire,16,wire+n+12)) goto done;
    u32 len=28+n;
    if ((!transfer(fd,(u8 *)&len,4,true) || !transfer(fd,wire,len,true)) &&
        (cmd[0]==2 || cmd[0]==5)) detach();
done:
    mbedtls_gcm_free(&g);
}

/* Discovery carries no commands or console identifiers. One fixed-size
   authenticated reply per valid probe. TCP still authenticates every command. */
static void discovery_reply(int fd) {
    struct sockaddr_in peer = {0};
    socklen_t len = sizeof(peer);
    u8 packet[53], expected[32];
    if (recvfrom(fd,packet,sizeof(packet),0,(struct sockaddr *)&peer,&len)!=52 ||
        len!=sizeof(peer) || peer.sin_family!=AF_INET || memcmp(packet,"NXP?",4)) return;
    const mbedtls_md_info_t *md=mbedtls_md_info_from_type(MBEDTLS_MD_SHA256);
    if (!md || mbedtls_md_hmac(md,pair,sizeof(pair),packet,20,expected)) return;
    unsigned bad=0;
    for (unsigned i=0;i<32;i++) bad |= expected[i]^packet[20+i];
    if (bad) return;
    packet[3]='!';
    if (!mbedtls_md_hmac(md,pair,sizeof(pair),packet,20,packet+20))
        sendto(fd,packet,52,0,(struct sockaddr *)&peer,len);
}

static int listener(int type) {
    struct sockaddr_in addr = {.sin_family=AF_INET,.sin_port=htons(6215),.sin_addr={.s_addr=INADDR_ANY}};
    int fd=socket(AF_INET,type,0);
    if (fd<0) return -1;
    if (fd>=FD_SETSIZE || bind(fd,(struct sockaddr *)&addr,sizeof(addr)) ||
        (type==SOCK_STREAM && listen(fd,2))) {
        close(fd);
        return -1;
    }
    return fd;
}

int main(void) {
    start_guard();
    int fd=-1, discovery=-1;
    bool sockets=false;
    u64 retry=0;
    for (;;) {
        idle_poll();
        if (release_requested) { detach(); release_requested=false; }
        if (panel_owned && armTicksToNs(armGetSystemTick()-panel_tick)>=20000000000ULL)
            panel_restore();
        if ((fd<0 || discovery<0) && millis()>=retry) {
            retry=millis()+3000;
            if (!sockets) {
                // One client at a time. With the pinned libnx UDP defaults
                // and efficiency 4 this reserves 0xb4000 bytes for BSD.
                SocketInitConfig config=*socketGetDefaultInitConfig();
                config.tcp_tx_buf_max_size=0x10000;
                config.tcp_rx_buf_max_size=0x10000;
                sockets=R_SUCCEEDED(socketInitialize(&config));
            }
            if (sockets && fd<0) fd=listener(SOCK_STREAM);
            if (fd>=0 && discovery<0) discovery=listener(SOCK_DGRAM);
        }
        if (fd<0) {
            svcSleepThread((idle.enabled || panel_owned) ? 40000000ULL : 500000000ULL);
            continue;
        }
        fd_set fds;
        FD_ZERO(&fds);
        FD_SET(fd,&fds);
        if (discovery>=0) FD_SET(discovery,&fds);
        struct timeval timeout={.tv_usec=(idle.enabled || panel_owned || millis()<idle.local_until) ? 40000 : 500000};
        int ready=select((discovery>fd ? discovery : fd)+1,&fds,NULL,NULL,&timeout);
        if (ready<0) {
            if (errno==EINTR) continue;
            close(fd);
            if (discovery>=0) close(discovery);
            fd=discovery=-1;
            retry=millis()+3000;
            continue;
        }
        if (!ready) continue;
        if (discovery>=0 && FD_ISSET(discovery,&fds)) discovery_reply(discovery);
        if (!FD_ISSET(fd,&fds)) continue;
        int client=accept(fd,NULL,NULL);
        if (client>=0) { serve(client); close(client); }
    }
}
