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
#include "bankdata.h"
#include "camera.h"
#include "scroll.h"
#include "ui.h"
#include "data/scene_start.h"
#include "data/scene_switchback.h"
#include "data/scene_orchard.h"
#include "data/scene_station.h"
#include "data/scene_bandstand.h"
#include "data/scene_tidepool.h"
#include "data/scene_pinball.h"
#include "data/scene_lockgate.h"
#include "data/scene_eclipse.h"
#include "data/scene_viaduct.h"
#include "data/scene_apiary.h"
#include "data/scene_foundry.h"
#include "data/scene_quarry.h"
#include "data/scene_conservatory.h"
#include "data/scene_cascade.h"
#include "data/scene_sawmill.h"
#include "data/scene_lantern.h"
#include "data/scene_clubhouse.h"
#include "data/scene_magnolia01.h"
#include "data/scene_magnolia02.h"
#include "data/scene_magnolia03.h"
#include "data/scene_magnolia04.h"
#include "data/scene_magnolia05.h"
#include "data/scene_magnolia06.h"
#include "data/scene_magnolia07.h"
#include "data/scene_magnolia08.h"
#include "data/scene_magnolia09.h"
#include "data/scene_magnolia10.h"
#include "data/scene_magnolia11.h"
#include "data/scene_magnolia12.h"
#include "data/scene_magnolia13.h"
#include "data/scene_magnolia14.h"
#include "data/scene_magnolia15.h"
#include "data/scene_magnolia16.h"
#include "data/scene_magnolia17.h"
#include "data/scene_magnolia18.h"
#include "data/scene_pelican01.h"
#include "data/scene_pelican02.h"
#include "data/scene_pelican03.h"
#include "data/scene_pelican04.h"
#include "data/scene_pelican05.h"
#include "data/scene_pelican06.h"
#include "data/scene_pelican07.h"
#include "data/scene_pelican08.h"
#include "data/scene_pelican09.h"
#include "data/scene_pelican10.h"
#include "data/scene_pelican11.h"
#include "data/scene_pelican12.h"
#include "data/scene_pelican13.h"
#include "data/scene_pelican14.h"
#include "data/scene_pelican15.h"
#include "data/scene_pelican16.h"
#include "data/scene_pelican17.h"
#include "data/scene_pelican18.h"
#include "math.h"
#include "angles.inc"
#include "tour.h"
#include "score_display.h"
#include "celebrations.h"
#include "v2_menus.h"
#include "living_course.h"
#include "course_audio.h"
#include "challenge.h"
#include "shot_sounds.inc"
#include "hole_jingle.inc"
#include "park_results.h"
#include "clubhouse_guide.h"


enum { TICKS_PER_POWER_LEVEL = 12 };
static const uint8_t putt_lengths[POWER_LEVELS] = {30, 46, 64, 84, 104, 124, 144, 164};
#define Q(v) ((int16_t)((v) * 128))
#include "championship_rails.h"
#include "back_nine_rails.h"
#include "magnolia_rails.h"
#include "pelican_rails.h"

typedef struct {
    uint8_t tee_x, tee_y, cup_x, cup_y, initial_angle, par;
    uint8_t top, bottom;
    const rail_row_t *rows;
} hole_t;
enum { NO_RAIL = 255 };
enum { MILL, AQUEDUCT, ORCHARD, STATION, BANDSTAND, TIDEPOOL, PINBALL, LOCKGATE, ECLIPSE,
       VIADUCT, APIARY, FOUNDRY, QUARRY, GLASSHOUSE, CASCADE, SAWMILL, LANTERN, CLUBHOUSE };
