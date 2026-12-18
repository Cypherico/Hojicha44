/* nPM1304 on the integrated Hojicha44. See Nordic PS, CHARGER, SAADC and TIMER. */
#define DT_DRV_COMPAT cypherico_hojicha44_pmic

#include <errno.h>
#include <zephyr/device.h>
#include <zephyr/drivers/i2c.h>
#include <zephyr/drivers/sensor.h>
#include <zephyr/kernel.h>
#include <zephyr/sys/util.h>
#include <zephyr/sys/atomic.h>
#include <zephyr/logging/log.h>

LOG_MODULE_REGISTER(hojicha44_pmic, CONFIG_LOG_DEFAULT_LEVEL);

#if IS_ENABLED(CONFIG_ZMK_USB)
#include <zmk/event_manager.h>
#include <zmk/events/usb_conn_state_changed.h>
#include <zmk/usb.h>
#endif

enum {
    MAIN = 0,
    MAIN_ADC_EVENTS = 0x02,
    MAIN_ADC_CLEAR = 0x03,
    MAIN_CHARGE_EVENTS_CLEAR = 0x07,
    VBUS = 0x02,
    CHARGER = 0x03,
    ADC = 0x05,
    TIMER = 0x07,
    CHG_ENABLE = 0x04,
    CHG_DISABLE = 0x05,
    CHG_FEATURE_DISABLE = 0x06,
    CHG_FEATURE_ENABLE = 0x07,
    CHG_STATUS = 0x34,
    CHG_COMPLETE = BIT(1),
    CHG_ACTIVE = BIT(2) | BIT(3) | BIT(4),
    CHG_ERROR = 0x36,
    CHG_ENABLE_BITS = BIT(0) | BIT(1),
    ADC_TRIGGER_VBAT = 0x00,
    ADC_TRIGGER_NTC = 0x01,
    ADC_RESULTS = 0x11,
    ADC_TEMP_AUTO_APPLY = 0x0c,
    VBUS_DETECT = 0x05,
    VBUS_STATUS = 0x07,
};

static const struct i2c_dt_spec bus = I2C_DT_SPEC_INST_GET(0);
static struct k_mutex pmic_lock;
static uint16_t millivolts;
static bool voltage_available;

static int wr(uint8_t bank, uint8_t reg, uint8_t value) {
    const uint8_t message[] = {bank, reg, value};
    return i2c_write_dt(&bus, message, sizeof(message));
}

static int rd(uint8_t bank, uint8_t reg, uint8_t *values, size_t count) {
    const uint8_t address[] = {bank, reg};
    return i2c_write_read_dt(&bus, address, sizeof(address), values, count);
}

static int disable_charging(void) {
    uint8_t state;
    int ret = wr(CHARGER, CHG_DISABLE, CHG_ENABLE_BITS);
    if (ret) {
        return ret;
    }
    ret = rd(CHARGER, CHG_ENABLE, &state, 1);
    return ret ? ret : ((state & CHG_ENABLE_BITS) ? -EIO : 0);
}

static int trigger_adc(uint8_t task, uint8_t ready) {
    uint8_t events;
    int ret = wr(MAIN, MAIN_ADC_CLEAR, ready);
    if (!ret) {
        ret = wr(ADC, task, 1);
    }
    for (int poll = 0; !ret && poll < 10; ++poll) {
        ret = rd(MAIN, MAIN_ADC_EVENTS, &events, 1);
        if (!ret && (events & ready)) {
            return 0;
        }
        k_sleep(K_MSEC(1));
    }
    return ret ? ret : -ETIMEDOUT;
}

static int measure(uint16_t *mv, uint16_t *ntc) {
    int ret = trigger_adc(ADC_TRIGGER_VBAT, BIT(0));
    if (!ret && ntc) {
        ret = trigger_adc(ADC_TRIGGER_NTC, BIT(1));
    }
    if (ret) {
        return ret;
    }
    uint8_t results[5];
    ret = rd(ADC, ADC_RESULTS, results, sizeof(results));
    if (!ret) {
        *mv = ((results[0] << 2) | (results[4] & 3)) * 5000 / 1024;
        if (ntc) {
            *ntc = (results[1] << 2) | ((results[4] >> 2) & 3);
        }
    }
    return ret;
}

