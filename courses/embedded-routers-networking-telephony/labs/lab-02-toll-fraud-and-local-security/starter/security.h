#ifndef SECURITY_H
#define SECURITY_H

#include <stddef.h>
#include <stdint.h>

enum dial_kind {
    DIAL_REFUSED = 0,
    DIAL_LOCAL = 1,
    DIAL_EMERGENCY = 2
};

enum dial_kind dial_classify(const char *num);
int ct_memeq(const uint8_t *a, const uint8_t *b, size_t n);
int safe_flag_exists(const char *path);
void mask_digits(const char *in, char *out, size_t cap);

#endif
