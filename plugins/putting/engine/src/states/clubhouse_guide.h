#ifndef CLUBHOUSE_GUIDE_H
#define CLUBHOUSE_GUIDE_H
#include <gb/gb.h>

void clubhouse_restore_background(void) BANKED;

// Page zero contains controls. Each following page covers one hole.
void clubhouse_guide(uint8_t page) BANKED;
#endif
