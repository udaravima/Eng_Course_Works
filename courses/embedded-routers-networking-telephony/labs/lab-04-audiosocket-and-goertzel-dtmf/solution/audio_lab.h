#ifndef AUDIO_LAB_H
#define AUDIO_LAB_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define AUDIO_QCAP  8000
#define AUDIO_QHIGH 1280  /* 160 ms at 8 kHz */
#define AUDIO_QLOW  640   /*  80 ms at 8 kHz */
#define DTMF_N      102   /* 12.75 ms at 8 kHz */

struct pcm_ring {
    int16_t buf[AUDIO_QCAP];
    size_t head;
    size_t count;
    size_t drops;
};

struct sblock_sim {
    int s510_free;
    int s512_free;
    bool pcm_running;
    int mixer_resets;
    int last_err;
};

int asock_parse_audio(const uint8_t *raw, size_t raw_len, int16_t *out_pcm, size_t max_samples);
void ring_push(struct pcm_ring *r, const int16_t *samples, size_t n);
char dtmf_detect_block(const int16_t samples[DTMF_N]);

int sim_stop_pcm(struct sblock_sim *s);
int sim_mixer_zero(struct sblock_sim *s, int ctl_id);
void sim_pace_10ms(struct sblock_sim *s);
int teardown_modem_audio(struct sblock_sim *s);

#endif
