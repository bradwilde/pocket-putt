#ifndef PARK_RESULTS_H
#define PARK_RESULTS_H

#include <gb/gb.h>
void park_results_open(uint16_t first, uint16_t second, uint16_t total) BANKED;
uint8_t park_results_update(void) BANKED;

#endif