static const hole_t courses[][COURSE_HOLES] = {{
#include "championship_info.inc"
#include "back_nine_info.inc"
}, {
#include "magnolia_info.inc"
}, {
#include "pelican_info.inc"
}};
static const hole_t *hole;
static uint8_t hole_index, rail_bank;
#define HOLE_SCENE(name) TO_FAR_PTR_T(scene_##name)
static const far_ptr_t hole_scenes[][COURSE_HOLES] = {{
    HOLE_SCENE(start), HOLE_SCENE(switchback), HOLE_SCENE(orchard), HOLE_SCENE(station),
    HOLE_SCENE(bandstand), HOLE_SCENE(tidepool), HOLE_SCENE(pinball), HOLE_SCENE(lockgate),
    HOLE_SCENE(eclipse), HOLE_SCENE(viaduct), HOLE_SCENE(apiary), HOLE_SCENE(foundry),
    HOLE_SCENE(quarry), HOLE_SCENE(conservatory), HOLE_SCENE(cascade), HOLE_SCENE(sawmill),
    HOLE_SCENE(lantern), HOLE_SCENE(clubhouse)
}, {
    HOLE_SCENE(magnolia01), HOLE_SCENE(magnolia02), HOLE_SCENE(magnolia03),
    HOLE_SCENE(magnolia04), HOLE_SCENE(magnolia05), HOLE_SCENE(magnolia06),
    HOLE_SCENE(magnolia07), HOLE_SCENE(magnolia08), HOLE_SCENE(magnolia09),
    HOLE_SCENE(magnolia10), HOLE_SCENE(magnolia11), HOLE_SCENE(magnolia12),
    HOLE_SCENE(magnolia13), HOLE_SCENE(magnolia14), HOLE_SCENE(magnolia15),
    HOLE_SCENE(magnolia16), HOLE_SCENE(magnolia17), HOLE_SCENE(magnolia18)
}, {
    HOLE_SCENE(pelican01), HOLE_SCENE(pelican02), HOLE_SCENE(pelican03),
    HOLE_SCENE(pelican04), HOLE_SCENE(pelican05), HOLE_SCENE(pelican06),
    HOLE_SCENE(pelican07), HOLE_SCENE(pelican08), HOLE_SCENE(pelican09),
    HOLE_SCENE(pelican10), HOLE_SCENE(pelican11), HOLE_SCENE(pelican12),
    HOLE_SCENE(pelican13), HOLE_SCENE(pelican14), HOLE_SCENE(pelican15),
    HOLE_SCENE(pelican16), HOLE_SCENE(pelican17), HOLE_SCENE(pelican18)
}};
extern uint8_t overlay_cut_scanline, return_to_round_menu;
static uint8_t finished, intro, penalty, sight_count;
typedef struct { int16_t x,y; uint8_t angle,tee; } lie_t;
static lie_t lies[4];
typedef struct {
    int16_t x, y, vx, vy;
    uint8_t angle, close_contacts, latched, grade;
    int16_t contact_x, contact_y;
} trajectory_t;
static trajectory_t ball;
static uint8_t tee_angle, state, remaining, fraction, repeat, sweep_frames, result_delay, hud_dirty;
static uint8_t power_level, charge_start, bank_read, scouting;
static uint8_t view_top;
enum { RAIL_CACHE_ROWS = 8, BALL_SCREEN_Y = 80 };
static rail_row_t rail_cache[RAIL_CACHE_ROWS];
static uint8_t rail_cache_top;
static uint8_t fanfare_pending, advance_requested;
static uint16_t strokes, round_total;
static void play_contact(const uint8_t *effect) {
    if (career.sound) music_play_sfx(CURRENT_BANK, effect, MUSIC_CH_2 | MUSIC_CH_4, MUSIC_SFX_PRIORITY_NORMAL);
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

static void draw_hud(void) {
    paint_hud(hole_index,state,strokes,power_level,bank_read,scouting);
    hud_dirty=0;
}
#include "challenge_physics.inc"

static void position(actor_t *actor, int16_t x, int16_t y) {
    actor->pos.x = PX_TO_SUBPX(x-3);
    actor->pos.y = PX_TO_SUBPX(y);
}

#include "championship_obstacles.inc"
#include "magnolia_obstacles.inc"
#include "pelican_obstacles.inc"

// An eight-row slice keeps the active contact data in WRAM. Ball and guide
// share the cache, fetching a new slice only when they cross its boundary.
static void cache_rails(uint8_t y) {
    uint8_t first = y - ((y - hole->top) & (RAIL_CACHE_ROWS - 1u));
    if (first > hole->bottom - (RAIL_CACHE_ROWS - 1u))
        first = hole->bottom - (RAIL_CACHE_ROWS - 1u);
    rail_cache_top = first;
    MemcpyBanked(rail_cache, hole->rows + (first - hole->top),
                 sizeof(rail_cache), rail_bank);
}

// Sample the same inset outline for both the sight and the ball.
static uint8_t rail_at(int16_t x, int16_t y) {
    if (y < Q(hole->top) || y > Q(hole->bottom)) return 0;
    uint8_t row_y = (uint16_t)y >> 7;
    if ((uint8_t)(row_y - rail_cache_top) >= RAIL_CACHE_ROWS) cache_rails(row_y);
    const rail_row_t *row = &rail_cache[row_y - rail_cache_top];
    uint8_t eighth = (y & 127) >> 4;
    if (x < row->left + row->left_slope * (int16_t)eighth) return row->left_tangent;
    if (x > row->right + row->right_slope * (int16_t)eighth) return row->right_tangent;
    if (course_id == COURSE_PELICAN) return pelican_face(hole_index, x, y);
    return course_id == COURSE_MAGNOLIA ? magnolia_face(hole_index, x, y) : championship_face(hole_index, x, y);
}

// Check every pixel of a candidate exit so a thin rim can never be skipped.
static uint8_t clear_heading(const trajectory_t *path, uint8_t clearance) {
    int16_t x = path->x, y = path->y;
    do {
        x += path->vx;
        y += path->vy;
        if (rail_at(x, y) != NO_RAIL) return FALSE;
    } while (--clearance);
    return TRUE;
}

// Try both sides of the incoming line, then rotate in thirty-degree steps.
static uint8_t escape_joint(trajectory_t *path, uint8_t incoming, uint8_t clearance) {
    uint8_t angle = incoming < 135 ? incoming + 45 : incoming - 135;
    for (uint8_t i = 0; i < 6; ++i) {
        heading(path, angle);
        if (clear_heading(path, clearance)) return TRUE;
        heading(path, angle < 90 ? angle + 90 : angle - 90);
        if (clear_heading(path, clearance)) return TRUE;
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
                !escape_joint(path, incoming, 1)) return TRUE;
        }
        // At a shallow junction two legal reflections can ping-pong between
        // adjacent subpixels. Eight contacts within six pixels identify the
        // small pocket. A normal bank has already left it by the next hit.
        int16_t dx = path->x - path->contact_x, dy = path->y - path->contact_y;
        if (!path->close_contacts || dx < -Q(6) || dx > Q(6) || dy < -Q(6) || dy > Q(6)) {
            path->contact_x = path->x;
            path->contact_y = path->y;
            path->close_contacts = 1;
        } else if (++path->close_contacts == 8) {
            uint8_t reflected = path->angle;
            if (!escape_joint(path, incoming, 8)) {
                uint8_t offset = incoming < 173 ? incoming + 7 : incoming - 173;
                if (!escape_joint(path, offset, 8)) heading(path, reflected);
            }
            path->close_contacts = 0;
        }
    }
    path->x += path->vx;
    path->y += path->vy;
    if (course_id == COURSE_PARK && (hole_index == ECLIPSE || hole_index == QUARRY)) {
        uint8_t quarry = hole_index == QUARRY;
        int16_t dx = (path->x >> 7) - (quarry ? QUARRY_INLET_X : CHAMP_INLET_X);
        int16_t dy = (path->y >> 7) - (quarry ? QUARRY_INLET_Y : CHAMP_INLET_Y);
        if (dx >= -4 && dx <= 4 && dy >= -4 && dy <= 4 && dx * dx + dy * dy <= 16) {
            path->close_contacts = 0;
            // The inlet consumes one travel step. The exit preserves the shot heading.
            path->x = quarry ? Q(QUARRY_OUTLET_X) : Q(CHAMP_OUTLET_X);
            path->y = quarry ? Q(QUARRY_OUTLET_Y) : Q(CHAMP_OUTLET_Y);
        }
    }
    return tangent != NO_RAIL;
}

