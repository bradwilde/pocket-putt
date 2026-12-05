#pragma bank 255

#include <gb/gb.h>
#include "actor.h"
#include "input.h"
#include "math.h"
#include "music_manager.h"
#include "trigger.h"
#include "clubhouse_guide.h"
#include "shot_sounds.inc"

enum { AT_TEE, ROLL_TO_RAIL, ROLL_TO_CUP, SINK };
enum { TEE_X = 57, TEE_Y = 115, RAIL_X = 78, RAIL_Y = 119,
       CUP_X = 106, CUP_Y = 110, TRAVEL_FRAMES = 44 };

// First Light sets this byte via tracker routines on rows 0, 32, 40 and 48.
uint8_t title_music_cue;
static uint8_t previous_cue, elapsed, leaving;

static void place_ball(uint8_t x, uint8_t y, uint8_t pose) {
    PLAYER.pos.x = PX_TO_SUBPX(x - 7);
    PLAYER.pos.y = PX_TO_SUBPX(y);
    PLAYER.frame = PLAYER.frame_start + pose;
}

void title_init(void) BANKED {
    previous_cue = title_music_cue = AT_TEE;
    elapsed = leaving = 0;
    PLAYER.anim_tick = 255; // Pose follows the ball motion.
    place_ball(TEE_X, TEE_Y, 0);
}

void title_update(void) BANKED {
    if (leaving) return;
    if (INPUT_SELECT_PRESSED) {
        // The tracker drives the attract ball. Its playhead and the ball
        // must pause together while the course book owns the main loop.
        // The exported track-bank latch is read by the timer ISR. music_stop()
        // cuts the current notes while preserving the track position in RAM.
        uint8_t track_bank = music_current_track_bank;
        music_stop();
        clubhouse_guide(0);
        music_current_track_bank = track_bank;
        return;
    }
    if (INPUT_START) {
        leaving = TRUE;
        sfx_reset_sample();
        music_stop();
        music_sfx_priority = MUSIC_SFX_PRIORITY_MINIMAL;
        music_mute_mask = MUTE_MASK_NONE;
        music_effective_mute = driver_set_mute_mask(music_global_mute_mask);
        trigger_activate_at(0, 0, TRUE);
        return;
    }
    uint8_t cue = title_music_cue;
    if (cue != previous_cue) {
        previous_cue = cue;
        elapsed = 0;
        if (cue != AT_TEE) {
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
    if (elapsed != 255) ++elapsed;
}
