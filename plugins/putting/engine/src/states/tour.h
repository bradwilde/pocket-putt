#ifndef POCKET_TOUR_H
#define POCKET_TOUR_H
#include <gb/gb.h>
#include "park_results.h"
extern uint8_t player_count, match_play, current_player, challenge;
extern char player_names[4][4];
extern uint8_t solo_name_set;
extern uint8_t ball_colors[4], holes_won[4], course_pars[18];
extern uint16_t totals[4], cards[4][18];
typedef struct {
    uint16_t rounds, holes, strokes, birdies, eagles, aces, wins, best[COURSE_COUNT * 3];
    uint8_t trophies, sound, intros, lighting, courses;
} tour_stats_t;
extern tour_stats_t career;
void tour_init(void) BANKED;
void tour_save(void) BANKED;
void tour_reset(void) BANKED;
void tour_score_hole(uint8_t h) BANKED;
void tour_finish(void) BANKED;
#endif