static int fetch(const struct device *dev, enum sensor_channel channel) {
    ARG_UNUSED(dev);
    if (channel != SENSOR_CHAN_ALL && channel != SENSOR_CHAN_VOLTAGE &&
        channel != SENSOR_CHAN_GAUGE_STATE_OF_CHARGE) {
        return -ENOTSUP;
    }
    k_mutex_lock(&pmic_lock, K_FOREVER);
    uint8_t source;
    int ret = rd(VBUS, VBUS_STATUS, &source, 1);
    if (!ret) {
        /* With USB attached VBAT alone cannot prove a closed battery path.
         * With USB absent, the host is powered by the battery after settling. */
        ret = (source & BIT(0)) ? -ENODATA : measure(&millivolts, NULL);
    }
    bool valid = !ret && IN_RANGE(millivolts, 2800, 4220);
    voltage_available = valid;
    k_mutex_unlock(&pmic_lock);
    return valid ? 0 : (ret ? ret : -ENODATA);
}

static int get(const struct device *dev, enum sensor_channel channel, struct sensor_value *value) {
    ARG_UNUSED(dev);
    if (channel != SENSOR_CHAN_VOLTAGE) {
        /* The board has no qualified cell-side voltage or coulomb gauge. */
        return -ENOTSUP;
    }
    k_mutex_lock(&pmic_lock, K_FOREVER);
    uint16_t mv = millivolts;
    bool valid = voltage_available;
    k_mutex_unlock(&pmic_lock);
    if (!valid) {
        return -ENODATA;
    }
    /* Diagnostic PMIC-side sample. R11 makes this load dependent. */
    value->val1 = mv / 1000;
    value->val2 = (mv % 1000) * 1000;
    return 0;
}

#define CHARGING_CONFIGURED \
    (IS_ENABLED(CONFIG_HOJICHA44_BENCH_CHARGING) || \
     IS_ENABLED(CONFIG_HOJICHA44_QUALIFIED_CHARGING))

#if CHARGING_CONFIGURED
enum charge_state { INHIBITED, STARTING, ACTIVE, COMPLETE, FAULT };
static enum charge_state charge_state;
static bool watchdog_running;
static atomic_t usb_pause_requested;

#if IS_ENABLED(CONFIG_HOJICHA44_QUALIFIED_CHARGING)
#if !__has_include("qualified_pack.h")
#error "Live-cell charging requires a reviewed firmware/qualified_pack.h"
#endif
#include "qualified_pack.h"
BUILD_ASSERT(HOJICHA44_PACK_PROFILE_REV == 704, "Reviewed pack profile must match PCB v0.7.4");
#else
/* Simulator-only profile. Values correspond to a 10 kΩ, B25/50=3380 NTC. */
#define PACK_CHARGE_MA 46
#define PACK_NOMINAL_VTERM_CODE 4
#define PACK_WARM_VTERM_CODE 4
#define PACK_NTC_COLD 707
#define PACK_NTC_COOL 658
#define PACK_NTC_WARM 373
#define PACK_NTC_HOT 373
#define PACK_ADC_LOW_MV 3030
#define PACK_ADC_HIGH_MV 4190
#endif

/* Limits also reserve 54 mA of the default 100 mA USB input for VSYS. */
BUILD_ASSERT(PACK_CHARGE_MA >= 4 && PACK_CHARGE_MA <= 46, "Unsupported charge current");
BUILD_ASSERT(IN_RANGE(PACK_NOMINAL_VTERM_CODE, 2, 4) &&
             IN_RANGE(PACK_WARM_VTERM_CODE, 2, PACK_NOMINAL_VTERM_CODE),
             "Termination outside the engineering charge ceiling");
BUILD_ASSERT(PACK_NTC_HOT > 0 && PACK_NTC_COLD < 1023 &&
             PACK_NTC_HOT <= PACK_NTC_WARM && PACK_NTC_WARM < PACK_NTC_COOL &&
             PACK_NTC_COOL <= PACK_NTC_COLD, "Invalid NTC limits");
BUILD_ASSERT(PACK_ADC_LOW_MV >= 3030 && PACK_ADC_HIGH_MV <= 4200 &&
             PACK_ADC_LOW_MV < PACK_ADC_HIGH_MV, "Invalid battery detection window");

