#include "security.h"

#include <ctype.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

enum dial_kind dial_classify(const char *num) {
    if (!num || num[0] == '\0') return DIAL_REFUSED;
    if (strcmp(num, "112") == 0 || strcmp(num, "119") == 0) return DIAL_EMERGENCY;

    size_t len = strlen(num);
    if (len != 10) return DIAL_REFUSED;
    if (num[0] != '0' || num[1] < '1' || num[1] > '9') return DIAL_REFUSED;
    for (size_t i = 2; i < len; i++) {
        if (!isdigit((unsigned char)num[i])) return DIAL_REFUSED;
    }
    return DIAL_LOCAL;
}

int ct_memeq(const uint8_t *a, const uint8_t *b, size_t n) {
    volatile uint8_t diff = 0;
    for (size_t i = 0; i < n; i++) {
        diff |= (uint8_t)(a[i] ^ b[i]);
    }
    return diff == 0;
}

int safe_flag_exists(const char *path) {
    struct stat st;
    if (!path || lstat(path, &st) != 0) return 0;
    return S_ISREG(st.st_mode) && st.st_uid == geteuid();
}

void mask_digits(const char *in, char *out, size_t cap) {
    if (!out || cap == 0) return;
    if (!in) { out[0] = '\0'; return; }

    size_t i = 0, o = 0;
    while (in[i] != '\0' && o + 1 < cap) {
        if (isdigit((unsigned char)in[i])) {
            size_t start = i;
            while (isdigit((unsigned char)in[i])) i++;
            size_t run = i - start;
            for (size_t k = 0; k < run && o + 1 < cap; k++) {
                out[o++] = (run >= 7 && k + 3 < run) ? '*' : in[start + k];
            }
        } else {
            out[o++] = in[i++];
        }
    }
    out[o] = '\0';
}
