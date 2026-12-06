#ifndef POCKET_CHALLENGE_H
#define POCKET_CHALLENGE_H
#include <gb/gb.h>
enum { MILL_GATE, SLOPE, SAND, WATER, BRIDGE, TUNNEL, ROUGH, ROTOR };
typedef struct { uint8_t kind, x, y, exit_x, exit_y; } feature_t;
extern feature_t feature;
extern uint8_t phase;
void obstacle_open(uint8_t index) BANKED;
void obstacle_tick(void) BANKED;
void paint_ball(void) BANKED;
#endif
