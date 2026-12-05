#ifndef PARK_RESULTS_H
#define PARK_RESULTS_H

#include <gb/gb.h>

enum { SIDE_HOLES = 9, COURSE_HOLES = 18 };
enum { ROUND_FRONT, ROUND_BACK, ROUND_ALL };
enum { RESULTS_WAIT, RESULTS_REPLAY, RESULTS_MENU };
extern uint8_t round_mode;
#define ROUND_FIRST_HOLE (round_mode == ROUND_BACK ? SIDE_HOLES : 0)
#define ROUND_LAST_HOLE (round_mode == ROUND_FRONT ? SIDE_HOLES - 1 : COURSE_HOLES - 1)

void park_results_open(const uint16_t *scorecard, uint16_t total, const uint8_t *pars) BANKED;
uint8_t park_results_update(void) BANKED;

#endif
