#include "security.h"

#include <assert.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

int main(void) {
    /* 1. Toll-fraud classifier */
    assert(dial_classify("0771234567") == DIAL_LOCAL);
    assert(dial_classify("0112345678") == DIAL_LOCAL);
    assert(dial_classify("119") == DIAL_EMERGENCY);
    assert(dial_classify("112") == DIAL_EMERGENCY);
    assert(dial_classify("004412345678") == DIAL_REFUSED);
    assert(dial_classify("+94771234567") == DIAL_REFUSED);
    assert(dial_classify("0001234567") == DIAL_REFUSED);
    assert(dial_classify("0771234567;ATD001") == DIAL_REFUSED);
    assert(dial_classify("") == DIAL_REFUSED);
    assert(dial_classify(NULL) == DIAL_REFUSED);

    /* 2. Constant-time comparison */
    const uint8_t tok1[] = "s3cr3t99";
    const uint8_t tok2[] = "s3cr3t99";
    const uint8_t tok3[] = "s3cr3t98";
    assert(ct_memeq(tok1, tok2, 8) == 1);
    assert(ct_memeq(tok1, tok3, 8) == 0);

    /* 3. Symlink-safe flag check */
    const char *reg = "/tmp/ecw_lab02_reg.flag";
    const char *sym = "/tmp/ecw_lab02_sym.flag";
    unlink(reg);
    unlink(sym);
    int fd = open(reg, O_WRONLY | O_CREAT | O_TRUNC | O_NOFOLLOW, 0600);
    assert(fd >= 0);
    close(fd);
    assert(symlink(reg, sym) == 0);

    assert(safe_flag_exists(reg) == 1);
    assert(safe_flag_exists(sym) == 0);
    assert(safe_flag_exists("/tmp/ecw_lab02_nonexistent.flag") == 0);
    unlink(sym);
    unlink(reg);

    /* 4. Digit masking */
    char buf[64];
    mask_digits("DIAL 0771234567 ext 204", buf, sizeof buf);
    assert(strcmp(buf, "DIAL *******567 ext 204") == 0);
    mask_digits("short 123456 ok", buf, sizeof buf);
    assert(strcmp(buf, "short 123456 ok") == 0);

    puts("Lab 02 passed: dial_classify, ct_memeq, safe_flag_exists, mask_digits OK");
    return 0;
}
