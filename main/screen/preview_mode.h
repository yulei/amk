#pragma once

#include "quantum.h"

// Store only on explicit mode changes. Keep the keyboard calibration word intact.
enum { PREVIEW_WALLPAPER, PREVIEW_BLACK, PREVIEW_OFF, PREVIEW_MODE_COUNT };
#define PREVIEW_SETTING_TAG 0x4B500100u
#define PREVIEW_BLANK 0xffu  // Display state only, never a glyph index.
static uint8_t preview_mode;

static void preview_mode_init(void)
{
    uint32_t saved = eeconfig_read_user() - PREVIEW_SETTING_TAG;
    preview_mode = saved < PREVIEW_MODE_COUNT ? saved : PREVIEW_WALLPAPER;
}

static void preview_cycle(void)
{
    preview_mode = (preview_mode + 1) % PREVIEW_MODE_COUNT;
    eeconfig_update_user(PREVIEW_SETTING_TAG | preview_mode);
}
