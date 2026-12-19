#include "sim_kernel.h"

/* ============================================================================
 * PART 1: SM5703 Battery Fuel Gauge (Fixed-point 3.8 & Signed Return-Value Bug)
 * ============================================================================ */

#define SM5703_FG_REG_VOLTAGE 0x07
#define SM5703_FG_REG_CURRENT 0x08

int sm5703_fg_decode_voltage_mv(u16 raw) {
    /* 3.8 unsigned fixed-point Volts -> millivolts */
    int integer_v = (raw & 0x0700) >> 8;
    int frac = raw & 0x00ff;
    return integer_v * 1000 + (frac * 1000) / 256;
}

/* BUG #1: This helper mixes negative -errno codes with negative discharging current!
 * Refactor this helper to take an explicit output pointer `int *out_ua` and return
 * 0 on success or -errno on I2C failure. */
static int sm5703_fg_get_current_ua_buggy(struct i2c_client *client) {
    u16 raw = 0;
    int ret = mock_fg_read_word(client, SM5703_FG_REG_CURRENT, &raw);
    if (ret < 0)
        return ret;

    int is_neg = (raw & 0x8000) != 0;
    int integer_a = (raw & 0x0700) >> 8;
    int frac = raw & 0x00ff;
    int ma = integer_a * 1000 + (frac * 1000) / 256;
    int ua = ma * 1000;
    return is_neg ? -ua : ua;
}

int sm5703_fg_get_property_current_ua(struct i2c_client *client, int *val) {
    int ret = sm5703_fg_get_current_ua_buggy(client);
    if (ret < 0)
        return ret; /* BUG #1 triggers here when discharging (-441000 uA)! */
    *val = ret;
    return 0;
}

/* ============================================================================
 * PART 2 & 3: Imagis IST3038H Touchscreen (Missing BIT(27) + Missing clientdata)
 * ============================================================================ */

#define IST3038C_REG_TOUCH_COORD 0xB00B0108U
#define IST3038H_BURST_ACCESS    (1U << 27)

int imagis_read_touch_coords(struct i2c_client *client, int *x, int *y) {
    u32 raw = 0;
    /* BUG #2: IST3038H requires IST3038H_BURST_ACCESS OR'd onto the register! */
    int ret = mock_imagis_read_u32(client, IST3038C_REG_TOUCH_COORD, &raw);
    if (ret < 0)
        return ret;

    *x = (int)((raw >> 12) & 0xFFFU);
    *y = (int)(raw & 0xFFFU);
    return 0;
}

int imagis_probe(struct i2c_client *client, struct imagis_ts *ts, struct input_dev *idev) {
    ts->client = client;
    ts->input_dev = idev;
    ts->irq_enabled = 1;
    /* BUG #3: Forgot to store `ts` on `client` via i2c_set_clientdata()! */
    return 0;
}

int imagis_suspend(struct i2c_client *client) {
    struct imagis_ts *ts = i2c_get_clientdata(client);
    /* Dereferences ts->input_dev -> NULL pointer crash when clientdata wasn't set! */
    ts->input_dev->enabled = 0;
    ts->irq_enabled = 0;
    return 0;
}

int imagis_resume(struct i2c_client *client) {
    struct imagis_ts *ts = i2c_get_clientdata(client);
    ts->input_dev->enabled = 1;
    ts->irq_enabled = 1;
    return 0;
}