static uint8_t at_cup(const trajectory_t *path) {
    int16_t dx = (path->x >> 7) - hole->cup_x, dy = (path->y >> 7) - hole->cup_y;
    return dx >= -3 && dx <= 3 && dy >= -3 && dy <= 3 && dx*dx + dy*dy <= 9;
}

static void charge_power_at(uint8_t tick) {
    if (power_level == POWER_LEVELS) return;
    uint8_t held = (uint8_t)(tick - charge_start);
    uint8_t level = 1u + held / TICKS_PER_POWER_LEVEL;
    if (level > POWER_LEVELS) level = POWER_LEVELS;
    if (level != power_level) {
        power_level = level;
        hud_dirty = 1;
    }
}

enum { BANK_SPACING = 16, NEAR_SPACING = 5, SIGHT_STEPS_PER_FRAME = 6 };
static trajectory_t sight_path, approach;
static uint8_t sight_dot, sight_gap, sight_spacing, sight_banks;
static uint8_t approach_dot, approach_gap, approach_banks, approach_phase;
static uint8_t sight_range, approach_range;

// Keep the last reachable pixel eligible for a dot, just as for a putt.
static inline uint8_t apply_drag(uint8_t energy, uint8_t effect) {
    if (effect==LONG_GRASS && energy>1) return energy-1;
    if (effect==DEEP_SAND) return energy>3 ? energy-3 : 1;
    return energy;
}

