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
#include "math.h"
#include "angles.inc"
#include "hud.inc"
#include "shot_sounds.inc"
#include "hole_jingle.inc"
#include "park_results.h"

enum { AIM, CHARGE, ROLL, WIN, SCORECARD };
enum { FULL_LENGTH = 164, SHORT_LENGTH = 30, FULL_HOLD_FRAMES = 18 };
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

typedef struct {
    uint8_t tee_x, tee_y, cup_x, cup_y, initial_angle, par;
    uint8_t top, bottom;
    const rail_row_t *rows;
} hole_t;
enum { NO_RAIL = 255 };
enum { MILL, AQUEDUCT, ORCHARD, STATION, BANDSTAND };
static const hole_t course[COURSE_HOLES] = {
    {69, 129, 134, 44, 154, 2, 29, 135, mill_rows},
    {93, 126, 41, 42, 119, 3, 32, 133, aqueduct_rows},
    {49, 119, 84, 47, 148, 2, 30, 132, orchard_rows},
    {93, 119, 76, 46, 128, 2, 31, 132, station_rows},
    {64, 36, 75, 123, 41, 3, 29, 134, bandstand_rows}
};
static const hole_t *hole;
static uint8_t hole_index;
static uint16_t scorecard[COURSE_HOLES];
static int16_t bx, by, vx, vy;
static uint8_t angle, tee_angle, roll_angle, state, remaining, fraction, repeat, hold_frames, hud_dirty;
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

static void heading(uint8_t direction) {
    vx = sine(direction >= 135 ? direction - 135 : direction + 45);
    vy = sine(direction);
}

