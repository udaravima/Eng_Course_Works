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
    if (!id || id[0] == '\0') return false;
    size_t len = strlen(id);
    if (len > 64) return false;
    for (size_t i = 0; i < len; i++) {
        unsigned char c = (unsigned char)id[i];
        if (!isalnum(c) && c != '.' && c != '_' && c != '-') return false;
    }
    return true;
}

void fsm_on_ring(struct call_fsm *f, struct out_list *o) {
    if (f->st != ST_IDLE) return;
    f->st = ST_DIRECT_WAIT_EM;
    f->direct_em_up = false;
    emit(o, ACT_CREATE_EM, f->seq);
}

void fsm_on_em_stasis_start(struct call_fsm *f, const char *chan_id, struct out_list *o) {
    if (!chan_id_ok(chan_id)) return;
    if (f->st != ST_DIRECT_WAIT_EM) return;
    f->direct_em_up = true;
    f->st = ST_DIRECT_PROMPT;
    emit(o, ACT_PLAY_PROMPT, f->seq);
    emit(o, ACT_ARM_TIMER, f->seq);
}

void fsm_on_ext_dialed(struct call_fsm *f, struct out_list *o) {
    if (f->st != ST_DIRECT_PROMPT) return;
    f->st = ST_RINGING_EXT;
    emit(o, ACT_PLAY_TRY, f->seq);
    emit(o, ACT_PLAY_RINGBACK, f->seq);
}

void fsm_on_ext_answered(struct call_fsm *f, struct out_list *o) {
    if (f->st != ST_RINGING_EXT) return;
    emit(o, ACT_CANCEL_TRY, f->seq);
    emit(o, ACT_CANCEL_RINGBACK, f->seq);
    emit(o, ACT_BRIDGE, f->seq);
    f->st = ST_BRIDGED;
}

void fsm_on_timer(struct call_fsm *f, uint64_t seq, struct out_list *o) {
    if (seq != f->seq) return;
    emit(o, ACT_HANGUP, f->seq);
    f->st = ST_IDLE;
    f->direct_em_up = false;
    f->seq++;
}