static void hide_sight(uint8_t first) {
    for (uint8_t i = first; i <= sight_count; i++) actors[i].flags |= ACTOR_FLAG_HIDDEN;
}

// A reflected line can take several ticks to compute. Publish its tail
// in one sprite update so dots from two different bounces never mix.
static uint8_t pending_x[7], pending_y[7];
static void finish_sight(void) {
    // Even a clipped bank can have a useful short segment. Slot zero
    // holds an actual point before the second rail, cup or water.
    if (sight_dot==1 && bank_read && sight_gap<=BANK_SPACING-SIGHT_STEPS_PER_FRAME) {
        position(&actors[1], pending_x[0], pending_y[0]);
        actors[1].flags &= ~ACTOR_FLAG_HIDDEN;
        sight_dot=2;
    } else if (approach_dot) {
        for (uint8_t i=approach_dot; i<sight_dot; ++i) {
            position(&actors[i], pending_x[i], pending_y[i]);
            actors[i].flags &= ~ACTOR_FLAG_HIDDEN;
        }
    }
    hide_sight(sight_dot);
    sight_dot = sight_count + 1;
}

static void trace_sight(uint8_t steps) {
    while (sight_dot <= sight_count && steps--) {
        // Save the last step before entering the obstacle. The one-pixel
        // margin covers the next advance, including a diagonal approach.
        if (challenge && !approach_dot &&
            (uint16_t)((sight_path.y >> 7) - feature.y + 9) < 18u &&
            (uint16_t)((sight_path.x >> 7) - feature.x + 13) < 26u) {
            approach = sight_path;
            approach_dot = sight_dot;
            approach_gap = sight_gap;
            approach_banks = sight_banks;
            approach_range = sight_range;
            approach_phase = phase;
        }
        uint8_t bounced = advance_ball(&sight_path);
        if (challenge) {
            uint8_t effect=contact(&sight_path, approach_dot ? approach_phase : phase);
            if (effect==SPLASH) { finish_sight(); return; }
            if (effect==REBOUND) bounced=TRUE;
            // A nearby tunnel can put the entire bank line offscreen.
            // Keep a point on the incoming path before drawing the exit.
            if (effect==TRANSFERRED && bank_read && sight_dot==1 &&
                sight_gap<=BANK_SPACING-SIGHT_STEPS_PER_FRAME) {
                pending_x[1]=pending_x[0];
                pending_y[1]=pending_y[0];
                sight_dot=2;
            }
            sight_range=apply_drag(sight_range,effect)-1;
        }
        if ((bounced && !sight_banks) || at_cup(&sight_path)) {
            finish_sight();
            return;
        }
        if (bounced) --sight_banks;
        if (!--sight_gap) {
            if (!bank_read) sight_banks = 0;
            if (approach_dot) {
                pending_x[sight_dot] = sight_path.x >> 7;
                pending_y[sight_dot] = sight_path.y >> 7;
            } else {
                position(&actors[sight_dot], sight_path.x >> 7, sight_path.y >> 7);
                actors[sight_dot].flags &= ~ACTOR_FLAG_HIDDEN;
            }
            ++sight_dot;
            if (sight_dot>sight_count && approach_dot) finish_sight();
            sight_gap = sight_spacing;
        } else if (sight_dot==1 && sight_gap==BANK_SPACING-SIGHT_STEPS_PER_FRAME) {
            pending_x[0]=sight_path.x >> 7;
            pending_y[0]=sight_path.y >> 7;
        }
        if (!sight_range && sight_dot<=sight_count) { finish_sight(); return; }
    }
}

