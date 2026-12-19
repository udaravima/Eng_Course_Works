/* Lab 04 Part B Starter: Reproducing the Real Upstream Linux hi846.c +1 Leak Bug.
 *
 * Compile & run:
 *   cc -Wall -Wextra -o v4l2_stream_sim v4l2_stream_sim.c && ./v4l2_stream_sim
 */

#include <errno.h>
#include <stdio.h>

struct hi846_sensor {
    int powered_on;
    int streaming;
    int exposure_reg;
};

/* Linux runtime PM helper: returns +1 when device is active and refcount incremented,
 * 0 when suspended, or negative -errno on error. */
static int pm_runtime_get_if_in_use(struct hi846_sensor *s) {
    return s->powered_on ? 1 : 0;
}

static void pm_runtime_put(struct hi846_sensor *s) {
    (void)s;
}

/* Matches hi846_write_reg_16(): only overwrites *err on an I2C failure! */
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

    /* BUG: When s->powered_on is true, pm_runtime_get_if_in_use() returns +1!
     * Fix this function so negative errors return `ret`, and `ret` is reset to 0
     * before calling hi846_write_reg_16(). */
    printf("[hi846] hi846_set_ctrl(): pm_runtime_get_if_in_use() returned %+d\n", ret);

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
            /* Driver cleans up and powers sensor back OFF on any non-zero ret! */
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

    /* Exact check from drivers/media/platform/qcom/camss/camss-video.c */
    int ret = hi846_set_stream(&sensor, 1);
    if (ret < 0) {
        printf("[camss] s_stream(1) failed cleanly with %d\n", ret);
        return 1;
    }
    if (ret > 0) {
        printf("[camss] v4l2_subdev_call(s_stream, 1) returned %+d (not < 0 -> assuming success!)\n", ret);
    }

    int frames = 0;
    for (int i = 0; i < 5; i++) {
        if (sensor.powered_on && sensor.streaming)
            frames++;
    }

    if (frames < 5) {
        printf("[camss] ERROR: qcom-camss 1b34000.camss: VFE sof timeout (%d frames received)\n", frames);
        printf("[FAIL] Lab 04 Part B: streaming failed! Fix hi846_set_ctrl() and re-run.\n");
        return 1;
    }

    printf("[PASS] Lab 04 Part B: hi846 streaming active -> captured %d/5 frames @ 30.0 fps!\n", frames);
    return 0;
}
