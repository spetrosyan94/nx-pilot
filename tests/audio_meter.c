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
    assert(snapshot.ac_energy==v.ac_energy && v.ac_energy==3ULL*1073676290);
    PilotCounts c={0};
    int16_t dc[4096];
    for(unsigned i=0;i<2048;i++) { dc[2*i]=-32768; dc[2*i+1]=32767; }
    pilot_sample(&c,dc,0,1,0,0);
    pilot_sample(&c,dc,2049,1,0,0);
    assert(!c.writes);
    pilot_sample(&c,dc,2048,1,0,0);
    assert(c.energy && !c.ac_energy && c.clips==4096);
    int16_t wave[]={1010,-20,990,-20,1010,-20,990,-20};
    pilot_sample(&c,wave,4,2,1,2048);
    assert(c.ac_energy==400 && c.frames==2052);
    int16_t stereo[]={-100,100,100,-100};
    pilot_sample(&c,stereo,2,3,2,4);
    assert(c.ac_energy==40400);
    m.seq++;
    assert(!pilot_read(&m,&snapshot));
}