// A moving feature holds a pose for nine ticks. A cached refresh must
// fit its longest possible tail (five 16px gaps) inside that window.
static void continue_sight(void) {
    uint8_t moving = approach_dot && (feature.kind==MILL_GATE ||
                     feature.kind==ROTOR || feature.kind==BRIDGE);
    trace_sight(moving ? 10 : SIGHT_STEPS_PER_FRAME);
}

static void sight(void) {
    if (state != AIM && state != CHARGE) {
        hide_sight(1);
        sight_dot = sight_count + 1;
        return;
    }
    approach_dot = 0;
    sight_path = ball;
    sight_range = putt_lengths[POWER_LEVELS-1];
    // If a rail is closer than the first near dot, follow the actual
    // rebound instead of leaving the player with no direction cue.
    // Near mode loses this allowance as soon as its first dot is drawn.
    sight_banks = 1;
    sight_spacing = bank_read ? BANK_SPACING : NEAR_SPACING;
    sight_gap = sight_spacing;
    sight_dot = 1;
    // Limit the time between input polls on detailed shores and Challenge
    // greens, where every preview pixel must also sample the obstacles.
    uint8_t short_batch = state == CHARGE || hud_dirty || challenge || course_id == COURSE_PELICAN;
    if (short_batch || bank_read) {
        hide_sight(1);
        trace_sight(short_batch ? SIGHT_STEPS_PER_FRAME : BANK_SPACING);
        // A fast turn starts a fresh line each tick. On a six-step budget
        // the first 16px bank dot would never appear. Show the last tested
        // point until the regular markers replace it. A stop at the cup,
        // water or the next rail has already terminated the trace.
        if (sight_dot == 1) {
            position(&actors[1], sight_path.x >> 7, sight_path.y >> 7);
            actors[1].flags &= ~ACTOR_FLAG_HIDDEN;
        } else if (approach_dot == 1 && !bank_read && sight_dot == 2) {
            // A nearby obstacle can defer even the first 5px near dot.
            position(&actors[1], pending_x[1], pending_y[1]);
            actors[1].flags &= ~ACTOR_FLAG_HIDDEN;
        }
    } else trace_sight(sight_count * NEAR_SPACING);
}

static uint8_t update_bank_read(void) {
    uint8_t held = !!INPUT_DOWN;
    if (held == bank_read) return FALSE;
    bank_read = held;
    hud_dirty = 1;
    return TRUE;
}

static void aim_from_ball(uint8_t direction) {
    heading(&ball, direction);
    ball.close_contacts = ball.latched = ball.grade = 0;
    set_state(AIM);
    repeat = 0;
    sweep_frames = 0;
    power_level = 1;
    bank_read = !!INPUT_DOWN;
    position(&PLAYER, ball.x >> 7, ball.y >> 7);
    PLAYER.flags &= ~ACTOR_FLAG_HIDDEN;
    sight();
}