// At a new lie, face the pin. Minimise the cross product in the first
// quadrant, then reflect the heading into the ball-to-cup quadrant.
static uint8_t direction_to_cup(void) {
    int16_t dx = hole->cup_x - (bx >> 7), dy = hole->cup_y - (by >> 7);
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

// Sample the same inset outline for both the sight and the ball.
static uint8_t rail_at(int16_t x, int16_t y) {
    if (y < Q(hole->top) || y > Q(hole->bottom)) return 0;
    const rail_row_t *row = &hole->rows[(y >> 7) - hole->top];
    uint8_t eighth = (y & 127) >> 4;
    if (x < row->left + row->left_slope * (int16_t)eighth) return row->left_tangent;
    if (x > row->right + row->right_slope * (int16_t)eighth) return row->right_tangent;
    if (hole_index == ORCHARD) return planter_face(x, y);
    if (hole_index == STATION) return carriage_face(x, y);
    return NO_RAIL;
}

static void sight(void) {
    int16_t x = bx, y = by;
    uint8_t visible = state == AIM || state == CHARGE;
    for (uint8_t i = 1; i <= 6; i++) {
        for (uint8_t j = 0; j < 5 && visible; j++) {
            x += vx; y += vy;
            if (rail_at(x,y) != NO_RAIL) visible = 0;
        }
        if (visible) {
            position(&actors[i], x>>7, y>>7);
            actors[i].flags &= ~ACTOR_FLAG_HIDDEN;
        } else actors[i].flags |= ACTOR_FLAG_HIDDEN;
    }
}

static void aim_from_ball(void) {
    heading(angle);
    set_state(AIM);
    repeat = 0;
    position(&PLAYER, bx >> 7, by >> 7);
    PLAYER.flags &= ~ACTOR_FLAG_HIDDEN;
    sight();
}

static void retee(void) {
    bx = Q(hole->tee_x);
    by = Q(hole->tee_y);
    angle = tee_angle;
    aim_from_ball();
}

static void take_stroke(void) {
    if (bx == Q(hole->tee_x) && by == Q(hole->tee_y)) tee_angle = angle;
    roll_angle = angle;
    remaining = hold_frames >= FULL_HOLD_FRAMES ? FULL_LENGTH : SHORT_LENGTH;
    fraction = 0;
    if (strokes < UINT16_MAX) ++strokes;
    if (round_total < UINT16_MAX) ++round_total;
    play_contact(putter_tap);
    set_state(ROLL);
    sight();
}

// Directions advance by two degrees per click. A reflection in face angle T
// has direction 2*T - incoming, hence T - roll_angle in these table units.
static uint8_t move_ball(void) {
    uint8_t tangent = rail_at(bx + vx, by + vy);
    if (tangent != NO_RAIL) {
        uint8_t incoming = roll_angle;
        int16_t outgoing = (int16_t)tangent - incoming;
        roll_angle = outgoing < 0 ? outgoing + 180 : outgoing;
        heading(roll_angle);
        if (rail_at(bx + vx, by + vy) != NO_RAIL) {
            // At a joint the second rail can block the reflected step.
            roll_angle = incoming < 90 ? incoming + 90 : incoming - 90;
            heading(roll_angle);
            if (rail_at(bx + vx, by + vy) != NO_RAIL) return TRUE;
        }
    }
    bx += vx;
    by += vy;
    return tangent != NO_RAIL;
}

// Sweep one pixel of travel at a time so rail and cup checks stay deterministic.
static void roll_pixel(void) {
    uint8_t bounced = move_ball();
    int16_t dx = (bx>>7)-hole->cup_x, dy = (by>>7)-hole->cup_y;
    if (dx >= -3 && dx <= 3 && dy >= -3 && dy <= 3 && dx*dx + dy*dy <= 9) {
        play_contact(cup_drop);
        fanfare_pending = TRUE;
        advance_requested = FALSE;
        set_state(WIN);
        PLAYER.flags |= ACTOR_FLAG_HIDDEN;
        scorecard[hole_index] = strokes;
        if (hole_index == COURSE_HOLES - 1) hold_frames = 60;
        return;
    }
    if (bounced) play_contact(rail_knock);
    if (--remaining == 0) {
        angle = direction_to_cup();
        aim_from_ball();
    }
}

void putting_init(void) BANKED {
    #define IN_SCENE(name) (current_scene.ptr == (void *)&name && current_scene.bank == BANK(name))
    if (IN_SCENE(scene_switchback)) hole_index = AQUEDUCT;
    else if (IN_SCENE(scene_orchard)) hole_index = ORCHARD;
    else if (IN_SCENE(scene_station)) hole_index = STATION;
    else if (IN_SCENE(scene_bandstand)) hole_index = BANDSTAND;
    else hole_index = MILL;
    hole = &course[hole_index];
    tee_angle = hole->initial_angle;
    strokes = 0;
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
        if (hole_index == COURSE_HOLES - 1 && hold_frames && !--hold_frames) advance_requested = TRUE;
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
                    park_results_open(scorecard, round_total);
                    return;
                }
            }
        }
    } else if (INPUT_B_PRESSED) {
        retee();
    } else if (state == CHARGE) {
        if (!INPUT_A) take_stroke();
        else if (hold_frames < FULL_HOLD_FRAMES && ++hold_frames == FULL_HOLD_FRAMES) hud_dirty = 1;
    } else if (state == AIM) {
        uint8_t turn = joy & (J_LEFT | J_RIGHT);
        if (turn == J_LEFT || turn == J_RIGHT) {
            if ((joy_pressed & turn) || !repeat) {
                if (turn == J_RIGHT) angle = angle == 179 ? 0 : angle+1;
                else angle = angle == 0 ? 179 : angle-1;
                repeat = (joy_pressed & turn) ? 16 : 5;
                heading(angle);
                sight();
            } else repeat--;
        } else repeat = 0;
        if (INPUT_A_PRESSED) {
            hold_frames = 1;
            set_state(CHARGE);
        }
    } else if (state == ROLL) {
        uint16_t travel = fraction + remaining + 24;
        fraction = travel & 63;
        for (uint8_t i = travel>>6; i && state == ROLL; i--) roll_pixel();
        position(&PLAYER, bx>>7, by>>7);
    }
    if (hud_dirty) draw_hud();
}
