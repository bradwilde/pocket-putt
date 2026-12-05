#pragma bank 255

#include <gb/gb.h>
#include <stdint.h>
#include <string.h>
#include "system.h"
#include "actor.h"
#include "input.h"
#include "music_manager.h"
#include "trigger.h"
#include "data_manager.h"
#include "data/scene_switchback.h"
#include "data/scene_orchard.h"
#include "data/scene_station.h"
#include "data/scene_bandstand.h"
#include "data/scene_tidepool.h"
#include "data/scene_pinball.h"
#include "data/scene_lockgate.h"
#include "data/scene_eclipse.h"
#include "math.h"
#include "angles.inc"
#include "hud.inc"
#include "shot_sounds.inc"
#include "hole_jingle.inc"
#include "park_results.h"
#include "clubhouse_guide.h"

enum { AIM, CHARGE, ROLL, WIN, SCORECARD };
enum { POWER_LEVELS = 8, TAP_TICKS = 6, LEVEL_TICKS = 4 };
static const uint8_t putt_lengths[POWER_LEVELS] = {30, 46, 64, 84, 104, 124, 144, 164};
#define Q(v) ((int16_t)((v) * 128))
typedef struct {
    int16_t left, right;
    int8_t left_slope, right_slope;
    uint8_t left_tangent, right_tangent;
} rail_row_t;
#include "mill_rails.inc"
#include "aqueduct_rails.inc"
#include "orchard_rails.inc"
#include "station_rails.inc"
#include "bandstand_rails.inc"
#include "back_four_rails.inc"

typedef struct {
    uint8_t tee_x, tee_y, cup_x, cup_y, initial_angle, par;
    uint8_t top, bottom;
    const rail_row_t *rows;
} hole_t;
enum { NO_RAIL = 255 };
enum { MILL, AQUEDUCT, ORCHARD, STATION, BANDSTAND, TIDEPOOL, PINBALL, LOCKGATE, ECLIPSE };
static const hole_t course[COURSE_HOLES] = {
    {69, 129, 134, 44, 154, 2, 29, 135, mill_rows},
    {93, 126, 41, 42, 119, 3, 32, 133, aqueduct_rows},
    {49, 119, 84, 47, 148, 2, 30, 132, orchard_rows},
    {93, 119, 76, 46, 128, 2, 31, 132, station_rows},
    {64, 36, 75, 123, 41, 3, 29, 134, bandstand_rows},
#include "back_four_info.inc"
};
static const hole_t *hole;
static uint8_t hole_index;
static uint16_t scorecard[COURSE_HOLES];
static uint8_t hole_pars[COURSE_HOLES];
typedef struct {
    int16_t x, y, vx, vy;
    uint8_t angle;
} trajectory_t;
static trajectory_t ball;
static uint8_t tee_angle, state, remaining, fraction, repeat, sweep_frames, result_delay, hud_dirty;
static uint8_t power_level, charge_start, bank_read;
static uint8_t fanfare_pending, advance_requested;
static uint16_t strokes, round_total;
static void play_contact(const uint8_t *effect) {
    music_play_sfx(CURRENT_BANK, effect, MUSIC_CH_2 | MUSIC_CH_4, MUSIC_SFX_PRIORITY_NORMAL);
}

static int16_t sine(uint8_t a) {
    if (a <= 45) return sine_quarter[a];
    if (a <= 90) return sine_quarter[90-a];
    if (a <= 135) return -(int16_t)sine_quarter[a-90];
    return -(int16_t)sine_quarter[180-a];
}

static void heading(trajectory_t *path, uint8_t direction) {
    path->angle = direction;
    path->vx = sine(direction >= 135 ? direction - 135 : direction + 45);
    path->vy = sine(direction);
}

// At a new lie, face the pin. Minimise the cross product in the first
// quadrant, then reflect the heading into the ball-to-cup quadrant.
static uint8_t direction_to_cup(void) {
    int16_t dx = hole->cup_x - (ball.x >> 7), dy = hole->cup_y - (ball.y >> 7);
    int16_t ax = dx < 0 ? -dx : dx, ay = dy < 0 ? -dy : dy;
    uint8_t direction = 0;
    int16_t best = INT16_MAX;
    for (uint8_t i = 0; i <= 45; ++i) {
        int16_t error = ax * sine_quarter[i] - ay * sine_quarter[45-i];
        if (error < 0) error = -error;
        if (error < best) {
            best = error;
            direction = i;
        }
    }
    if (dx < 0) direction = 90 - direction;
    if (dy < 0 && direction) direction = 180 - direction;
    return direction;
}