// GB Studio scrolls the terrain and all world actors from this camera. Leave
// an extra eight pixels above the ball for the two-row scoreboard.
static void update_view(uint8_t snap) {
    uint8_t look = state == AIM && INPUT_UP && scroll_y_max;
    if (look != scouting) {
        scouting = look;
        hud_dirty = TRUE;
    }
    int16_t target = ((look || intro>1) ? hole->cup_y : (ball.y >> 7)) - BALL_SCREEN_Y;
    if (target < 0) target = 0;
    if (target > (int16_t)scroll_y_max) target = scroll_y_max;
    if (intro == 1 && target == view_top) intro=0;
    int16_t delta = target - view_top;
    if (!snap) {
        if (intro==1 && delta>4) delta=4;
        else if (intro==1 && delta< -4) delta=-4;
        else if (delta > 3) delta = 3;
        else if (delta < -3) delta = -3;
    }
    view_top += delta;
    camera_y = PX_TO_SUBPX(view_top + SCREEN_HEIGHT_HALF);
}

static void retee(void) {
    ball.x = Q(hole->tee_x);
    ball.y = Q(hole->tee_y);
    aim_from_ball(tee_angle);
    update_view(TRUE);
}

static void count_shot(void) {
    if (strokes < UINT16_MAX) ++strokes;
    if (round_total < UINT16_MAX) ++round_total;
    cards[current_player][hole_index]=strokes;
    totals[current_player]=round_total;
}

static void next_player(void) {
    do {
        if (++current_player==player_count) current_player=0;
    } while (finished & (1u<<current_player));
    lie_t *lie=&lies[current_player];
    ball.x=lie->x;
    ball.y=lie->y;
    tee_angle=lie->tee;
    strokes=cards[current_player][hole_index];
    round_total=totals[current_player];
    paint_ball();
    aim_from_ball(lie->angle);
    update_view(TRUE);
}
static void stop_ball(uint8_t water) {
    lie_t *lie=&lies[current_player];
    if (water) {
        count_shot();
        // Keep the penalty on the golfer who earned it before handing over.
        penalty=45;
        play_contact(splash_sound);
        set_state(DROP);
        PLAYER.flags |= ACTOR_FLAG_HIDDEN;
        return;
    } else {
        lie->x=ball.x; lie->y=ball.y;
        lie->angle=direction_to_cup();
        lie->tee=tee_angle;
    }
    next_player();
}

static void take_stroke(void) {
    if (ball.x == Q(hole->tee_x) && ball.y == Q(hole->tee_y)) tee_angle = ball.angle;
    remaining = putt_lengths[power_level - 1];
    fraction = 0;
    penalty=0;
    lies[current_player].x=ball.x;
    lies[current_player].y=ball.y;
    lies[current_player].angle=ball.angle;
    lies[current_player].tee=tee_angle;
    count_shot();
    play_contact(putter_tap);
    set_state(ROLL);
    sight();
}

// Sweep one pixel of travel at a time so rail and cup checks stay deterministic.
static void roll_pixel(void) {
    uint8_t bounced = advance_ball(&ball);
    if (challenge) {
        uint8_t effect=contact(&ball, phase);
        if (effect==SPLASH) { stop_ball(TRUE); return; }
        if (effect==REBOUND) bounced=TRUE;
        remaining=apply_drag(remaining,effect);
    }
    if (at_cup(&ball)) {
        course_audio_stop();
        play_contact(cup_drop);
        fanfare_pending = career.sound;
        advance_requested = FALSE;
        set_state(WIN);
        PLAYER.flags |= ACTOR_FLAG_HIDDEN;
        finished |= 1u<<current_player;
        // The ribbon alone uses all ten sprites on a scanline. Park the
        // hazard (including the far tunnel mouth) until the handoff.
        for (uint8_t i=sight_count+1; i<=6; ++i) actors[i].flags |= ACTOR_FLAG_HIDDEN;
        celebrate_open(hole->par,strokes);
        // Wait for A between players even on the final green. Otherwise a
        // late acknowledgement can charge the next golfer's ball.
        result_delay = (hole_index == ROUND_LAST_HOLE && finished == (1u<<player_count)-1u) ? 60 : 0;
        // Commit the final card as the last ball drops. Even the victory
        // ribbon and fanfare are safe points to switch off the handheld.
        if (result_delay) {
            tour_score_hole(hole_index);
            tour_finish();
        }
        return;
    }
    if (bounced) play_contact(rail_knock);
    if (--remaining == 0) {
        stop_ball(FALSE);
    }
}

