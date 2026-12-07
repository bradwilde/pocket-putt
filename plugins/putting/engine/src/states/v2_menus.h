#ifndef POCKET_V2_MENUS_H
#define POCKET_V2_MENUS_H
#include <gb/gb.h>

enum { PAUSE_RESUME, PAUSE_RESTART, PAUSE_QUIT };
// Load the course postcard with the display off for round selection.
void v2_course_background(void) BANKED;
void v2_course_card(void) BANKED;
void v2_players(void) BANKED;
void v2_clubhouse(void) BANKED;
void v2_audio(void) BANKED;
uint8_t v2_pause(uint8_t hole_index) BANKED;
#endif
