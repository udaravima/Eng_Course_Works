#include "fsm.h"

#include <assert.h>
#include <stdio.h>
#include <string.h>

int main(void) {
    struct call_fsm f;
    struct out_list o;

    assert(chan_id_ok("mt1-em") == true);
    assert(chan_id_ok("173456.42_a") == true);
    assert(chan_id_ok("../bridges/mt1") == false);
    assert(chan_id_ok("mt1?x=1") == false);
    assert(chan_id_ok("") == false);
    assert(chan_id_ok(NULL) == false);

    fsm_init(&f);
    memset(&o, 0, sizeof o);
    fsm_on_ring(&f, &o);
    assert(f.st == ST_DIRECT_WAIT_EM);
    assert(o.n == 1 && o.items[0].kind == ACT_CREATE_EM);

    memset(&o, 0, sizeof o);
    fsm_on_em_stasis_start(&f, "mt1-em", &o);
    assert(f.st == ST_DIRECT_PROMPT && f.direct_em_up == true);
    assert(o.n == 2);
    assert(o.items[0].kind == ACT_PLAY_PROMPT && o.items[0].seq == 1);
    assert(o.items[1].kind == ACT_ARM_TIMER && o.items[1].seq == 1);

    memset(&o, 0, sizeof o);
    fsm_on_ext_dialed(&f, &o);
    assert(f.st == ST_RINGING_EXT);
    assert(o.n == 2);
    assert(o.items[0].kind == ACT_PLAY_TRY);
    assert(o.items[1].kind == ACT_PLAY_RINGBACK);

    memset(&o, 0, sizeof o);
    fsm_on_ext_answered(&f, &o);
    assert(f.st == ST_BRIDGED);
    assert(o.n == 3);
    assert(o.items[0].kind == ACT_CANCEL_TRY);
    assert(o.items[1].kind == ACT_CANCEL_RINGBACK);
    assert(o.items[2].kind == ACT_BRIDGE);

    memset(&o, 0, sizeof o);
    fsm_on_timer(&f, 999, &o);
    assert(f.st == ST_BRIDGED && o.n == 0);

    memset(&o, 0, sizeof o);
    fsm_on_timer(&f, 1, &o);
    assert(f.st == ST_IDLE && f.seq == 2);
    assert(o.n == 1 && o.items[0].kind == ACT_HANGUP);

    memset(&o, 0, sizeof o);
    fsm_on_ring(&f, &o);
    assert(f.st == ST_DIRECT_WAIT_EM && f.seq == 2);
    memset(&o, 0, sizeof o);
    fsm_on_timer(&f, 1, &o);
    assert(f.st == ST_DIRECT_WAIT_EM && o.n == 0);

    puts("Lab 03 passed: StasisStart gate, split playback cancel, seq fencing, chan_id validation OK");
    return 0;
}
