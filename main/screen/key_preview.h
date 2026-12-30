#pragma once

#include "quantum.h"

#if ANIM_WIDTH == 60
#    include "preview_60.h"
#elif ANIM_WIDTH == 128
#    include "preview_128.h"
#else
#    error Unsupported key preview size
#endif

// US HID usages. Furore uses the same shapes for upper and lower case.
static uint8_t printable_key(uint8_t key, uint8_t mods)
{
    if (key >= KC_F1 && key <= KC_F12) return PREVIEW_F1 + key - KC_F1;
    switch (key) {
        case KC_ESC: return PREVIEW_ESC;
        case KC_TAB: return PREVIEW_TAB;
        case KC_CAPS: return PREVIEW_CAPS;
        case KC_LSFT:
        case KC_RSFT: return PREVIEW_SHIFT;
        case KC_BSPC: return PREVIEW_BSPC;
        case KC_ENT: return PREVIEW_ENTER;
        case KC_KP_ENTER: return PREVIEW_KP_ENTER;
        case KC_LCTL:
        case KC_RCTL: return PREVIEW_CTRL;
        case KC_LGUI:
        case KC_RGUI: return PREVIEW_GUI;
        case KC_LALT:
        case KC_RALT: return PREVIEW_ALT;
        case KC_APP:
        case KC_MENU: return PREVIEW_MENU;
        case KC_LEFT: return PREVIEW_LEFT;
        case KC_RIGHT: return PREVIEW_RIGHT;
        case KC_UP: return PREVIEW_UP;
        case KC_DOWN: return PREVIEW_DOWN;
        case KC_HOME: return PREVIEW_HOME;
        case KC_END: return PREVIEW_END;
        case KC_PGUP: return PREVIEW_PGUP;
        case KC_PGDN: return PREVIEW_PGDN;
        case KC_INS: return PREVIEW_INS;
        case KC_DEL: return PREVIEW_DEL;
        case KC_PSCR: return PREVIEW_PSCR;
        case KC_SCRL: return PREVIEW_SCRL;
        case KC_PAUS: return PREVIEW_PAUS;
        case KC_NUM: return PREVIEW_NUM;
    }

    const uint8_t shifts = MOD_BIT(KC_LSFT) | MOD_BIT(KC_RSFT);
    if (mods & ~shifts) return 0;

    if (key == KC_SPACE) return PREVIEW_SPACE;
    if (key >= KC_A && key <= KC_Z) return 'A' + key - KC_A;
    if (key >= KC_1 && key <= KC_0) {
        return (mods ? "!@#$%^&*()" : "1234567890")[key - KC_1];
    }
    if (key >= KC_MINUS && key <= KC_SLASH) {
        // The two backslash positions are US backslash and ISO hash.
        return (mods ? "_+{}|~:\"~<>?" : "-=[]\\#;'\x60,./")[key - KC_MINUS];
    }
    if (key == KC_NONUS_BACKSLASH) return mods ? '|' : '\\';
    if (key >= KC_KP_SLASH && key <= KC_KP_PLUS) {
        static const uint8_t operators[] = {
            PREVIEW_DIVIDE, PREVIEW_MULTIPLY, PREVIEW_MINUS, PREVIEW_PLUS
        };
        return operators[key - KC_KP_SLASH];
    }
    if (key == KC_KP_EQUAL) return '=';
    if (key == KC_KP_COMMA) return ',';
    if (key >= KC_KP_1 && key <= KC_KP_DOT && !mods) {
        static const uint8_t nav[] = {
            PREVIEW_END, PREVIEW_DOWN, PREVIEW_PGDN, PREVIEW_LEFT, '5',
            PREVIEW_RIGHT, PREVIEW_HOME, PREVIEW_UP, PREVIEW_PGUP, PREVIEW_INS, PREVIEW_DEL
        };
        if (!host_keyboard_led_state().num_lock) return nav[key - KC_KP_1];
        return "1234567890."[key - KC_KP_1];
    }
    return 0;
}

// Only retain the latest glyph. The display task owns the shared animation buffer.
#define GLYPH_HOLD_MS 500u
static uint8_t pending_glyph;
static uint8_t visible_glyph;
static uint32_t glyph_ticks;

#ifdef GRAVE_ESC_ENABLE
#    include "qmk_settings.h"
#endif

// A single icon cannot represent a chord. Both sides share the same legend.
static uint8_t preview_modifier(uint8_t encoded)
{
    switch (encoded & 0x0f) {
        case 1: return KC_LCTL;
        case 2: return KC_LSFT;
        case 4: return KC_LALT;
        case 8: return KC_LGUI;
        default: return KC_NO;
    }
}

