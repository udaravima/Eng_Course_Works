#include "audio_lab.h"

#include <math.h>
#include <string.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

int asock_parse_audio(const uint8_t *raw, size_t raw_len, int16_t *out_pcm, size_t max_samples) {
    if (!raw || !out_pcm || raw_len < 3) return -1;
    if (raw[0] != 0x10) return -1;

    uint16_t len = (uint16_t)(((uint16_t)raw[1] << 8) | raw[2]);
    if ((len & 1u) != 0 || 3u + len > raw_len) return -1;

    size_t nsamp = len / 2u;
    if (nsamp > max_samples) return -1;

    memcpy(out_pcm, raw + 3, len);
    return (int)nsamp;
}

void ring_push(struct pcm_ring *r, const int16_t *samples, size_t n) {
    for (size_t i = 0; i < n; i++) {
        if (r->count == AUDIO_QCAP) {
            r->head = (r->head + 1) % AUDIO_QCAP;
            r->count--;
            r->drops++;
        }
        r->buf[(r->head + r->count) % AUDIO_QCAP] = samples[i];
        r->count++;
    }
    if (r->count > AUDIO_QHIGH) {
        size_t trim = r->count - AUDIO_QLOW;
        r->head = (r->head + trim) % AUDIO_QCAP;
        r->count -= trim;
        r->drops += trim;
    }
}

static double goertzel_power(const int16_t samples[DTMF_N], double freq_hz) {
    double c = 2.0 * cos(2.0 * M_PI * freq_hz / 8000.0);
    double q1 = 0.0, q2 = 0.0;
    for (int i = 0; i < DTMF_N; i++) {
        double q0 = c * q1 - q2 + (double)samples[i];
        q2 = q1;
        q1 = q0;
    }
    return q1 * q1 + q2 * q2 - c * q1 * q2;
}

char dtmf_detect_block(const int16_t samples[DTMF_N]) {
    static const double row_f[4] = { 697.0, 770.0, 852.0, 941.0 };
    static const double col_f[4] = { 1209.0, 1336.0, 1477.0, 1633.0 };
    static const char map[4][4] = {
        { '1', '2', '3', 'A' },
        { '4', '5', '6', 'B' },
        { '7', '8', '9', 'C' },
        { '*', '0', '#', 'D' }
    };

    double rp[4], cp[4];
    int ri = 0, ci = 0;
    for (int i = 0; i < 4; i++) {
        rp[i] = goertzel_power(samples, row_f[i]);
        cp[i] = goertzel_power(samples, col_f[i]);
        if (rp[i] > rp[ri]) ri = i;
        if (cp[i] > cp[ci]) ci = i;
    }

    double rmax = rp[ri], cmax = cp[ci];
    if (rmax < 1e7 || cmax < 1e7) return 0;

    /* AMR-safe twist limit: 8.0 (~9 dB) */
    if (rmax > 8.0 * cmax || cmax > 8.0 * rmax) return 0;

    /* Group dominance: 4.0 (6 dB) */
    for (int i = 0; i < 4; i++) {
        if (i != ri && rmax < 4.0 * rp[i]) return 0;
        if (i != ci && cmax < 4.0 * cp[i]) return 0;
    }

    /* Spectral purity: 45% of total block energy */
    double energy = 0.0;
    for (int i = 0; i < DTMF_N; i++) {
        double x = (double)samples[i];
        energy += x * x;
    }
    if (rmax + cmax < 0.45 * (DTMF_N / 2.0) * energy) return 0;

    return map[ri][ci];
}

int teardown_modem_audio(struct sblock_sim *s) {
    /* 1. Stop PCM streams first while mixer routes are still intact */
    int rc = sim_stop_pcm(s);
    if (rc != 0) return rc;
    sim_pace_10ms(s);
    sim_pace_10ms(s);

    /* 2. Reset mixer controls with 10 ms pacing so 4-slot sblock 5-10 never overflows */
    for (int i = 0; i < 5; i++) {
        rc = sim_mixer_zero(s, i);
        if (rc != 0) return rc;
        sim_pace_10ms(s);
    }
    return 0;
}