static void set_state(uint8_t next) {
    state = next;
    hud_dirty = 1;
}

#include "score_display.inc"

static void position(actor_t *actor, int16_t x, int16_t y) {
    actor->pos.x = PX_TO_SUBPX(x-3);
    actor->pos.y = PX_TO_SUBPX(y);
}

// The tree sits in an octagon with a 15 px apothem on the square faces.
// Compare distances to the nearest square and bevel faces in ball-centre space.
static uint8_t planter_face(int16_t x, int16_t y) {
    int16_t dx = x - Q(67), dy = y - Q(82);
    int16_t ax = dx < 0 ? -dx : dx, ay = dy < 0 ? -dy : dy;
    if (ax >= Q(17) || ay >= Q(17)) return NO_RAIL;
    int16_t bevel = ax + ay - Q(22);
    if (bevel >= 363) return NO_RAIL;  // two pixels times sqrt(2), in Q7
    int16_t square = (ax > ay ? ax : ay) - Q(15);
    if ((int32_t)bevel * 181 >= (int32_t)square * 256)
        return (dx < 0) == (dy < 0) ? 135 : 45;
    return ax >= ay ? 90 : 0;
}

// Two sides of a carriage share the same doorway on both faces.
static uint8_t carriage_face(int16_t x, int16_t y) {
    if (y <= Q(71) || y >= Q(88)) return NO_RAIL;
    if (x >= Q(89) && x <= Q(107)) return NO_RAIL;
    int16_t jamb = x < Q(89) ? x - Q(89) : Q(107) - x;
    int16_t sill = y < Q(80) ? Q(71) - y : y - Q(88);
    return jamb >= sill ? 90 : 0;
}

#include "back_four_obstacles.inc"

// Sample the same inset outline for both the sight and the ball.
static uint8_t rail_at(int16_t x, int16_t y) {
    if (y < Q(hole->top) || y > Q(hole->bottom)) return 0;
    const rail_row_t *row = &hole->rows[(y >> 7) - hole->top];
    uint8_t eighth = (y & 127) >> 4;
    if (x < row->left + row->left_slope * (int16_t)eighth) return row->left_tangent;
    if (x > row->right + row->right_slope * (int16_t)eighth) return row->right_tangent;
    if (hole_index == ORCHARD) return planter_face(x, y);
    if (hole_index == STATION) return carriage_face(x, y);
    if (hole_index >= TIDEPOOL) return back_four_face(hole_index - TIDEPOOL, x, y);
    return NO_RAIL;
}

// A new shot can start in the subpixel gap where two cushion faces meet.
// Try both sides of the incoming line first, then rotate by 30 degrees to
// find a full step back onto the green. Every candidate uses the normal rails.
static uint8_t escape_joint(trajectory_t *path, uint8_t incoming) {
    uint8_t angle = incoming < 135 ? incoming + 45 : incoming - 135;
    for (uint8_t i = 0; i < 6; ++i) {
        heading(path, angle);
        if (rail_at(path->x + path->vx, path->y + path->vy) == NO_RAIL) return TRUE;
        heading(path, angle < 90 ? angle + 90 : angle - 90);
        if (rail_at(path->x + path->vx, path->y + path->vy) == NO_RAIL) return TRUE;
        angle = angle < 165 ? angle + 15 : angle - 165;
    }
    return FALSE;
}

