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
#include "title_swing.inc"
#include "title_sky.h"

enum { AT_TEE, ROLL_TO_RAIL, ROLL_TO_CUP, SINK };
enum { TEE_X = 57, TEE_Y = 115, RAIL_X = 78, RAIL_Y = 119,
       CUP_X = 106, CUP_Y = 110, TRAVEL_FRAMES = 44 };

// First Light sets this byte via tracker routines on rows 0, 32, 40 and 48.
uint8_t title_music_cue;
static uint8_t previous_cue, elapsed, leaving, choosing;
uint8_t course_id, round_mode, return_to_round_menu;
enum { ATTRACT, COURSES, ROUNDS, STANDINGS };

enum { MENU_Y = 11, MENU_ROWS = 7, MENU_FIRST_RUN = 47 };
typedef struct {
    const uint8_t *tiles, *map, *attributes;
    uint8_t tile_count;
} menu_art_t;
static const menu_art_t menus[] = {
    { course_menu_tiles, course_menu_map, course_menu_attributes, sizeof(course_menu_tiles) / 16u },
    { round_menu_tiles, round_menu_map, round_menu_attributes, sizeof(round_menu_tiles) / 16u },
};
static const palette_color_t selected_palette[4] = {
    RGB(3, 7, 5), RGB(10, 11, 5), RGB(22, 16, 7), RGB(29, 25, 15)
};

// Stage each new pose a row at a time in unshown tiles. Both pages use
// the same CGB attributes, so only tile numbers change on the visible frame.
enum { SIGN_X = 3, SIGN_Y = 3, SIGN_WIDTH = 14, SIGN_ROWS = 7, SHARED_WOOD = 255 };
static const uint8_t back_rows[SIGN_ROWS] = {128, 142, 228, 242, 128, 142, 235};
static const uint8_t poses[] = {2, 3, 4, 3, 2, 1, 0, 1};
static const uint8_t holds[] = {12, 14, 32, 14, 12, 14, 32, 14};
static uint8_t sign_maps[2][SIGN_ROWS * SIGN_WIDTH];
static uint8_t phase, staged_rows, pose_start;
static uint8_t flag_tick;

// Only the two tiles at the free end of the flag move.
enum { FLAG_TOP = 75, FLAG_BOTTOM = 95, FLAG_HOLD = 8 };
static void ripple_flag(void) {
    if (++flag_tick == FLAG_HOLD * (sizeof(flag_tiles) / sizeof(flag_tiles[0]))) flag_tick = 0;
    if (flag_tick % FLAG_HOLD) return;
    const uint8_t *tiles = flag_tiles[(unsigned)flag_tick / FLAG_HOLD];
    VBK_REG = 1;
    set_bkg_data(FLAG_TOP, 1, tiles);
    set_bkg_data(FLAG_BOTTOM, 1, tiles + 16);
    VBK_REG = 0;
}

static void reset_title_art(void) {
    phase = staged_rows = 0;
    flag_tick = 0;
    pose_start = (uint8_t)sys_time;
    reset_sky();
}

static void prepare_swing(void) {
    for (uint8_t y = 0; y < SIGN_ROWS; ++y) {
        uint8_t at = y * SIGN_WIDTH;
        MemcpyBanked(sign_maps[0] + at, image_ptr + (SIGN_Y + y) * 20 + SIGN_X,
                     SIGN_WIDTH, image_bank);
        for (uint8_t x = 0; x < SIGN_WIDTH; ++x) sign_maps[1][at + x] = back_rows[y] + x;
    }
    // The compiler reuses one solid sign tile in the fairway. Give the
    // moving copy its own slot so the grass below the ball stays still.
    sign_maps[0][4 * SIGN_WIDTH + 2] = SHARED_WOOD;
    reset_title_art();
}

static void swing_sign(void) {
    uint8_t next = (phase + 1) & 7;
    uint8_t *map = sign_maps[next & 1];
    if (staged_rows < SIGN_ROWS) {
        uint8_t row = staged_rows++;
        uint8_t start = map[row * SIGN_WIDTH];
        const uint8_t *tiles = sign_tiles[poses[next]] + (uint16_t)row * SIGN_WIDTH * 16u;
        VBK_REG = row >= 4;
        if (row == 4 && !(next & 1)) {
            set_bkg_data(start, 2, tiles);
            set_bkg_data(SHARED_WOOD, 1, tiles + 32);
            set_bkg_data(start + 3, SIGN_WIDTH - 3, tiles + 48);
        } else set_bkg_data(start, SIGN_WIDTH, tiles);
        VBK_REG = 0;
    }
    if (staged_rows < SIGN_ROWS || (uint8_t)(sys_time - pose_start) < holds[phase]) return;
    // If the LCD is scanning the sign, let it pass before swapping pages.
    if (LCDC_REG & LCDCF_ON) while (LY_REG < 80) {}
    set_bkg_tiles(SIGN_X, SIGN_Y, SIGN_WIDTH, SIGN_ROWS, map);
    phase = next;
    staged_rows = 0;
    pose_start = (uint8_t)sys_time;
}

