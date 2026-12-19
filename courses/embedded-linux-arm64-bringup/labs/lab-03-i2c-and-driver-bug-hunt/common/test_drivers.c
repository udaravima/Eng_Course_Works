#include "sim_kernel.h"

#include <setjmp.h>
#include <signal.h>
#include <stdio.h>
#include <string.h>

/* Simulated hardware registers */
static u16 g_fg_voltage_raw = 0x0440; /* 4.250 V (4250 mV) */
static u16 g_fg_current_raw = 0x8071; /* Negative ~441 mA (-441000 uA) */

int mock_fg_read_word(struct i2c_client *client, u16 reg, u16 *out_val) {
    if (client->bus_error)
        return -EIO;
    if (reg == 0x07) {
        *out_val = g_fg_voltage_raw;
        return 0;
    }
    if (reg == 0x08) {
        *out_val = g_fg_current_raw;
        return 0;
    }
    return -EINVAL;
}

int mock_imagis_read_u32(struct i2c_client *client, u32 reg_addr, u32 *out_val) {
    if (client->bus_error)
        return -EIO;
    /* Real IST3038H silicon behavior:
     * - Plain 0xB00B0108 returns stale header word -> stuck (33, 264)
     * - Burst 0xB80B0108 (BIT(27) set) returns live finger coords (270, 480) */
    if (reg_addr == 0xB00B0108U) {
        *out_val = (33U << 12) | 264U;
        return 0;
    }
    if (reg_addr == (0xB00B0108U | (1U << 27))) {
        *out_val = (270U << 12) | 480U;
        return 0;
    }
    return -EINVAL;
}

/* Catch simulated NULL pointer dereference just like pstore/ramoops */
static sigjmp_buf g_panic_jmp;

static void segv_handler(int sig) {
    (void)sig;
    siglongjmp(g_panic_jmp, 1);
}

int main(void) {
    int failures = 0;

    /* ---------------- Test 1: SM5703 Fuel Gauge ---------------- */
    {
        struct i2c_client fg = {.addr = 0x71, .driver_data = NULL, .bus_error = 0};
        int mv = sm5703_fg_decode_voltage_mv(g_fg_voltage_raw);
        int ua = 0;
        int ret = sm5703_fg_get_property_current_ua(&fg, &ua);

        /* Also verify real I2C bus errors still propagate -EIO */
        struct i2c_client fg_err = {.addr = 0x71, .driver_data = NULL, .bus_error = 1};
        int err_ua = 0;
        int err_ret = sm5703_fg_get_property_current_ua(&fg_err, &err_ua);

        if (mv != 4250) {
            printf("[FAIL] Test 1: voltage decode expected 4250 mV, got %d mV\n", mv);
            failures++;
        } else if (ret != 0) {
            printf("[FAIL] Test 1: power_supply sm5703-battery: driver failed to report 'current_now': %d\n", ret);
            failures++;
        } else if (ua != -441000) {
            printf("[FAIL] Test 1: expected discharging current -441000 uA, got %d uA\n", ua);
            failures++;
        } else if (err_ret != -EIO) {
            printf("[FAIL] Test 1: expected -EIO on bus error, got %d\n", err_ret);
            failures++;
        } else {
            printf("[PASS] Test 1: SM5703 fuel gauge voltage (%d mV) & discharging current (%d uA)\n", mv, ua);
        }
    }

    /* ---------------- Test 2: IST3038H Touchscreen Coords ---------------- */
    {
        struct i2c_client ts_client = {.addr = 0x50, .driver_data = NULL, .bus_error = 0};
        int x = 0, y = 0;
        int ret = imagis_read_touch_coords(&ts_client, &x, &y);
        if (ret != 0 || x != 270 || y != 480) {
            printf("[FAIL] Test 2: evtest BTN_TOUCH fired, but coords stuck at (%d, %d) (expected 270, 480)\n", x, y);
            failures++;
        } else {
            printf("[PASS] Test 2: IST3038H touchscreen burst coordinates (%d, %d)\n", x, y);
        }
    }

    /* ---------------- Test 3: s2idle Suspend NULL Deref ---------------- */
    {
        struct i2c_client ts_client = {.addr = 0x50, .driver_data = NULL, .bus_error = 0};
        struct input_dev idev = {.name = "Imagis capacitive touchscreen", .enabled = 1};
        struct imagis_ts ts;
        memset(&ts, 0, sizeof(ts));

        imagis_probe(&ts_client, &ts, &idev);

        struct sigaction sa;
        memset(&sa, 0, sizeof(sa));
        sa.sa_handler = segv_handler;
        sigaction(SIGSEGV, &sa, NULL);

        if (sigsetjmp(g_panic_jmp, 1) == 0) {
            int sret = imagis_suspend(&ts_client);
            int rret = imagis_resume(&ts_client);
            if (sret == 0 && rret == 0 && idev.enabled == 1) {
                printf("[PASS] Test 3: s2idle suspend & resume without NULL dereference\n");
            } else {
                printf("[FAIL] Test 3: suspend/resume returned (%d, %d), enabled=%d\n", sret, rret, idev.enabled);
                failures++;
            }
        } else {
            printf("[FAIL] Test 3: [ramoops] Unable to handle kernel NULL pointer dereference in imagis_suspend()!\n");
            failures++;
        }
    }

    if (failures == 0) {
        printf("\nALL LAB 03 CHECKPOINTS PASSED!\n");
        return 0;
    }
    printf("\n%d check(s) failed. Inspect starter/drivers.c and re-run.\n", failures);
    return 1;
}
