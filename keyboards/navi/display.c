/*
 * @file display.c
 */

#include <string.h>
#include <stdbool.h>

#include "timer.h"
#include "led.h"
#include "amk_gpio.h"
#include "usb_descriptors.h"
#include "wait.h"

#ifndef DISP_DEBUG
#define DISP_DEBUG 0
#endif

#if DISP_DEBUG
#define disp_debug  amk_printf
#else
#define disp_debug(...)
#endif

#ifdef DYNAMIC_CONFIGURATION
extern RTC_HandleTypeDef hrtc;
static void reset_to_msc(bool msc);
#endif

#include "screen.h"
#include "mscusb.h"
#include "anim.h"
#include "amk_eeprom.h"
#include "amk_printf.h"
#include "ff.h"
#include "anim_file.h"

#ifdef NOFRENDO_ENABLE

#include "arcada_def.h"
#include "nofrendo_emu.h"
#include "nes_display.h"

keypos_t arcada_keys[ARCADA_BUTTON_COUNT] = 
{
    {14,4}, {16,4}, {15,3}, {15,4},
    {2,1},  {2,2}, {1,2}, {3,2},
};
#endif

//////////////////////
// adaptive layer
///////////////////
#include "st7735.h"
static screen_driver_t st7735_driver;
static screen_driver_param_t st7735_driver_params = {
    INVALID_PIN,
    SCREEN_0_PWR,
    0,
    SCREEN_0_RESET,
    SCREEN_0_CS,
    SCREEN_0_DC,
    INVALID_PIN,
    INVALID_PIN,
    SPI_LCD_ST7735,
};

static void screen_st7735_init(void)
{
    st7735_config(&st7735_driver, &st7735_driver_params);
    st7735_init(&st7735_driver);
}

///////////////////
enum {
    MODE_SINGLE,
    MODE_SEQUENCE,
    MODE_RANDOM,
#ifdef NOFRENDO_ENABLE
    MODE_NOFRENDO,
#endif
    MODE_MAX
};

typedef struct {
    uint32_t type;
    uint32_t x;
    uint32_t y;
    uint32_t width;
    uint32_t height;
    uint32_t delay;
    uint32_t mode;
    anim_t  *anim;
    uint16_t *buf;
    uint32_t buf_size;
    uint32_t ticks;
    bool filling;
} render_t;

#define BYTE_PER_PIXEL  2
#define ANIM_X_START    0
#define ANIM_X_MIN      0
#define ANIM_X_MAX      10
#define ANIM_Y_START    0
#define ANIM_Y_MIN      0
#define ANIM_Y_MAX      10
#define ANIM_WIDTH      128
#define ANIM_HEIGHT     128

//#define ANIM_X_START    100
//#define ANIM_X_MIN      90
//#define ANIM_X_MAX      100
//#define ANIM_Y_START    10
//#define ANIM_Y_MIN      0
//#define ANIM_Y_MAX      20
//#define ANIM_WIDTH      60
//#define ANIM_HEIGHT     60
static uint16_t anim_buf[ANIM_WIDTH*ANIM_HEIGHT];

static bool screen_enable = true;
static bool screen_adjust = false;
static bool filling = false;
static render_t renders[] = {
    {
        .type = ANIM_TYPE_MAIN,
        .x = ANIM_X_START,
        .y = ANIM_Y_START,
        .width = ANIM_WIDTH,
        .height = ANIM_HEIGHT,
        .delay = 0,
        .mode = MODE_SEQUENCE,
        .anim = NULL,
        .buf = anim_buf,
        .buf_size = ANIM_WIDTH*ANIM_HEIGHT*BYTE_PER_PIXEL,
        .ticks = 0,
    },
};

#ifdef RTOS_ENABLE
#include "tx_api.h"
static TX_MUTEX disp_mutex;
static TX_MUTEX* p_mutex = NULL;
static void disp_mutex_init(void)
{
    if (TX_SUCCESS == tx_mutex_create(&disp_mutex, "disp_mutex", 0)) {
        p_mutex = &disp_mutex;
    }
}
#endif

