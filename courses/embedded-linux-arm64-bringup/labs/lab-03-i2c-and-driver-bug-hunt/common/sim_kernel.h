#ifndef SIM_KERNEL_H
#define SIM_KERNEL_H

#include <errno.h>
#include <stdint.h>

typedef uint16_t u16;
typedef uint32_t u32;

struct input_dev {
    const char *name;
    int enabled;
    int last_x;
    int last_y;
};

struct i2c_client {
    u16 addr;
    void *driver_data;
    int bus_error;
};

static inline void i2c_set_clientdata(struct i2c_client *client, void *data) {
    client->driver_data = data;
}

static inline void *i2c_get_clientdata(const struct i2c_client *client) {
    return client->driver_data;
}

/* Mock hardware register read helpers implemented in test_drivers.c */
int mock_fg_read_word(struct i2c_client *client, u16 reg, u16 *out_val);
int mock_imagis_read_u32(struct i2c_client *client, u32 reg_addr, u32 *out_val);

/* Driver entry points under test (implemented in drivers.c) */
int sm5703_fg_decode_voltage_mv(u16 raw);
int sm5703_fg_get_property_current_ua(struct i2c_client *client, int *val);

struct imagis_ts {
    struct i2c_client *client;
    int irq_enabled;
    struct input_dev *input_dev;
};

int imagis_probe(struct i2c_client *client, struct imagis_ts *ts, struct input_dev *idev);
int imagis_read_touch_coords(struct i2c_client *client, int *x, int *y);
int imagis_suspend(struct i2c_client *client);
int imagis_resume(struct i2c_client *client);

#endif /* SIM_KERNEL_H */
