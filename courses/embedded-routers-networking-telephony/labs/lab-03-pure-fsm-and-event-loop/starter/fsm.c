#include "fsm.h"

#include <ctype.h>
#include <string.h>

static void emit(struct out_list *o, enum act_kind kind, uint64_t seq) {
    if (o->n < OUT_MAX) {
        o->items[o->n].kind = kind;
        o->items[o->n].seq = seq;
        o->n++;
    }
}

void fsm_init(struct call_fsm *f) {
    memset(f, 0, sizeof *f);
    f->st = ST_IDLE;
    f->seq = 1;
}

bool chan_id_ok(const char *id) {
    (void)id;
    /* TODO: Return true iff id is non-NULL, non-empty, length <= 64,
     * and every char is alphanumeric or '.', '_', '-'.
     */
    return false;
}

void fsm_on_ring(struct call_fsm *f, struct out_list *o) {
    (void)f; (void)o;
    /* TODO: If ST_IDLE, move to ST_DIRECT_WAIT_EM, set direct_em_up = false,
     * and emit ONLY ACT_CREATE_EM (do NOT play prompt yet!).
     */
}

void fsm_on_em_stasis_start(struct call_fsm *f, const char *chan_id, struct out_list *o) {
    (void)f; (void)chan_id; (void)o;
    /* TODO: Validate chan_id_ok(chan_id). If ST_DIRECT_WAIT_EM:
     * set direct_em_up = true, move to ST_DIRECT_PROMPT,
     * emit ACT_PLAY_PROMPT and ACT_ARM_TIMER stamped with f->seq.
     */
}

void fsm_on_ext_dialed(struct call_fsm *f, struct out_list *o) {
    (void)f; (void)o;
    /* TODO: If ST_DIRECT_PROMPT, move to ST_RINGING_EXT and emit TWO separate
     * 1-URI playbacks: ACT_PLAY_TRY then ACT_PLAY_RINGBACK.
     */
}

void fsm_on_ext_answered(struct call_fsm *f, struct out_list *o) {
    (void)f; (void)o;
    /* TODO: If ST_RINGING_EXT, cancel BOTH playbacks (ACT_CANCEL_TRY, ACT_CANCEL_RINGBACK)
     * BEFORE emitting ACT_BRIDGE, and move to ST_BRIDGED.
     */
}

void fsm_on_timer(struct call_fsm *f, uint64_t seq, struct out_list *o) {
    (void)f; (void)seq; (void)o;
    /* TODO: Ignore stale timers (seq != f->seq).
     * Otherwise emit ACT_HANGUP, reset to ST_IDLE, clear direct_em_up, and increment f->seq.
     */
    (void)emit;
}
