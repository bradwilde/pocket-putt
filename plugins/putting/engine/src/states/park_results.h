#ifndef PARK_RESULTS_H
#define PARK_RESULTS_H

#include <gb/gb.h>
enum { COURSE_HOLES = 5 };
void park_results_open(const uint16_t *scorecard, uint16_t total) BANKED;
uint8_t park_results_update(void) BANKED;

#endif
