#ifndef CELEBRATIONS_H
#define CELEBRATIONS_H

#include <gb/gb.h>

void celebrate_open(uint8_t par, uint16_t strokes) BANKED;
void celebrate_tick(void) BANKED;
void celebrate_close(void) BANKED;
void fireworks_open(void) BANKED;
void fireworks_tick(void) BANKED;
void podium_open(void) BANKED;
uint8_t podium_update(void) BANKED;

#endif