void putting_init(void) BANKED {
    const far_ptr_t *scenes = hole_scenes[course_id];
    for (hole_index = 0; hole_index < COURSE_HOLES - 1; ++hole_index) {
        if (current_scene.bank == scenes[hole_index].bank &&
            current_scene.ptr == scenes[hole_index].ptr) break;
    }
    if (course_id == COURSE_PELICAN)
        rail_bank = hole_index < SIDE_HOLES ? BANK(pelican_front_rails) : BANK(pelican_back_rails);
    else if (course_id == COURSE_MAGNOLIA)
        rail_bank = hole_index < SIDE_HOLES ? BANK(magnolia_front_rails) : BANK(magnolia_back_rails);
    else
        rail_bank = hole_index < SIDE_HOLES ? BANK(championship_rails) : BANK(back_nine_rails);
    hole = &courses[course_id][hole_index];
    cache_rails(hole->tee_y);
    camera_settings = CAMERA_UNLOCKED;
    camera_x = PX_TO_SUBPX(SCREEN_WIDTH_HALF);
    scouting = FALSE;
    for (uint8_t i = 1; i <= 6; ++i) {
        actors[i].flags &= ~ACTOR_FLAG_PINNED;
        actors[i].flags |= ACTOR_FLAG_PERSISTENT;
    }
    if (hole_index==ROUND_FIRST_HOLE) tour_reset();
    current_player=finished=intro=penalty=0;
    course_pars[hole_index] = hole->par;
    for (uint8_t i=0; i<player_count; ++i) {
        lies[i].x=Q(hole->tee_x); lies[i].y=Q(hole->tee_y);
        lies[i].angle=lies[i].tee=hole->initial_angle;
    }
    round_total=totals[0];
    paint_ball();
    sight_count=6;
    if (challenge) {
        obstacle_open(hole_index);
        sight_count=feature.kind==TUNNEL ? 4 : 5;
    }
    course_ambience_init(hole_index,career.lighting);
    course_audio_init(hole_index);
    tee_angle = hole->initial_angle;
    strokes = 0;
    invalidate_hud();
    if (career.intros && scroll_y_max) intro=12;
    retee();
    draw_hud();
}

// The two-row window persists across scenes. Full-screen menus reuse its
// tile slots for art, so retire it on both the scorecard and pause-quit paths.
static void hide_hud(void) {
    ui_set_pos(0, MENU_CLOSED_Y);
    overlay_cut_scanline = 150;
}

// Every round-ending scene already owns GB Studio scripts for both replay
// points and the menu. Reuse those scripts when pausing on an earlier green.
static void round_action(uint8_t action) {
    if (action==RESULTS_WAIT) return;
    uint8_t target = action==RESULTS_MENU ? 2 : (round_mode==ROUND_BACK ? 1 : 0);
    if (action==RESULTS_MENU) {
        hide_hud();
        return_to_round_menu=TRUE;
    }
    if (hole_index!=ROUND_LAST_HOLE) {
        far_ptr_t dest=hole_scenes[course_id][ROUND_LAST_HOLE], ptr;
        const scene_t *scene=dest.ptr;
        ReadBankedFarPtr(&ptr,(const uint8_t *)&scene->triggers,dest.bank);
        triggers_len=ReadBankedUBYTE(&scene->n_triggers,dest.bank);
        MemcpyBanked(triggers,ptr.ptr,sizeof(trigger_t)*triggers_len,ptr.bank);
    }
    trigger_activate_at(target,0,TRUE);
}