static bool volatile anim_reinit = false;
static bool volatile anim_stop = false;

static uint32_t decrease_min(uint32_t data, uint32_t MIN)
{
    if(data > MIN) return (--data);
    else return data;
}

static uint32_t increase_max(uint32_t data, uint32_t MAX)
{
    if(data < MAX) return (++data); 
    else return data;
}

#ifdef  TYPING_SPEED
#define TYPING_INTERVAL     100
#define TYPING_SPEED_MAX    10

bool typing_enable = false;
static uint32_t typing_speed    = 0;
static uint32_t typing_last     = 0;
static uint32_t typing_counter  = 0;
static uint32_t typing_update   = 0;

void hook_matrix_change_typing(keyevent_t event)
{
    typing_last = timer_read32();

    if (!typing_enable) return;

    typing_counter++;
}

void update_speed(void)
{
    uint32_t elapsed = timer_elapsed32(typing_update);
    if(elapsed > TYPING_INTERVAL) {
        if(typing_counter) {
            typing_speed = ((typing_speed + typing_counter) > TYPING_SPEED_MAX) ? TYPING_SPEED_MAX : (typing_speed + typing_counter);
            typing_counter = 0;
        } else {
            typing_speed = (typing_speed > 0) ? (typing_speed-1) : 0;
        }
        typing_update = timer_read32();
    }
}
#endif

static bool need_refresh(uint32_t last, uint32_t delay)
{
    uint32_t elapsed = timer_elapsed32(last);
    #ifdef TYPING_SPEED
    if (typing_enable) {
        update_speed();
        return (elapsed*typing_speed) > delay;
    } else {
        return elapsed > delay;
    }
    #else
        return elapsed > delay;
    #endif
}

static uint32_t last_ticks = 0;

static void set_screen_state(bool enable)
{
    if (enable) {
        gpio_set_output_pushpull(SCREEN_0_PWR);
        gpio_write_pin(SCREEN_0_PWR, SCREEN_0_PWR_EN);
        wait_ms(1);
        //screen_init();
        screen_st7735_init();
    } else {
        gpio_set_output_pushpull(SCREEN_0_PWR);
        gpio_write_pin(SCREEN_0_PWR, !SCREEN_0_PWR_EN);
        wait_ms(1);
    }
}

#ifdef KEY_PREVIEW_ENABLE
#include "preview_mode.h"
#endif

void matrix_init_kb(void)
{
#ifdef KEY_PREVIEW_ENABLE
    preview_mode_init();
#endif
    #ifdef FLASH_CS
    gpio_set_output_pushpull(FLASH_CS);
    gpio_write_pin(FLASH_CS, 1);
    #endif

    gpio_set_output_pushpull(SCREEN_0_RESET);
    gpio_write_pin(SCREEN_0_RESET, 0);

    gpio_set_output_pushpull(SCREEN_0_CS);
    gpio_write_pin(SCREEN_0_CS, 0);

    gpio_set_output_pushpull(SCREEN_0_DC);
    gpio_write_pin(SCREEN_0_DC, 0);

    set_screen_state(screen_enable);
    last_ticks = timer_read32();

    uint32_t kbd = eeconfig_read_kb(); 
    uint8_t x = kbd&0xFF;
    uint8_t y = (kbd>>8)&0xFF;
    bool update = false;
    if ((x>=ANIM_X_MIN)&&(x<=ANIM_X_MAX)) {
        renders[0].x = x;
    } else {
        x = renders[0].x;
        update = true;
    }

    if ((y>=ANIM_Y_MIN)&&(y<=ANIM_Y_MAX)) {
        renders[0].y = y;
    } else {
        y = renders[0].y;
        update = true;
    }

    if (update) {
        kbd = (y<<8) | x;
        eeconfig_update_kb(kbd);
        disp_debug("eeconfig: update display, X=%d, Y=%d\n", x, y);
    }
}

static bool filled = false;
#ifdef KEY_PREVIEW_ENABLE
#    define PREVIEW_FILL st7735_fill_rect_async
#    include "key_preview.h"
#endif

