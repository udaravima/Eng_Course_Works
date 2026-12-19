#include "audio_lab.h"

#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

int sim_stop_pcm(struct sblock_sim *s) {
    if (s->s510_free <= 0) { s->last_err = -61; return -61; }
    s->s510_free--;
    s->pcm_running = false;
    s->s512_free = 4;
    return 0;
}

int sim_mixer_zero(struct sblock_sim *s, int ctl_id) {
    (void)ctl_id;
    if (s->pcm_running) {
        s->s512_free = 0;
        s->last_err = -62;
        return -62;
    }
    if (s->s510_free <= 0) {
        s->last_err = -61;
        return -61;
    }
    s->s510_free--;
    s->mixer_resets++;
    return 0;
}

void sim_pace_10ms(struct sblock_sim *s) {
    if (s->s510_free < 4) s->s510_free++;
}

static void gen_tone(int16_t out[DTMF_N], double f1, double a1, double f2, double a2) {
    for (int i = 0; i < DTMF_N; i++) {
        double v = a1 * sin(2.0 * M_PI * f1 * i / 8000.0)
                 + a2 * sin(2.0 * M_PI * f2 * i / 8000.0);
        out[i] = (int16_t)v;
    }
}

int main(void) {
    uint8_t wire[3 + 320];
    wire[0] = 0x10;
    wire[1] = 0x01;
    wire[2] = 0x40;
    int16_t src[160];
    for (int i = 0; i < 160; i++) src[i] = (int16_t)(i * 17 - 1000);
    memcpy(wire + 3, src, sizeof src);

    int16_t dst[160];
    int got = asock_parse_audio(wire, sizeof wire, dst, 160);
    assert(got == 160);
    assert(memcmp(src, dst, sizeof src) == 0);

    struct pcm_ring r;
    memset(&r, 0, sizeof r);
    for (int k = 0; k < 10; k++) {
        ring_push(&r, src, 160);
    }
    assert(r.count <= AUDIO_QHIGH);
    assert(r.drops > 0);

    int16_t blk[DTMF_N];
    gen_tone(blk, 770.0, 9000.0, 1336.0, 3800.0);
    assert(dtmf_detect_block(blk) == '5');

    gen_tone(blk, 852.0, 7000.0, 1477.0, 7000.0);
    assert(dtmf_detect_block(blk) == '9');

    gen_tone(blk, 425.0, 9000.0, 0.0, 0.0);
    assert(dtmf_detect_block(blk) == 0);

    struct sblock_sim sim = { .s510_free = 4, .s512_free = 2, .pcm_running = true };
    int rc = teardown_modem_audio(&sim);
    assert(rc == 0);
    assert(!sim.pcm_running);
    assert(sim.mixer_resets == 5);
    assert(sim.s512_free == 4);

    puts("Lab 04 passed: AudioSocket TLV, bounded ring buffer, Goertzel AMR DTMF, sblock teardown OK");
    return 0;
}
