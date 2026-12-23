#include <assert.h>
#include <stdint.h>
#include <stddef.h>
typedef uint32_t Result;
typedef uint64_t u64;
typedef uint8_t u8;
enum { ViLayerStack_Default = 0 };
static unsigned calls, exits, failures;
static Result init, error;
static u64 length;
static Result capsscInitialize(void) { return init; }
static void capsscExit(void) { ++exits; }
static Result capsscCaptureJpegScreenShot(u64 *n, u8 *buf, size_t size, int stack, int64_t ns) {
    const int64_t expected[] = {200000000,500000000,1000000000};
    assert(calls < 3 && ns == expected[calls] && !*n && buf && size == 8 && !stack);
    *n = length;
    return ++calls <= failures ? error : 0;
}
#include "../scripts/autotest/capture.h"
static void check(Result want, unsigned attempts, unsigned stage) {
    u8 buf[8];
    u64 n = 99;
    CaptureFailure f;
    calls = exits = 0;
    assert(capture_frame(buf,sizeof(buf),&n,&f) == want);
    assert(calls == attempts && exits == !init && f.attempts == attempts);
    assert(n == (want ? 0 : length) && f.stage == stage);
    const unsigned ms[] = {0,200,500,1000};
    assert(f.timeout_ms == ms[attempts]);
}
int main(void) {
    error = init = 0xdcce;
    check(init,0,CAP_INIT);
    init = 0;
    length = 8;
    for (failures = 0; failures < 3; ++failures) check(0,failures+1,CAP_JPEG);
    check(error,3,CAP_JPEG);
    error = 7;
    check(error,1,CAP_JPEG);
    failures = 0;
    length = 0;
    check(1,1,CAP_SIZE);
    length = 9;
    check(1,1,CAP_SIZE);
}