static void paint_selection(void) {
    const uint8_t *attrs = menus[choosing - COURSES].attributes;
    uint8_t selected = choosing == COURSES ? course_id + 1 : round_mode;
    uint8_t row[40];
    for (uint8_t i = 0; i < sizeof(row); ++i)
        row[i] = (attrs[selected * 40 + i] & 8) | 7;
    VBK_REG = 1;
    set_bkg_tiles(0, MENU_Y, 20, MENU_ROWS, attrs);
    set_bkg_tiles(0, MENU_Y + selected * 2, 20, 2, row);
    VBK_REG = 0;
}

static void open_menu(uint8_t next) {
    const menu_art_t *art = &menus[next - COURSES];
    uint8_t count = art->tile_count;
    choosing = next;
    display_off();
    VBK_REG = 1;
    // The menu covers the lower half of the flag and borrows its tiles.
    flag_tick = 0;
    set_bkg_data(FLAG_TOP, 1, flag_tiles[0]);
    set_bkg_data(81, MENU_FIRST_RUN, art->tiles);
    if (count > MENU_FIRST_RUN)
        set_bkg_data(157, count - MENU_FIRST_RUN, art->tiles + MENU_FIRST_RUN * 16u);
    VBK_REG = 0;
    set_bkg_tiles(0, MENU_Y, 20, MENU_ROWS, art->map);
    set_bkg_palette(7, 1, selected_palette);
    paint_selection();
    PLAYER.flags |= ACTOR_FLAG_HIDDEN;
    DISPLAY_ON;
}

static void close_menu(void) {
    // Restore only the scenery that the menu borrowed. The sky and sign
    // keep their current positions when backing out of course selection.
    far_ptr_t background, graphics;
    ReadBankedFarPtr(&background, (const uint8_t *)&((const scene_t *)current_scene.ptr)->background, current_scene.bank);
    ReadBankedFarPtr(&graphics, (const uint8_t *)&((const background_t *)background.ptr)->cgb_tileset, background.bank);
    const uint8_t *tiles = ((const tileset_t *)graphics.ptr)->tiles;
    display_off();
    VBK_REG = 1;
    SetBankedBkgData(81, MENU_FIRST_RUN, tiles + 81u * 16u, graphics.bank);
    SetBankedBkgData(157, 35, tiles + 128u * 16u, graphics.bank);
    SetBankedBkgTiles(0, MENU_Y, 20, MENU_ROWS, image_attr_ptr + MENU_Y * 20, image_attr_bank);
    VBK_REG = 0;
    SetBankedBkgTiles(0, MENU_Y, 20, MENU_ROWS, image_ptr + MENU_Y * 20, image_bank);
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
    prepare_swing();
    place_ball(TEE_X, TEE_Y, 0);
}

void title_update(void) BANKED {
    if (leaving) return;
    if (return_to_round_menu) {
        return_to_round_menu = FALSE;
        open_menu(ROUNDS);
        return;
    }
    if (choosing == STANDINGS) {
        // A music interrupt can shift the engine's once-per-frame poll past
        // a short tap. Sample again during the visible part of the board.
        if (!INPUT_PRESSED(J_A | J_START | J_B)) {
            if (LCDC_REG & LCDCF_ON) while (LY_REG >= 144 || LY_REG < 48) {}
            input_update();
        }
        if (INPUT_B_PRESSED) {
            display_off();
            clubhouse_restore_background();
            reset_title_art();
            open_menu(ROUNDS);
            return;
        } else if (INPUT_PRESSED(J_A | J_START)) {
            leaving = TRUE;
            sfx_reset_sample();
            music_stop();
            music_sfx_priority = MUSIC_SFX_PRIORITY_MINIMAL;
            music_mute_mask = MUTE_MASK_NONE;
            music_effective_mute = driver_set_mute_mask(music_global_mute_mask);
            trigger_activate_at(course_id * 2 + (round_mode == ROUND_BACK), 0, TRUE);
            return;
        }
    } else if (choosing) {
        if (INPUT_B_PRESSED) {
            if (choosing == COURSES) close_menu();
            else open_menu(COURSES);
        } else if (INPUT_PRESSED(J_A | J_START)) {
            if (choosing == COURSES) open_menu(ROUNDS);
            else {
                choosing = STANDINGS;
                PLAYER.flags |= ACTOR_FLAG_HIDDEN;
                park_leaderboard_preview();
            }
            return;
        } else if (INPUT_UP_PRESSED || INPUT_DOWN_PRESSED) {
            if (choosing == COURSES) course_id ^= 1;
            else if (INPUT_UP_PRESSED) round_mode = round_mode == ROUND_FRONT ? ROUND_ALL : round_mode - 1;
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
        reset_title_art();
        music_current_track_bank = track_bank;
        return;
    } else if (INPUT_START) {
        open_menu(COURSES);
        return;
    }
    if (choosing != STANDINGS) {
        if (choosing == ATTRACT) ripple_flag();
        swing_sign();
        // Keep map swaps on separate frames, after the LCD has passed them.
        if (staged_rows) drift_clouds();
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
    // Keep the shot in sync with the music while menus cover the ball.
    if (choosing) {
        if (elapsed != 255) ++elapsed;
        return;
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
    if (elapsed != 255) ++elapsed;
}