// Preview and live play share the same one-pixel sweep, including the
// reverse at a joint when its second rail blocks the reflected step.
static uint8_t advance_ball(trajectory_t *path) {
    uint8_t tangent = rail_at(path->x + path->vx, path->y + path->vy);
    if (tangent != NO_RAIL) {
        uint8_t incoming = path->angle;
        int16_t outgoing = (int16_t)tangent - incoming;
        heading(path, outgoing < 0 ? outgoing + 180 : outgoing);
        if (rail_at(path->x + path->vx, path->y + path->vy) != NO_RAIL) {
            heading(path, incoming < 90 ? incoming + 90 : incoming - 90);
            if (rail_at(path->x + path->vx, path->y + path->vy) != NO_RAIL &&
                !escape_joint(path, incoming)) return TRUE;
        }
    }
    path->x += path->vx;
    path->y += path->vy;
    if (hole_index == ECLIPSE) {
        int16_t dx = (path->x >> 7) - 51, dy = (path->y >> 7) - 91;
        if (dx >= -4 && dx <= 4 && dy >= -4 && dy <= 4 && dx * dx + dy * dy <= 16) {
            // The inlet consumes one travel step. The exit preserves the shot heading.
            path->x = Q(110);
            path->y = Q(77);
        }
    }
    return tangent != NO_RAIL;
}

static uint8_t at_cup(const trajectory_t *path) {
    int16_t dx = (path->x >> 7) - hole->cup_x, dy = (path->y >> 7) - hole->cup_y;
    return dx >= -3 && dx <= 3 && dy >= -3 && dy <= 3 && dx*dx + dy*dy <= 9;
}

static void sight(void) {
    trajectory_t preview = ball;
    uint8_t visible = state == AIM || state == CHARGE;
    uint8_t available_banks = bank_read;
    uint8_t spacing = bank_read ? 16 : 5;
    for (uint8_t i = 1; i <= 6; i++) {
        for (uint8_t j = 0; j < spacing && visible; j++) {
            if (advance_ball(&preview)) {
                if (!available_banks) visible = FALSE;
                else --available_banks;
            }
            if (at_cup(&preview)) visible = FALSE;
        }
        if (visible) {
            position(&actors[i], preview.x >> 7, preview.y >> 7);
            actors[i].flags &= ~ACTOR_FLAG_HIDDEN;
        } else actors[i].flags |= ACTOR_FLAG_HIDDEN;
    }
}

static uint8_t update_bank_read(void) {
    uint8_t held = !!INPUT_UP;
    if (held == bank_read) return FALSE;
    bank_read = held;
    hud_dirty = 1;
    return TRUE;
}

static void aim_from_ball(uint8_t direction) {
    heading(&ball, direction);
    set_state(AIM);
    repeat = 0;
    sweep_frames = 0;
    power_level = 1;
    bank_read = !!INPUT_UP;
    position(&PLAYER, ball.x >> 7, ball.y >> 7);
    PLAYER.flags &= ~ACTOR_FLAG_HIDDEN;
    sight();
}

static void retee(void) {
    ball.x = Q(hole->tee_x);
    ball.y = Q(hole->tee_y);
    aim_from_ball(tee_angle);
}

static void take_stroke(void) {
    if (ball.x == Q(hole->tee_x) && ball.y == Q(hole->tee_y)) tee_angle = ball.angle;
    remaining = putt_lengths[power_level - 1];
    fraction = 0;
    if (strokes < UINT16_MAX) ++strokes;
    if (round_total < UINT16_MAX) ++round_total;
    play_contact(putter_tap);
    set_state(ROLL);
    sight();
}

// Sweep one pixel of travel at a time so rail and cup checks stay deterministic.
static void roll_pixel(void) {
    uint8_t bounced = advance_ball(&ball);
    if (at_cup(&ball)) {
        play_contact(cup_drop);
        fanfare_pending = TRUE;
        advance_requested = FALSE;
        set_state(WIN);
        PLAYER.flags |= ACTOR_FLAG_HIDDEN;
        scorecard[hole_index] = strokes;
        if (hole_index == COURSE_HOLES - 1) result_delay = 60;
        return;
    }
    if (bounced) play_contact(rail_knock);
    if (--remaining == 0) {
        aim_from_ball(direction_to_cup());
    }
}