void render_task(render_t* render)
{
#ifdef NOFRENDO_ENABLE
    if (render->mode == MODE_NOFRENDO) {
        nofrendo_task(0);
        st7735_fill_rect(&st7735_driver, render->x, render->y, render->width, render->height, nes_display.get_frame_buffer(), 128*128*2);
        return;
    }
#endif

#ifdef KEY_PREVIEW_ENABLE
    const bool resuming = visible_glyph != 0;
    if (preview_render(render)) {
        filled = false;
        return;
    }
#endif
    if (!render->anim)
        return;

    if (!filled) {
        if ( 0 == anim_step(render->anim, &render->delay, render->buf, render->buf_size)) {
            bool play = false;
            switch(render->mode) {
                case MODE_SINGLE:
                    if (anim_rewind(render->anim)) {
                        play = true;
                    }
                    break;
                case MODE_SEQUENCE:
                    if (anim_next(render->anim)) {
                        play = true;
                    }
                    break;
                case MODE_RANDOM:
                    if (anim_random(render->anim)) {
                        play = true;
                    }
                    break;
                default:
                    break;
            }
            if (play) {
                anim_step(render->anim, &render->delay, render->buf, render->buf_size);
            } else {
                //anim_close(render->anim);
                //render->anim = NULL;
            }
        }
        filled = true;
    }

    if (filling) {
        //if (screen_fill_ready()) {
        if(st7735_fill_ready(&st7735_driver)){
            filling = false;
            filled = false;
        } else {
            return;
        }
    };

    // anim_step may have replaced delay with a longer interval.
    if (
#ifdef KEY_PREVIEW_ENABLE
        resuming ||
#endif
        need_refresh(render->ticks, render->delay)) {
        st7735_fill_rect_async(&st7735_driver, render->x, render->y, render->width, render->height, render->buf, render->buf_size);
        //st7735_fill_rect(&st7735_driver, render->x, render->y, render->width, render->height, render->buf, render->buf_size);
        filling = true;
        render->ticks = timer_read32();
    }
}

void msc_init_kb(void)
{
    if (usb_setting & USB_MSC_BIT) return;

    if (!anim_mount(true) ) reset_to_msc(true);

#ifdef RTOS_ENABLE
    if (!p_mutex) {
        disp_mutex_init();
    }
#endif

    memset(anim_buf, 0, sizeof(anim_buf));

    for (int i = 0; i < sizeof(renders)/sizeof(render_t); i++) {
        renders[i].anim = anim_open(NULL, renders[i].type);
        if (!renders[i].anim) {
            disp_debug("ANIM: faield to open root path\n");
        }
    }

    amk_anim_file_init();
}

static void render_screen(uint8_t index)
{
    render_task(&renders[index]);
}

void msc_task_kb(void)
{
    if (usb_setting & USB_MSC_BIT) return;

    if (!screen_enable) return;

    anim_lock();
#ifdef RTOS_ENABLE
    if (p_mutex) {
        tx_mutex_get(p_mutex, TX_WAIT_FOREVER);
    }
#endif
    if (anim_reinit) {
        for (int i = 0; i < sizeof(renders)/sizeof(render_t); i++) {
            if (renders[i].anim) {
                anim_close(renders[i].anim);
                renders[i].anim = NULL;
            }
            renders[i].anim = anim_open(NULL, renders[i].type);
            if (renders[i].anim) {
                disp_debug("ANIM: faield to open root path\n");
            } else {
                disp_debug("ANIM: re-initialized\n");
            }
        }
        anim_reinit = false;
    }

    if (anim_stop) {
        for (int i = 0; i < sizeof(renders)/sizeof(render_t); i++) {
            if (renders[i].anim) {
                anim_close(renders[i].anim);
                renders[i].anim = NULL;
            }
        }
        anim_stop = false;
    }

    render_screen(0);
    #ifdef RTOS_ENABLE
    if (p_mutex) {
        tx_mutex_put(p_mutex);
    }
#endif
}

