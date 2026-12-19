/* Lab 04 Part B Solution: Fixed upstream hi846.c pm_runtime +1 return-value leak. */

#include <errno.h>
#include <stdio.h>

struct hi846_sensor {
    int powered_on;
    int streaming;
    int exposure_reg;
};

static int pm_runtime_get_if_in_use(struct hi846_sensor *s) {
    return s->powered_on ? 1 : 0;
}

static void pm_runtime_put(struct hi846_sensor *s) {
    (void)s;
}

static void hi846_write_reg_16(struct hi846_sensor *s, int val, int *err) {
    if (!s->powered_on) {
        *err = -EIO;
        return;
    }
    s->exposure_reg = val;
}

static int hi846_set_ctrl(struct hi846_sensor *s, int exposure_val) {
    int ret = pm_runtime_get_if_in_use(s);
    if (!ret || ret == -EAGAIN)
        return 0;
    if (ret < 0)
        return ret;

    /* FIX: Normalize +1 active status to 0 before calling error-accumulator writes! */
    ret = 0;

    hi846_write_reg_16(s, exposure_val, &ret);
    pm_runtime_put(s);
    return ret;
}

static int v4l2_ctrl_handler_setup(struct hi846_sensor *s) {
    int ret = hi846_set_ctrl(s, 512);
    if (ret) {
        printf("[v4l2]  __v4l2_ctrl_handler_setup(): aborting on non-zero ret = %+d\n", ret);
        return ret;
    }
    return 0;
}

static int hi846_start_streaming(struct hi846_sensor *s) {
    int ret = v4l2_ctrl_handler_setup(s);
    if (ret) {
        printf("[hi846] hi846_start_streaming(): aborted BEFORE writing REG_MODE_SELECT=1!\n");
        return ret;
    }
    s->streaming = 1;
    printf("[hi846] hi846_start_streaming(): REG_MODE_SELECT=1 written (streaming active)\n");
    return 0;
}

static int hi846_set_stream(struct hi846_sensor *s, int enable) {
    if (enable) {
        s->powered_on = 1;
        int ret = hi846_start_streaming(s);
        if (ret) {
            s->streaming = 0;
            s->powered_on = 0;
        }
        return ret;
    }
    s->streaming = 0;
    s->powered_on = 0;
    return 0;
}

int main(void) {
    struct hi846_sensor sensor = {.powered_on = 0, .streaming = 0, .exposure_reg = 0};

    int ret = hi846_set_stream(&sensor, 1);
    if (ret < 0) {
        printf("[camss] s_stream(1) failed cleanly with %d\n", ret);
        return 1;
    }

    int frames = 0;
    for (int i = 0; i < 5; i++) {
        if (sensor.powered_on && sensor.streaming)
            frames++;
    }

    if (frames < 5) {
        printf("[camss] ERROR: VFE sof timeout (%d frames received)\n", frames);
        return 1;
    }

    printf("[PASS] Lab 04 Part B: hi846 streaming active -> captured %d/5 frames @ 30.0 fps!\n", frames);
    return 0;
}