void putting_init(void) BANKED {
    #define IN_SCENE(name) (current_scene.ptr == (void *)&name && current_scene.bank == BANK(name))
    if (IN_SCENE(scene_switchback)) hole_index = AQUEDUCT;
    else if (IN_SCENE(scene_orchard)) hole_index = ORCHARD;
    else if (IN_SCENE(scene_station)) hole_index = STATION;
    else if (IN_SCENE(scene_bandstand)) hole_index = BANDSTAND;
    else if (IN_SCENE(scene_tidepool)) hole_index = TIDEPOOL;
    else if (IN_SCENE(scene_pinball)) hole_index = PINBALL;
    else if (IN_SCENE(scene_lockgate)) hole_index = LOCKGATE;
    else if (IN_SCENE(scene_eclipse)) hole_index = ECLIPSE;
    else hole_index = MILL;
    hole = &course[hole_index];
    hole_pars[hole_index] = hole->par;
    tee_angle = hole->initial_angle;
    strokes = 0;
    invalidate_hud();
    if (hole_index == MILL) {
        memset(scorecard, 0, sizeof(scorecard));
        round_total = 0;
    }
    retee();
}

void putting_update(void) BANKED {
    if (state == SCORECARD) {
        if (park_results_update()) trigger_activate_at(hole->cup_x >> 3, hole->cup_y >> 3, TRUE);
        return;
    }
    if (state == WIN) {
        if (INPUT_A_PRESSED) advance_requested = TRUE;
        if (hole_index == COURSE_HOLES - 1 && result_delay && !--result_delay) advance_requested = TRUE;
        if (sfx_play_bank == SFX_STOP_BANK) {
            if (fanfare_pending) {
                fanfare_pending = FALSE;
                music_play_sfx(CURRENT_BANK, hole_jingle, MUSIC_CH_1 | MUSIC_CH_2 | MUSIC_CH_3 | MUSIC_CH_4,
                               MUSIC_SFX_PRIORITY_NORMAL);
            } else if (advance_requested) {
                advance_requested = FALSE;
                if (hole_index + 1 < COURSE_HOLES) trigger_activate_at(hole->cup_x >> 3, hole->cup_y >> 3, TRUE);
                else {
                    state = SCORECARD;
                    park_results_open(scorecard, round_total, hole_pars);
                    return;
                }
            }
        }
    } else if (INPUT_B_PRESSED) {
        retee();
    } else if (state == CHARGE) {
        if (INPUT_A && update_bank_read()) sight();
        if (!INPUT_A) take_stroke();
        else if (power_level < POWER_LEVELS) {
            // Use the LCD clock so meter artwork and long bank reads never
            // change how much physical button time a given strength takes.
            uint8_t held = (uint8_t)(sys_time - charge_start);
            uint8_t level = 1;
            if (held >= TAP_TICKS) level = 2u + (uint8_t)(held - TAP_TICKS) / LEVEL_TICKS;
            if (level > POWER_LEVELS) level = POWER_LEVELS;
            if (level != power_level) {
                power_level = level;
                hud_dirty = 1;
            }
        }
    } else if (state == AIM) {
        if (INPUT_SELECT_PRESSED) {
            clubhouse_guide(hole_index + 1);
            aim_from_ball(ball.angle);
            invalidate_hud();
            draw_hud();
            return;
        }
        uint8_t refresh_sight = update_bank_read();
        uint8_t turn = joy & (J_LEFT | J_RIGHT);
        if (turn == J_LEFT || turn == J_RIGHT) {
            if (joy_pressed & turn) sweep_frames = 0;
            else if (sweep_frames < 36) ++sweep_frames;
            if ((joy_pressed & turn) || !repeat) {
                uint8_t angle = ball.angle;
                if (turn == J_RIGHT) angle = angle == 179 ? 0 : angle+1;
                else angle = angle == 0 ? 179 : angle-1;
                // Leave room for a deliberate tap; a sustained hold then
                // eases from four frames per click to one at cruising speed.
                repeat = (joy_pressed & turn) ? 12 : (sweep_frames < 36 ? 3 : 0);
                heading(&ball, angle);
                refresh_sight = 1;
            } else repeat--;
        } else {
            repeat = 0;
            sweep_frames = 0;
        }
        if (refresh_sight) sight();
        if (INPUT_A_PRESSED) {
            charge_start = (uint8_t)sys_time;
            set_state(CHARGE);
        }
    } else if (state == ROLL) {
        uint16_t travel = fraction + remaining + 24;
        fraction = travel & 63;
        for (uint8_t i = travel>>6; i && state == ROLL; i--) roll_pixel();
        position(&PLAYER, ball.x >> 7, ball.y >> 7);
    }
    if (hud_dirty) draw_hud();
}
