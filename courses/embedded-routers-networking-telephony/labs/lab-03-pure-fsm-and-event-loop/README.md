# Lab 03: Pure-Core Call State Machine & Sanitizer Harness

> **Linked Modules:** [Module 04: Event Loops & Pure State Machines](../../modules/04-event-loops-and-pure-state-machines/lesson.md) & [Module 06: Asterisk ARI & Telephony](../../modules/06-telephony-ari-audiosocket-and-dtmf/lesson.md)
> **Estimated Time:** 75–90 minutes
> **Tools:** GCC/Clang with ASan + UBSan, `make`

## Goal
Build and sanitizer-test a **Pure Functional Core** call state machine (`fsm.c`) with zero sockets or syscalls, reproducing three real production invariants:
1. **`StasisStart` Lifecycle Readiness Gate:** Do not play the extension prompt when `RING` arrives—wait until `EV_EM_STASIS_START` confirms the external media channel entered Stasis.
2. **Split Single-URI Playback Cancellation:** When dialing an extension (like instant-answer `811`), emit two separate playbacks (`PLAY_TRY` + `PLAY_RINGBACK`) and cancel **both** before bridging (`ACT_BRIDGE`) when the extension answers.
3. **Monotonic `seq` Fencing & `chan_id` Safety:** Ignore timers carrying an old `seq != t->seq`, and reject malformed channel IDs containing characters outside `[A-Za-z0-9._-]`.

---

## Step-by-Step Instructions

1. Run `make -C starter test` to see the initial test failure.
2. Open `starter/fsm.c` and implement:
   - `chan_id_ok(const char *id)`
   - `fsm_on_ring(struct call_fsm *f, struct out_list *o)`
   - `fsm_on_em_stasis_start(struct call_fsm *f, const char *chan_id, struct out_list *o)`
   - `fsm_on_ext_dialed(struct call_fsm *f, struct out_list *o)`
   - `fsm_on_ext_answered(struct call_fsm *f, struct out_list *o)`
   - `fsm_on_timer(struct call_fsm *f, uint64_t seq, struct out_list *o)`
3. Run `make -C starter test` until all assertions pass under ASan + UBSan.

### Observable Checkpoint
```text
Lab 03 passed: StasisStart gate, split playback cancel, seq fencing, chan_id validation OK
```

### Common Failure Messages
- `Assertion 'o.items[0].kind == ACT_CANCEL_TRY' failed`: Make sure `fsm_on_ext_answered()` cancels **both** `ACT_CANCEL_TRY` and `ACT_CANCEL_RINGBACK` *before* emitting `ACT_BRIDGE`.
- `Stale timer tore down active call`: Check `if (seq != f->seq) return;` at the top of `fsm_on_timer()`.

---

## Tinker & Explore
1. Add a new event `fsm_on_em_destroyed()` that aborts a direct-dial call cleanly if the `externalMedia` channel dies mid-prompt (and increments `f->seq`).
2. Add a test that tries to inject `../bridges/mt1-br` as a `chan_id` and confirms `chan_id_ok()` rejects it.
3. Trace what happens in `test_lab03.c` if `fsm_on_ext_answered()` arrives 1 ms after `fsm_on_ext_dialed()` (simulating an instant-answer service like extension `811`).
