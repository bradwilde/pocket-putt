#ifndef CLUBHOUSE_GUIDE_H
#define CLUBHOUSE_GUIDE_H
#include <gb/gb.h>

// Page zero contains controls. Pages one through five cover the individual holes.
void clubhouse_guide(uint8_t page) BANKED;
#endif
