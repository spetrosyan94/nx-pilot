#include <assert.h>
#include "../integrations/o2nx/pilot_meter.h"
int main(void) {
    PilotMeter m={0};
    PilotCounts v={0},snapshot;
    int16_t pcm[]={-32768,32767,0,1};
    pilot_sample(&v,pcm,2,1000,0,0);
    assert(v.energy==2147418114ULL && v.clips==2 && !v.gaps);
    pilot_sample(&v,pcm,2,1000+192000,1000,240);
    assert(v.gaps==0);
    pilot_sample(&v,pcm,2,193000+384000,193000,480);
    assert(v.gaps==1 && v.late_us==10000);
    pilot_publish(&m,&v);
    assert(pilot_read(&m,&snapshot) && snapshot.writes==3 && snapshot.frames==6);
    m.seq++;
    assert(!pilot_read(&m,&snapshot));
}
