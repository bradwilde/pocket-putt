#ifndef ROUND_HISTORY_H
#define ROUND_HISTORY_H

#include <gb/gb.h>

typedef struct {
    uint8_t course, mode, hard, count, match;
    char names[4][4];
    uint16_t scores[4];
    uint8_t wins[4];
} recent_round_t;

void history_append(const char *solo_name) BANKED;
void history_rename(const char *name) BANKED;
uint8_t history_read(uint8_t index, recent_round_t *out) BANKED;
uint16_t challenge_best(uint8_t index) BANKED;

#endif
