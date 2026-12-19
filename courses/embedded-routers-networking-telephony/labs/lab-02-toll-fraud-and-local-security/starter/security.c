#include "security.h"

#include <ctype.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

enum dial_kind dial_classify(const char *num) {
    (void)num;
    /* TODO:
     * 1. Reject NULL or empty strings.
     * 2. Return DIAL_EMERGENCY for exact "112" or "119".
     * 3. Return DIAL_LOCAL for exact 10-digit numbers matching '0', '1'-'9', and 8 digits.
     * 4. Reject everything else (international 00/+ prefixes, letters, semicolons, etc.).
     */
    return DIAL_REFUSED;
}

int ct_memeq(const uint8_t *a, const uint8_t *b, size_t n) {
    (void)a;
    (void)b;
    (void)n;
    /* TODO: Compare all n bytes in constant time using volatile uint8_t diff. */
    return 0;
}

int safe_flag_exists(const char *path) {
    (void)path;
    /* TODO: Use lstat(path, &st) and return 1 only if S_ISREG(st.st_mode) && st.st_uid == geteuid(). */
    return 0;
}

void mask_digits(const char *in, char *out, size_t cap) {
    if (!out || cap == 0) return;
    if (!in) { out[0] = '\0'; return; }
    /* TODO: Copy in -> out (respecting cap-1 + NUL), replacing any contiguous run of >= 7 digits
     * with '*' except for the last 3 digits of that run.
     */
    out[0] = '\0';
}