void putting_update(void) BANKED {
    if (state == SCORECARD) {
        round_action(player_count>1 ? podium_update() : park_results_update());
        return;
    }
    course_ambience_tick();
    if (state != WIN) course_audio_tick();
    if (intro) {
        if (joy) { intro=0; update_view(TRUE); }
        else if (intro>1) --intro;
    }
    if (state==DROP) {
        if (!--penalty || INPUT_A_PRESSED) {
            penalty=0;
            next_player();
            draw_hud();
        }
        return;
    }
    if (challenge && state!=WIN) {
        obstacle_tick();
        // Holding Down or A must not freeze a moving gate's prediction.
        // Finish the current batch before refreshing only the affected
        // dots, even if the phase changed while a long line was forming.
        if ((state==AIM || state==CHARGE) && approach_dot &&
            approach_phase!=phase && sight_dot>sight_count) {
            sight_path = approach;
            sight_dot = approach_dot;
            sight_gap = approach_gap;
            sight_banks = approach_banks;
            sight_range = approach_range;
            approach_phase = phase;
        }
    }
    if (state == WIN) {
        celebrate_tick();
        if (INPUT_A_PRESSED) advance_requested = TRUE;
        if (hole_index == ROUND_LAST_HOLE && result_delay && !--result_delay) advance_requested = TRUE;
        if (sfx_play_bank == SFX_STOP_BANK) {
            if (fanfare_pending) {
                fanfare_pending = FALSE;
                music_play_sfx(CURRENT_BANK, course_id==COURSE_PARK ? hole_jingle : course_id==COURSE_MAGNOLIA ? magnolia_jingle : pelican_jingle, MUSIC_CH_1 | MUSIC_CH_2 | MUSIC_CH_3 | MUSIC_CH_4,
                               MUSIC_SFX_PRIORITY_NORMAL);
            } else if (advance_requested) {
                advance_requested = FALSE;
                celebrate_close();
                if (finished != (1u<<player_count)-1u) {
                    for (uint8_t i=sight_count+1; i<=6; ++i) actors[i].flags &= ~ACTOR_FLAG_HIDDEN;
                    next_player();
                    draw_hud();
                    return;
                }
                if (hole_index < ROUND_LAST_HOLE) {
                    tour_score_hole(hole_index);
                    trigger_activate_at(hole->cup_x >> 3, hole->cup_y >> 3, TRUE);
                } else {
                    state = SCORECARD;
                    // Results screens own the background map, starting at row
                    // zero. Resolve the last terrain scroll before replacing it.
                    hide_hud();
                    camera_y = PX_TO_SUBPX(SCREEN_HEIGHT_HALF);
                    scroll_update();
                    pending_w_i = pending_h_i = 0;
                    for (uint8_t i=1;i<=6;++i) actors[i].flags |= ACTOR_FLAG_HIDDEN;
                    if (player_count>1) podium_open();
                    else park_results_open(cards[0], totals[0], course_pars);
                    return;
                }
            }
        }
    } else if (INPUT_B_PRESSED && (state!=ROLL || (player_count==1 && !challenge))) {
        retee();
    } else if (state == CHARGE) {
        if (!INPUT_A) take_stroke();
        else {
            charge_power_at((uint8_t)sys_time);
            if (update_bank_read()) sight();
            else continue_sight();
        }
    } else if (state == AIM) {
        if (INPUT_SELECT_PRESSED || INPUT_START_PRESSED) {
            if (INPUT_START_PRESSED) {
                uint8_t action=v2_pause(hole_index);
                if (action!=PAUSE_RESUME) {
                    course_audio_stop();
                    round_action(action==PAUSE_RESTART ? RESULTS_REPLAY : RESULTS_MENU);
                    return;
                }
            } else clubhouse_guide(hole_index + 1);
            course_ambience_init(hole_index,career.lighting);
            paint_ball();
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
        if (INPUT_A_PRESSED && !(scroll_y_max && INPUT_UP)) {
            // Timestamp the press before tracing a simultaneous bank sight.
            charge_start = (uint8_t)sys_time;
            // A player can start charging as soon as they release Look. Put
            // the ball back in view before accepting that first charge frame.
            update_view(TRUE);
            set_state(CHARGE);
        }
        if (refresh_sight) sight();
        else if (state == AIM) continue_sight();
    } else if (state == ROLL) {
        uint16_t travel = fraction + remaining + 24;
        fraction = travel & 63;
        for (uint8_t i = travel>>6; i && state == ROLL; i--) roll_pixel();
        position(&PLAYER, ball.x >> 7, ball.y >> 7);
    }
    update_view(FALSE);
    if (hud_dirty) draw_hud();
}
