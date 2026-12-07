#ifndef LIVING_COURSE_H
#define LIVING_COURSE_H

#include <gb/gb.h>

// Light 0 = daylight, 1 = sunset, 2 = moonlight. Rebind after a scene load
// or a full-screen menu that replaces the background tiles.
void course_ambience_init(uint8_t hole_index, uint8_t light) BANKED;
// Step once per gameplay update. No sprite, input, physics or camera ownership.
void course_ambience_tick(void) BANKED;

#endif
