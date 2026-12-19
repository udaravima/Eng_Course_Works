#ifndef FSM_H
#define FSM_H

#include <stdbool.h>
#include <stdint.h>

enum call_state {
    ST_IDLE = 0,
    ST_DIRECT_WAIT_EM,
    ST_DIRECT_PROMPT,
    ST_RINGING_EXT,
    ST_BRIDGED
};

enum act_kind {
    ACT_CREATE_EM = 1,
    ACT_PLAY_PROMPT,
    ACT_ARM_TIMER,
    ACT_PLAY_TRY,
    ACT_PLAY_RINGBACK,
    ACT_CANCEL_TRY,
    ACT_CANCEL_RINGBACK,
    ACT_BRIDGE,
    ACT_HANGUP
};

struct out_item {
    enum act_kind kind;
    uint64_t seq;
};

#define OUT_MAX 16
struct out_list {
    struct out_item items[OUT_MAX];
    int n;
};

struct call_fsm {
    enum call_state st;
    uint64_t seq;
    bool direct_em_up;
};

void fsm_init(struct call_fsm *f);
bool chan_id_ok(const char *id);
void fsm_on_ring(struct call_fsm *f, struct out_list *o);
void fsm_on_em_stasis_start(struct call_fsm *f, const char *chan_id, struct out_list *o);
void fsm_on_ext_dialed(struct call_fsm *f, struct out_list *o);
void fsm_on_ext_answered(struct call_fsm *f, struct out_list *o);
void fsm_on_timer(struct call_fsm *f, uint64_t seq, struct out_list *o);

#endif
