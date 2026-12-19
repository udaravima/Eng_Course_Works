#include "sim_kernel.h"

/* ============================================================================
 * PART 1: SM5703 Battery Fuel Gauge (Fixed: Separate status & output pointer)
 * ============================================================================ */

#define SM5703_FG_REG_VOLTAGE 0x07
#define SM5703_FG_REG_CURRENT 0x08

int sm5703_fg_decode_voltage_mv(u16 raw) {
    int integer_v = (raw & 0x0700) >> 8;
    int frac = raw & 0x00ff;
    return integer_v * 1000 + (frac * 1000) / 256;
}

static int sm5703_fg_get_current_ua(struct i2c_client *client, int *out_ua) {
    u16 raw = 0;
    int ret = mock_fg_read_word(client, SM5703_FG_REG_CURRENT, &raw);
    if (ret < 0)
        return ret;

    int is_neg = (raw & 0x8000) != 0;
    int integer_a = (raw & 0x0700) >> 8;
    int frac = raw & 0x00ff;
    int ma = integer_a * 1000 + (frac * 1000) / 256;
    int ua = ma * 1000;
    *out_ua = is_neg ? -ua : ua;
    return 0;
}

int sm5703_fg_get_property_current_ua(struct i2c_client *client, int *val) {
    return sm5703_fg_get_current_ua(client, val);
}

/* ============================================================================
 * PART 2 & 3: Imagis IST3038H Touchscreen (Fixed BIT(27) & i2c_set_clientdata)
 * ============================================================================ */

#define IST3038C_REG_TOUCH_COORD 0xB00B0108U
#define IST3038H_BURST_ACCESS    (1U << 27)

int imagis_read_touch_coords(struct i2c_client *client, int *x, int *y) {
    u32 raw = 0;
    int ret = mock_imagis_read_u32(
        client, IST3038C_REG_TOUCH_COORD | IST3038H_BURST_ACCESS, &raw);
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
    i2c_set_clientdata(client, ts);
    return 0;
}

int imagis_suspend(struct i2c_client *client) {
    struct imagis_ts *ts = i2c_get_clientdata(client);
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
