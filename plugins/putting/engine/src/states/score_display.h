#ifndef POCKET_DISPLAY_H
#define POCKET_DISPLAY_H
#include <gb/gb.h>
enum { AIM, CHARGE, ROLL, WIN, SCORECARD, DROP };
enum { POWER_LEVELS = 8 };
void paint_hud(uint8_t hole_index, uint8_t state, uint16_t strokes,
               uint8_t power_level, uint8_t bank_read, uint8_t scouting) BANKED;
void invalidate_hud(void) BANKED;
#endif
