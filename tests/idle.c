#include "../scripts/autotest/idle.h"
#include <assert.h>
int main(void) {
    PilotIdle s={0};
    assert(!handoff_chord(0x400) && !handoff_chord(0x800));
    assert(handoff_chord(0xc00) && handoff_chord(0xc01));
    assert(!system_relight(&s,500));
    s.dark=true;
    s.enabled=true;
    s.remote_until=50000;
    assert(!system_relight(&s,49999) && s.dark);
    assert(system_relight(&s,50000));
    assert(!s.dark && idle_decide(&s,69999,true,0,true)==KEEP_PANEL);
    assert(idle_decide(&s,70000,true,0,true)==BLANK_PANEL);
    start_handoff(&s,70001);
    assert(s.local_until==85001);
    s=(PilotIdle){0};
    assert(idle_decide(&s,95000,true,0,true)==KEEP_PANEL);
    assert(idle_decide(&s,114999,true,0,true)==KEEP_PANEL);
    assert(idle_decide(&s,115000,true,0,true)==BLANK_PANEL);
    s.dark=true;
    s.injected=1;
    s.ignore_until=116000;
    assert(idle_decide(&s,115100,true,local_buttons(&s,115100,0,1),false)==KEEP_PANEL);
    assert(idle_decide(&s,115200,true,local_buttons(&s,115200,0,1),true)==BLANK_PANEL);
    assert(!local_wake(&s,115200,false,local_buttons(&s,115200,0,1)));
    assert(local_buttons(&s,115200,0,3)==2);
    assert(local_buttons(&s,115200,1,1)==1);
    assert(local_wake(&s,115300,false,local_buttons(&s,115300,1,1)));
    assert(idle_decide(&s,115300,true,1,false)==WAKE_PANEL);
    assert(s.local_until==130300);
    assert(local_buttons(&s,116001,0,1)==1);
    s.dark=false;
    assert(local_wake(&s,116001,false,1));
    assert(!local_wake(&s,131001,false,1));
    assert(idle_decide(&s,116001,true,1,true)==KEEP_PANEL);
    assert(idle_decide(&s,136000,true,0,true)==KEEP_PANEL);
    assert(idle_decide(&s,136001,true,0,true)==BLANK_PANEL);
    s.dark=true;
    assert(idle_decide(&s,137000,false,0,false)==WAKE_PANEL);
    s.dark=false;
    assert(idle_decide(&s,138000,false,0,false)==KEEP_PANEL);
    assert(idle_decide(&s,200000,true,0,false)==KEEP_PANEL);
    assert(idle_decide(&s,216000,true,0,false)==KEEP_PANEL);
    assert(idle_decide(&s,216100,false,0,false)==KEEP_PANEL);
    assert(local_wake(&s,220000,true,1));
    assert(s.local_until==235000);
}