struct setting {
    uint8_t bank;
    uint8_t reg;
    uint8_t value;
};

static const struct setting limits[] = {
    {ADC, 0x0a, 1}, {ADC, 0x0b, 2}, /* NTC every 128 ms, die every 4 ms */
    {CHARGER, 0x08, PACK_CHARGE_MA * 2},
    {CHARGER, 0x0c, PACK_NOMINAL_VTERM_CODE},
    {CHARGER, 0x0d, PACK_WARM_VTERM_CODE},
    {CHARGER, 0x0e, 0}, {CHARGER, 0x0f, 0},
    {CHARGER, 0x10, PACK_NTC_COLD >> 2}, {CHARGER, 0x11, PACK_NTC_COLD & 3},
    {CHARGER, 0x12, PACK_NTC_COOL >> 2}, {CHARGER, 0x13, PACK_NTC_COOL & 3},
    {CHARGER, 0x14, PACK_NTC_WARM >> 2}, {CHARGER, 0x15, PACK_NTC_WARM & 3},
    {CHARGER, 0x16, PACK_NTC_HOT >> 2}, {CHARGER, 0x17, PACK_NTC_HOT & 3},
    {CHARGER, 0x18, 102}, {CHARGER, 0x19, 2}, /* die stop at 70 °C */
    {CHARGER, 0x1a, 105}, {CHARGER, 0x1b, 2}, /* die resume at 60 °C */
    {CHARGER, 0x50, 0},  /* no override for a deeply depleted pack */
};

static bool source_available(void) {
    uint8_t status, detect;
    const uint8_t invalid = BIT(2) | BIT(3) | BIT(4); /* overvoltage, undervoltage, suspend */
    if (rd(VBUS, VBUS_STATUS, &status, 1) ||
        (status & (BIT(0) | invalid)) != BIT(0) ||
        rd(VBUS, VBUS_DETECT, &detect, 1)) {
        return false;
    }
#if IS_ENABLED(CONFIG_ZMK_USB)
    if (zmk_usb_get_status() == USB_DC_SUSPEND) {
        return false;
    }
    if (zmk_usb_is_hid_ready()) {
        return true;
    }
#endif
    /* Permit the bench mode on an explicitly advertised high-current Type-C
     * source. The PMIC's input limit remains at the default 100 mA. */
    return (detect & (BIT(1) | BIT(3))) != 0;
}

static bool write_limits(void) {
    uint8_t features;
    if (disable_charging() ||
        wr(CHARGER, CHG_FEATURE_ENABLE, BIT(1)) ||
        wr(CHARGER, CHG_FEATURE_DISABLE, BIT(0)) ||
        rd(CHARGER, CHG_FEATURE_DISABLE, &features, 1) ||
        (features & (BIT(0) | BIT(1))) != BIT(0)) {
        return false;
    }
    for (size_t i = 0; i < ARRAY_SIZE(limits); ++i) {
        uint8_t readback;
        const struct setting *s = &limits[i];
        if (wr(s->bank, s->reg, s->value) || rd(s->bank, s->reg, &readback, 1) ||
            readback != s->value) {
            return false;
        }
    }
    return !wr(ADC, ADC_TEMP_AUTO_APPLY, 1);
}

static bool start_watchdog(void) {
    uint8_t status;
    /* WATCHDOGRESET with no NRESETOUT GPIO selected requests a PMIC power cycle. */
    if (wr(TIMER, 0x01, 1) || wr(TIMER, 0x05, 2) ||
        wr(TIMER, 0x08, 0) || wr(TIMER, 0x09, 0) ||
        wr(TIMER, 0x0a, 125) || wr(TIMER, 0x03, 1)) {
        return false;
    }
    k_sleep(K_MSEC(64));
    return !rd(TIMER, 0x06, &status, 1) && (status & BIT(1)) && !wr(TIMER, 0, 1);
}

static void charge_step(struct k_work *work);
K_WORK_DELAYABLE_DEFINE(charge_timer, charge_step);

