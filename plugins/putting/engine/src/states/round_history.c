#pragma bank 255

#include <gb/cgb.h>
#include <string.h>
#include "system.h"
#include "bankdata.h"
#include "tour.h"
#include "round_history.h"

enum { HISTORY_LIMIT = 10, BEST_COUNT = COURSE_COUNT * 3, HISTORY_TAG = 0xd7 };

// Two independent snapshots in bank 3, beyond the 2.1 career at 0xac00.
// Only the selected address is cached in WRAM. The cards stay in SRAM.
typedef struct {
    uint8_t tag, version, serial, count;
    uint16_t best[BEST_COUNT];
    recent_round_t rounds[HISTORY_LIMIT];
    uint16_t check;
} history_save_t;
static volatile history_save_t *const slots = (volatile history_save_t *)0xad00;
static volatile history_save_t *active;
static uint8_t loaded;

static uint16_t checksum(const volatile history_save_t *save) {
    const volatile uint8_t *p = &save->serial;
    const volatile uint8_t *end = (const volatile uint8_t *)&save->check;
    uint8_t sum = 0, weighted = 0;
    while (p != end) {
        sum += *p++;
        weighted += sum;
    }
    return ((uint16_t)weighted << 8) | sum;
}

static uint8_t valid(const volatile history_save_t *save) {
    if (save->tag != HISTORY_TAG || save->version != 1 ||
        !save->count || save->count > HISTORY_LIMIT || save->check != checksum(save))
        return FALSE;
    for (uint8_t i = 0; i < save->count; ++i) {
        const volatile recent_round_t *round = &save->rounds[i];
        if (round->course >= COURSE_COUNT || round->mode > ROUND_ALL ||
            round->hard > 1 || round->match > 1 || !round->count || round->count > 4)
            return FALSE;
        uint8_t holes = round->mode == ROUND_ALL ? COURSE_HOLES : SIDE_HOLES;
        for (uint8_t p = 0; p < round->count; ++p) {
            if (round->scores[p] < holes || round->wins[p] > holes || round->names[p][3])
                return FALSE;
            for (uint8_t j = 0; j < 3; ++j)
                if (round->names[p][j] < 'A' || round->names[p][j] > 'Z') return FALSE;
        }
    }
    return TRUE;
}

static uint8_t open_history(void) {
    uint8_t previous = _current_ram_bank;
    SWITCH_RAM_BANK(3, RAM_BANKS_ONLY);
    if (!loaded) {
        if (valid(slots)) active = slots;
        if (valid(slots + 1) && (!active || (uint8_t)(slots[1].serial - active->serial) == 1))
            active = slots + 1;
        loaded = TRUE;
    }
    return previous;
}

// An append shifts the old cards down one place. Renaming copies them in
// place so that it never creates a second entry or evicts the oldest round.
static volatile history_save_t *begin_write(uint8_t shift) {
    volatile history_save_t *next = active == slots ? slots + 1 : slots;
    next->tag = 0;
    if (active) {
        next->serial = active->serial + 1;
        next->count = active->count;
        memcpy((void *)next->best, (const void *)active->best, sizeof(next->best));
        memcpy((void *)(next->rounds + shift), (const void *)active->rounds,
               (HISTORY_LIMIT - shift) * sizeof(recent_round_t));
    } else {
        memset((void *)next, 0, sizeof(*next));
    }
    next->version = 1;
    return next;
}

static void commit(volatile history_save_t *next) {
    next->check = checksum(next);
    next->tag = HISTORY_TAG;
    active = next;
}

void history_append(const char *solo_name) BANKED {
    uint8_t previous = open_history();
    volatile history_save_t *next = begin_write(1);
    volatile recent_round_t *round = &next->rounds[0];
    memset((void *)round, 0, sizeof(*round));
    round->course = course_id;
    round->mode = round_mode;
    round->hard = challenge;
    round->match = match_play;
    round->count = player_count;
    uint8_t board = course_id * 3 + round_mode;
    for (uint8_t p = 0; p < player_count; ++p) {
        memcpy((void *)round->names[p], solo_name ? solo_name : player_names[p], 3);
        round->scores[p] = totals[p];
        round->wins[p] = holes_won[p];
        if (challenge && (!next->best[board] || totals[p] < next->best[board]))
            next->best[board] = totals[p];
    }
    if (next->count < HISTORY_LIMIT) ++next->count;
    commit(next);
    SWITCH_RAM_BANK(previous, RAM_BANKS_AND_FLAGS);
}

void history_rename(const char *name) BANKED {
    uint8_t previous = open_history();
    if (active && active->rounds[0].count == 1 &&
        memcmp((const void *)active->rounds[0].names[0], name, 3)) {
        volatile history_save_t *next = begin_write(0);
        memcpy((void *)next->rounds[0].names[0], name, 3);
        commit(next);
    }
    SWITCH_RAM_BANK(previous, RAM_BANKS_AND_FLAGS);
}

uint8_t history_read(uint8_t index, recent_round_t *out) BANKED {
    uint8_t previous = open_history();
    uint8_t count = active ? active->count : 0;
    if (index < count && out) *out = active->rounds[index];
    SWITCH_RAM_BANK(previous, RAM_BANKS_AND_FLAGS);
    return count;
}

uint16_t challenge_best(uint8_t index) BANKED {
    if (index >= BEST_COUNT) return 0;
    uint8_t previous = open_history();
    uint16_t best = active ? active->best[index] : 0;
    SWITCH_RAM_BANK(previous, RAM_BANKS_AND_FLAGS);
    // Existing solo boards also supply bests for rounds played before history.
    uint16_t solo = challenge_board_best(index);
    return solo && (!best || solo < best) ? solo : best;
}
