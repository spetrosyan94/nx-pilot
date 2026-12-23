#include <assert.h>
#include <pthread.h>
#include <stdbool.h>
#include <stdint.h>
#include <time.h>

typedef uint64_t u64;
static pthread_mutex_t pad_lock=PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t pad_changed=PTHREAD_COND_INITIALIZER;
#define mutexLock pthread_mutex_lock
#define mutexUnlock pthread_mutex_unlock
#define condvarWait pthread_cond_wait
#define condvarWakeOne pthread_cond_signal
static u64 millis(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC,&t);
    return t.tv_sec*1000ULL+t.tv_nsec/1000000;
}
static void condvarWaitTimeout(pthread_cond_t *cv,pthread_mutex_t *lock,u64 ns) {
    struct timespec t;
    clock_gettime(CLOCK_REALTIME,&t);
    ns+=t.tv_nsec;
    t.tv_sec+=ns/1000000000ULL;
    t.tv_nsec=ns%1000000000ULL;
    pthread_cond_timedwait(cv,lock,&t);
}
static bool attached;
static u64 deadline_ms;
typedef struct { int battery_level, buttons; } HiddbgHdlsState;
static int calls;
#define hiddbgSetHdlsState(d,s) assert((s)->buttons==0 && calls++%4==0)
#define hiddbgDetachHdlsVirtualDevice(d) assert(calls++%4==1)
#define hiddbgReleaseHdlsWorkBuffer(s) assert(calls++%4==2)
#define hiddbgExit() assert(calls++%4==3)
/* guard implementation */
static void *run(void *unused) { pad_guard(unused); return NULL; }
static void arm(u64 ms) {
    mutexLock(&pad_lock);
    deadline_ms=millis()+ms;
    attached=true;
    condvarWakeOne(&pad_changed);
    mutexUnlock(&pad_lock);
}
int main(void) {
    pthread_t worker;
    assert(!pthread_create(&worker,NULL,run,NULL));
    arm(4000);
    arm(40);
    // No main-loop polling or network processing during the wait.
    nanosleep(&(struct timespec){.tv_nsec=250000000},NULL);
    assert(!pad_attached() && calls==4);
    arm(4000);
    detach();
    detach();
    assert(!pad_attached() && calls==8);
}