void screen_task_kb(void)
{
}


#include "quantum.h"
#include "usb_interface.h"

bool process_record_kb(uint16_t keycode, keyrecord_t *record)
{
#ifdef KEY_PREVIEW_ENABLE
    if (keycode == KC_F17) {
        if (record->event.pressed) {
            pending_glyph = 0;
            preview_cycle();
        }
        return false;
    }
#endif
    if (!record->event.pressed) {
        return true;
    }

#ifdef KEY_PREVIEW_ENABLE
    show_key(keycode, record);
#endif
    switch(keycode) {
#ifdef TYPING_SPEED
        case KC_F14:
            typing_enable = !typing_enable;
            if(typing_enable) update_speed();
            disp_debug("typing enabled: %d\n", typing_enable);
            return false;
#endif
        case KC_F15:
            screen_adjust = !screen_adjust;
            disp_debug("screen adjust enabled: %d\n", screen_adjust);
            if (!screen_adjust) {
                // save to eeprom
                uint32_t kbd = (renders[0].y<<8) | renders[0].x;
                eeconfig_update_kb(kbd);
                disp_debug("screen adjust saved: 0x%x\n", kbd);
            }
            return false;
        case KC_F16:
#ifdef KEY_PREVIEW_ENABLE
            visible_glyph = 0;
#endif
            screen_enable = !screen_enable;
            set_screen_state(screen_enable);
            disp_debug("screen enabled: %d\n", screen_enable);
            return false;
        case KC_LEFT:
            if (!screen_adjust) return true;
            renders[0].x = decrease_min(renders[0].x, ANIM_X_MIN);
            return false;
        case KC_RIGHT:
            if (!screen_adjust) return true;
            renders[0].x = increase_max(renders[0].x, ANIM_X_MAX);
            return false;
        case KC_UP:
            if (!screen_adjust) return true;
            renders[0].y = decrease_min(renders[0].y, ANIM_Y_MIN);
            return false;
        case KC_DOWN:
            if (!screen_adjust) return true;
            renders[0].y = increase_max(renders[0].y, ANIM_Y_MAX);
            return false;
        case KC_F21: {
#ifdef KEY_PREVIEW_ENABLE
            visible_glyph = 0;
#endif
            render_t *render = NULL;
            render = &renders[0];
#ifdef NOFRENDO_ENABLE
            if (render->mode == MODE_NOFRENDO) {
                nofrendo_deinit();
            }
#endif
            render->mode = (render->mode+1) % MODE_MAX;
#ifdef NOFRENDO_ENABLE
            if (render->mode == MODE_NOFRENDO) {
                nofrendo_init(render->buf, "/nes");
            }
#endif
        } return false;
        //case KC_F23:
        //    msc_erase();
        //    reset_to_msc(true);
        //    return false;
        case KC_F24: 
            reset_to_msc((usb_setting & USB_MSC_BIT) ? false : true);
            return false;
        default:
            break;
    }

    return true;
}

static void reset_to_msc(bool msc)
{
    HAL_PWR_EnableBkUpAccess();
    HAL_RTCEx_BKUPWrite(&hrtc, RTC_BKP_DR1, msc ? 1 : 0);
    usb_connect(false);
    HAL_Delay(10);
    HAL_NVIC_SystemReset();
}

void amk_animation_display_start(void)
{
    #ifdef RTOS_ENABLE
    if (p_mutex) {
        tx_mutex_get(p_mutex, TX_WAIT_FOREVER);
    }
#endif
    anim_reinit = true;
#ifdef RTOS_ENABLE
    if (p_mutex) {
        tx_mutex_put(p_mutex);
    }
#endif
}

void amk_animation_display_stop(void)
{
    #ifdef RTOS_ENABLE
    if (p_mutex) {
        tx_mutex_get(p_mutex, TX_WAIT_FOREVER);
    }
#endif
    anim_stop = true;
#ifdef RTOS_ENABLE
    if (p_mutex) {
        tx_mutex_put(p_mutex);
    }
#endif
}