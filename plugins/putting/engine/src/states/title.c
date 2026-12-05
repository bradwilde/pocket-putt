#pragma bank 255

#include <gb/cgb.h>
#include "bankdata.h"
#include "data_manager.h"
#include "actor.h"
#include "input.h"
#include "palette.h"
#include "math.h"
#include "music_manager.h"
#include "trigger.h"
#include "clubhouse_guide.h"
#include "shot_sounds.inc"
#include "park_results.h"
#include "round_menu.inc"

enum { AT_TEE, ROLL_TO_RAIL, ROLL_TO_CUP, SINK };
enum { TEE_X = 57, TEE_Y = 115, RAIL_X = 78, RAIL_Y = 119,
       CUP_X = 106, CUP_Y = 110, TRAVEL_FRAMES = 44 };

// First Light sets this byte via tracker routines on rows 0, 32, 40 and 48.
uint8_t title_music_cue;
static uint8_t previous_cue, elapsed, leaving, choosing;
uint8_t round_mode, return_to_round_menu;

enum { MENU_Y = 11, MENU_ROWS = 7 };
static const palette_color_t selected_palette[4] = {
    RGB(3, 7, 5), RGB(10, 11, 5), RGB(22, 16, 7), RGB(29, 25, 15)
};

static void paint_selection(void) {
    uint8_t row[40];
    for (uint8_t i = 0; i < sizeof(row); ++i)
        row[i] = (menu_attributes[round_mode * 40 + i] & 8) | 7;
    VBK_REG = 1;
    set_bkg_tiles(0, MENU_Y, 20, MENU_ROWS, menu_attributes);
    set_bkg_tiles(0, MENU_Y + round_mode * 2, 20, 2, row);
    VBK_REG = 0;
}

static void open_menu(void) {
    enum { COUNT = sizeof(menu_tiles) / 16 };
    display_off();
    VBK_REG = 0;
    set_bkg_data(192, COUNT > 64 ? 64 : COUNT, menu_tiles);
    if (COUNT > 64) {
        VBK_REG = 1;
        set_bkg_data(192, COUNT - 64, menu_tiles + 64u * 16);
        VBK_REG = 0;
    }
    set_bkg_tiles(0, MENU_Y, 20, MENU_ROWS, menu_map);
    set_bkg_palette(7, 1, selected_palette);
    paint_selection();
    PLAYER.flags |= ACTOR_FLAG_HIDDEN;
    choosing = TRUE;
    DISPLAY_ON;
}

static void close_menu(void) {
    display_off();
    VBK_REG = 0;
    SetBankedBkgTiles(0, MENU_Y, 20, MENU_ROWS, image_ptr + MENU_Y * 20, image_bank);
    VBK_REG = 1;
    SetBankedBkgTiles(0, MENU_Y, 20, MENU_ROWS, image_attr_ptr + MENU_Y * 20, image_attr_bank);
    VBK_REG = 0;
    set_bkg_palette(7, 1, (const palette_color_t *)BkgPalette + 7 * 4);
    choosing = FALSE;
    DISPLAY_ON;
}

static void place_ball(uint8_t x, uint8_t y, uint8_t pose) {
    PLAYER.pos.x = PX_TO_SUBPX(x - 7);
    PLAYER.pos.y = PX_TO_SUBPX(y);
    PLAYER.frame = PLAYER.frame_start + pose;
}

void title_init(void) BANKED {
    previous_cue = title_music_cue = AT_TEE;
    elapsed = leaving = choosing = 0;
    PLAYER.anim_tick = 255; // Pose follows the ball motion.
    place_ball(TEE_X, TEE_Y, 0);
}

void title_update(void) BANKED {
    if (leaving) return;
    if (return_to_round_menu) {
        return_to_round_menu = FALSE;
        open_menu();
        return;
    }
    if (choosing) {
        if (INPUT_B_PRESSED) close_menu();
        else if (INPUT_PRESSED(J_A | J_START)) {
            leaving = TRUE;
            sfx_reset_sample();
            music_stop();
            music_sfx_priority = MUSIC_SFX_PRIORITY_MINIMAL;
            music_mute_mask = MUTE_MASK_NONE;
            music_effective_mute = driver_set_mute_mask(music_global_mute_mask);
            trigger_activate_at(round_mode == ROUND_BACK ? 1 : 0, 0, TRUE);
            return;
        } else if (INPUT_UP_PRESSED || INPUT_DOWN_PRESSED) {
            if (INPUT_UP_PRESSED) round_mode = round_mode == ROUND_FRONT ? ROUND_ALL : round_mode - 1;
            else round_mode = round_mode == ROUND_ALL ? ROUND_FRONT : round_mode + 1;
            paint_selection();
        }
    } else if (INPUT_SELECT_PRESSED) {
        // The tracker drives the attract ball. Its playhead and the ball
        // must pause together while the course book owns the main loop.
        // The exported track-bank latch is read by the timer ISR. music_stop()
        // cuts the current notes while preserving the track position in RAM.
        uint8_t track_bank = music_current_track_bank;
        music_stop();
        clubhouse_guide(0);
        music_current_track_bank = track_bank;
        return;
    } else if (INPUT_START) {
        open_menu();
        return;
    }
    uint8_t cue = title_music_cue;
    if (cue != previous_cue) {
        previous_cue = cue;
        elapsed = 0;
        if (cue != AT_TEE && !choosing) {
            const uint8_t *sound = cue == ROLL_TO_RAIL ? putter_tap :
                                  cue == ROLL_TO_CUP ? rail_knock : cup_drop;
            music_play_sfx(CURRENT_BANK, sound, MUSIC_CH_2 | MUSIC_CH_4, MUSIC_SFX_PRIORITY_NORMAL);
        }
    }
    PLAYER.flags &= ~ACTOR_FLAG_HIDDEN;
    if (cue == AT_TEE) {
        place_ball(TEE_X, TEE_Y, 0);
    } else if (cue == SINK) {
        if (elapsed < 8) place_ball(CUP_X, CUP_Y, elapsed < 4 ? 3 : 4);
        else PLAYER.flags |= ACTOR_FLAG_HIDDEN;
    } else {
        uint8_t t = elapsed < TRAVEL_FRAMES ? elapsed : TRAVEL_FRAMES;
        uint8_t x, y;
        if (cue == ROLL_TO_RAIL) {
            x = TEE_X + (RAIL_X - TEE_X) * t / TRAVEL_FRAMES;
            y = TEE_Y + (RAIL_Y - TEE_Y) * t / TRAVEL_FRAMES;
        } else {
            x = RAIL_X + (CUP_X - RAIL_X) * t / TRAVEL_FRAMES;
            y = RAIL_Y - (RAIL_Y - CUP_Y) * t / TRAVEL_FRAMES;
        }
        place_ball(x, y, (t >> 2) % 3);
    }
    // Keep time with the title music while the menu covers the attract shot.
    if (choosing) PLAYER.flags |= ACTOR_FLAG_HIDDEN;
    if (elapsed != 255) ++elapsed;
}
