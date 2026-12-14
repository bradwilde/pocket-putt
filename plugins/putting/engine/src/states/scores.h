#ifndef POCKET_SCORES_H
#define POCKET_SCORES_H

#include <gb/gb.h>

enum { RANK_COUNT = 5, INITIALS_COUNT = 3, COMBINED_COUNT = 2 * RANK_COUNT };
typedef struct {
    uint16_t total;
    char name[INITIALS_COUNT];
} record_t;

// The two halves contain Classic and Challenge in their saved order.
extern record_t records[COMBINED_COUNT];
extern uint8_t combined_order[COMBINED_COUNT], rank;
extern char initials[INITIALS_COUNT];
void load_records(void) BANKED;
void record_round(uint16_t total) BANKED;
void update_initials(void) BANKED;

#endif