// Use the tapping engine's decision without changing the actual key event.
static uint16_t preview_resolve(uint16_t keycode, const keyrecord_t *record)
{
#ifndef NO_ACTION_TAPPING
    if (IS_QK_LAYER_TAP(keycode)) {
        return record->tap.count ? QK_LAYER_TAP_GET_TAP_KEYCODE(keycode) : KC_NO;
    }
    if (IS_QK_MOD_TAP(keycode)) {
        return record->tap.count ? QK_MOD_TAP_GET_TAP_KEYCODE(keycode)
                                 : preview_modifier(QK_MOD_TAP_GET_MODS(keycode));
    }
#endif
#ifndef NO_ACTION_ONESHOT
    if (IS_QK_ONE_SHOT_MOD(keycode)) {
        return preview_modifier(QK_ONE_SHOT_MOD_GET_MODS(keycode));
    }
#endif
#ifdef GRAVE_ESC_ENABLE
    if (keycode == QK_GRAVE_ESCAPE) {
        // Match Vial's process_grave_esc, which considers only real modifiers.
        uint8_t real = get_mods();
        if (!(real & MOD_MASK_SG) ||
            (QS_grave_esc_alt_override && (real & MOD_MASK_ALT)) ||
            (QS_grave_esc_ctrl_override && (real & MOD_MASK_CTRL)) ||
            (QS_grave_esc_gui_override && (real & MOD_MASK_GUI)) ||
            (QS_grave_esc_shift_override && (real & MOD_MASK_SHIFT))) return KC_ESC;
        return KC_GRAVE;
    }
#endif
    return keycode;
}

static void show_key(uint16_t keycode, const keyrecord_t *record)
{
    if (keycode == KC_F15 || keycode == KC_F16 || keycode == KC_F21) {
        pending_glyph = 0;
        return;
    }
#ifdef NOFRENDO_ENABLE
    if (renders[0].mode == MODE_NOFRENDO) return;
#endif
    if (!screen_enable || screen_adjust || (usb_setting & USB_MSC_BIT)) return;
    if (preview_mode == PREVIEW_OFF) return;
    keycode = preview_resolve(keycode, record);
    uint8_t mods = get_mods() | get_weak_mods();
#ifndef NO_ACTION_ONESHOT
    mods |= get_oneshot_mods();
#endif
    if (IS_QK_MODS(keycode)) {
        uint8_t encoded = QK_MODS_GET_MODS(keycode);
        mods |= (encoded & 0x10) ? (encoded & 15) << 4 : encoded;
        keycode = QK_MODS_GET_BASIC_KEYCODE(keycode);
    }
    if (keycode > 0xff) return;
    uint8_t c = printable_key(keycode, mods);
    if (c) {
        pending_glyph = c;
        glyph_ticks = timer_read32();
    }
}

// Called by the board display task before decoding the next animation frame.
static bool preview_render(render_t *render)
{
    bool black_idle = preview_mode == PREVIEW_BLACK && !screen_adjust;
    if (!black_idle && !pending_glyph && !visible_glyph) return false;
    if (filling && !st7735_fill_ready(&st7735_driver)) return true;
    filling = false;

    if (timer_elapsed32(glyph_ticks) >= GLYPH_HOLD_MS) pending_glyph = 0;
    if (!pending_glyph) {
        if (black_idle && visible_glyph == PREVIEW_BLANK) return true;
        visible_glyph = 0;
        render->ticks = timer_read32() - render->delay - 1;
        if (!black_idle && render->anim) return false;
        // Entry zero has no pixels. Clear the panel if no animation is loaded.
    } else if (pending_glyph == visible_glyph) {
        return true;
    }

    visible_glyph = pending_glyph;
    const unsigned width = preview_table[visible_glyph].w;
    const unsigned height = preview_table[visible_glyph].h;
    const unsigned y = preview_table[visible_glyph].y;
    const unsigned x = (render->width - width) / 2;
    const uint8_t *bits = preview_data + preview_table[visible_glyph].offset;
    memset(render->buf, 0, render->buf_size);
    for (unsigned row = 0; row < height; row++) {
        uint16_t *dst = render->buf + (y + row) * render->width + x;
        for (unsigned col = 0; col < width; col++) {
            if (bits[col / 8] & (0x80u >> (col % 8))) dst[col] = 0xffff;
        }
        bits += (width + 7) / 8;
    }
    PREVIEW_FILL(&st7735_driver, render->x, render->y, render->width, render->height,
                 render->buf, render->buf_size);
    if (black_idle && !pending_glyph) visible_glyph = PREVIEW_BLANK;
    filling = true;
    return true;
}