static void stop_session(enum charge_state next) {
    int ret = disable_charging();
    if (!ret && watchdog_running) {
        ret = wr(TIMER, 0x01, 1);
    }
    if (ret) {
        /* Do not kick a watchdog after a failed disable. A full power cycle
         * under fixture control is required to clear this latched state. */
        LOG_ERR("Charge shutdown failed (%d)", ret);
        charge_state = FAULT;
        return;
    }
    watchdog_running = false;
    charge_state = next;
}

#if IS_ENABLED(CONFIG_ZMK_USB)
static int usb_state(const zmk_event_t *event) {
    ARG_UNUSED(event);
    int status = zmk_usb_get_status();
    if (status == USB_DC_SUSPEND || status == USB_DC_DISCONNECTED) {
        atomic_set(&usb_pause_requested, 1);
        k_work_reschedule(&charge_timer, K_NO_WAIT);
    }
    return 0;
}
ZMK_LISTENER(hojicha_pmic, usb_state);
ZMK_SUBSCRIPTION(hojicha_pmic, zmk_usb_conn_state_changed);
#endif

static void charge_step(struct k_work *work) {
    ARG_UNUSED(work);
    k_mutex_lock(&pmic_lock, K_FOREVER);
    uint16_t cell, thermistor;
    uint8_t error, status, enabled;
    bool interrupted = atomic_set(&usb_pause_requested, 0);
    bool source = source_available();

    if (charge_state == FAULT) {
        stop_session(FAULT);
    } else if (interrupted || !source) {
        /* A fast resume cannot hide a previously queued suspend. */
        stop_session(interrupted && source && charge_state == COMPLETE ? COMPLETE : INHIBITED);
    } else if (charge_state != COMPLETE) {
        bool was_enabled = charge_state == STARTING || charge_state == ACTIVE;
        if (!was_enabled && !write_limits()) {
            stop_session(FAULT);
        } else if (rd(CHARGER, CHG_ERROR, &error, 1) || error ||
                   measure(&cell, &thermistor)) {
            stop_session(FAULT);
        } else if (!IN_RANGE(cell, PACK_ADC_LOW_MV, PACK_ADC_HIGH_MV) ||
                   !IN_RANGE(thermistor, PACK_NTC_HOT, PACK_NTC_COLD)) {
            stop_session(was_enabled ? FAULT : INHIBITED);
        } else if (!was_enabled) {
            if (start_watchdog()) {
                watchdog_running = true;
                if (!atomic_get(&usb_pause_requested) && source_available() &&
                    !wr(CHARGER, CHG_ENABLE, 1) &&
                    !rd(CHARGER, CHG_ENABLE, &enabled, 1) && (enabled & BIT(0)) &&
                    !wr(MAIN, MAIN_CHARGE_EVENTS_CLEAR, 0x3f)) {
                    charge_state = STARTING;
                } else {
                    stop_session(FAULT);
                }
            } else {
                stop_session(FAULT);
            }
        } else if (rd(CHARGER, CHG_STATUS, &status, 1)) {
            stop_session(FAULT);
        } else if (status & CHG_COMPLETE) {
            stop_session(COMPLETE);
        } else if (!(status & CHG_ACTIVE) ||
                   rd(CHARGER, CHG_ENABLE, &enabled, 1) || !(enabled & BIT(0)) ||
                   atomic_get(&usb_pause_requested) || wr(TIMER, 0x04, 1)) {
            stop_session(FAULT);
        } else {
            charge_state = ACTIVE;
        }
    }
    k_mutex_unlock(&pmic_lock);
    /* Schedule preserves an immediate suspend request queued during PMIC I/O. */
    k_work_schedule(&charge_timer, source || watchdog_running ? K_MSEC(500) : K_SECONDS(1));
}
#endif

static int setup(const struct device *dev) {
    ARG_UNUSED(dev);
    k_mutex_init(&pmic_lock);
    if (!i2c_is_ready_dt(&bus)) {
        return -ENODEV;
    }
    int ret = disable_charging();
#if CHARGING_CONFIGURED
    if (!ret) {
        k_work_schedule(&charge_timer, K_SECONDS(2));
    }
#endif
    return ret;
}

static const struct sensor_driver_api api = {.sample_fetch = fetch, .channel_get = get};
DEVICE_DT_INST_DEFINE(0, setup, NULL, NULL, NULL, POST_KERNEL,
                      CONFIG_SENSOR_INIT_PRIORITY, &api);
