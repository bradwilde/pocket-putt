#pragma bank 255
#include <string.h>
#include "system.h"
#include "bankdata.h"
#include "scores.h"
#include "tour.h"
#include "round_history.h"

// GB Studio's slots occupy SRAM banks 0..2. Keep two committed copies in bank 3.
// Each course edition has its own pair of slots. Only initials carry forward.
enum { SCORE_BANK = 3, SCORE_TAG = 0xc5, COURSE_SAVE_VERSION = 5 };
typedef struct {
    uint8_t tag, version, generation;
    record_t records[RANK_COUNT];
    char last_name[INITIALS_COUNT];
} record_save_t;
static volatile record_save_t * const two_hole = (volatile record_save_t *)0xa040;
static volatile record_save_t * const five_hole = (volatile record_save_t *)0xa100;
static volatile record_save_t * const original_nine = (volatile record_save_t *)0xa180;
// The existing par-36 front board stays in its published version-5 slots.
static volatile record_save_t * const course_boards[] = {
    (volatile record_save_t *)0xa200, (volatile record_save_t *)0xa280,
    (volatile record_save_t *)0xa300, (volatile record_save_t *)0xa380,
    (volatile record_save_t *)0xa400, (volatile record_save_t *)0xa480,
    (volatile record_save_t *)0xa600, (volatile record_save_t *)0xa680,
    (volatile record_save_t *)0xa700, (volatile record_save_t *)0xa780,
    (volatile record_save_t *)0xa800, (volatile record_save_t *)0xa880,
    // Pelican follows the original twelve boards to preserve their save versions.
    (volatile record_save_t *)0xa900, (volatile record_save_t *)0xa980,
    (volatile record_save_t *)0xaa00, (volatile record_save_t *)0xaa80,
    (volatile record_save_t *)0xab00, (volatile record_save_t *)0xab80
};
static volatile record_save_t *saves;
static uint8_t save_version;
record_t records[COMBINED_COUNT];
char initials[INITIALS_COUNT];
uint8_t combined_order[COMBINED_COUNT], rank;
static uint8_t save_slot, generation;

static uint8_t latest_slot(uint8_t a, uint8_t b, uint8_t gen_a, uint8_t gen_b) {
    if (!a && !b) return 2;
    return b && (!a || (uint8_t)(gen_b - gen_a) == 1);
}

static uint8_t valid_initials(const volatile char *name) {
    for (uint8_t i = 0; i < INITIALS_COUNT; ++i) {
        if (name[i] < 'A' || name[i] > 'Z') return FALSE;
    }
    return TRUE;
}

static uint8_t valid_slot(const volatile record_save_t *slot, uint8_t version) {
    if (slot->tag != SCORE_TAG || slot->version != version || !valid_initials(slot->last_name)) return FALSE;
    // Only initials are imported from earlier course formats.
    if (version < COURSE_SAVE_VERSION) return TRUE;
    uint8_t min_score = (version - COURSE_SAVE_VERSION) % 3 == ROUND_ALL ? COURSE_HOLES : SIDE_HOLES;
    uint8_t filled = 0;
    uint16_t previous = 0;
    for (uint8_t i = 0; i < RANK_COUNT; ++i) {
        uint16_t total = slot->records[i].total;
        if (!total) continue;
        // A committed board has consecutive, sorted rounds from rank one.
        if (i != filled || total < min_score || total < previous ||
            !valid_initials(slot->records[i].name)) return FALSE;
        previous = total;
        ++filled;
    }
    return filled != 0;
}

static uint8_t course_slot(const volatile record_save_t *slots, uint8_t version) {
    return latest_slot(valid_slot(&slots[0], version), valid_slot(&slots[1], version),
                       slots[0].generation, slots[1].generation);
}

// Keep the published save offsets and versions, including Pelican Bay.
static uint8_t board_number(uint8_t index, uint8_t hard) {
    if (index >= 6) return index + (hard ? 9 : 6);
    return index + (hard ? 6 : 0);
}

uint16_t challenge_board_best(uint8_t index) BANKED {
    uint8_t board = board_number(index, TRUE);
    uint8_t previous = _current_ram_bank;
    SWITCH_RAM_BANK(SCORE_BANK, RAM_BANKS_ONLY);
    const volatile record_save_t *pair = course_boards[board];
    uint8_t slot = course_slot(pair, COURSE_SAVE_VERSION + board);
    uint16_t best = slot < 2 ? pair[slot].records[0].total : 0;
    SWITCH_RAM_BANK(previous, RAM_BANKS_AND_FLAGS);
    return best;
}

// Merge only indices. Ties within a mode keep their saved order. Across
// modes we have no timestamps on older cartridges, so Classic comes first.
static void merge_records(void) {
    uint8_t classic = 0, hard = RANK_COUNT;
    for (uint8_t i = 0; i < COMBINED_COUNT; ++i) {
        if (hard == COMBINED_COUNT || (classic < RANK_COUNT &&
            (!records[hard].total || (records[classic].total && records[classic].total <= records[hard].total))))
            combined_order[i] = classic++;
        else combined_order[i] = hard++;
    }
}

static void read_boards(void) {
    uint8_t previous = _current_ram_bank;
    uint8_t index = course_id * 3 + round_mode;
    SWITCH_RAM_BANK(SCORE_BANK, RAM_BANKS_ONLY);
    memset(records, 0, sizeof(records));
    for (uint8_t mode = 0; mode < 2; ++mode) {
        uint8_t board = board_number(index, mode);
        volatile record_save_t *pair = course_boards[board];
        uint8_t version = COURSE_SAVE_VERSION + board;
        uint8_t slot = course_slot(pair, version);
        if (slot < 2)
            memcpy(records + mode * RANK_COUNT, (const void *)pair[slot].records, sizeof(pair[slot].records));
        if (mode == challenge) {
            saves = pair;
            save_version = version;
            save_slot = slot;
            generation = slot < 2 ? pair[slot].generation : 255;
        }
    }
    SWITCH_RAM_BANK(previous, RAM_BANKS_AND_FLAGS);
}

void load_records(void) BANKED {
    read_boards();
    rank = RANK_COUNT;
    merge_records();
}

static void load_initials(void) {
    memcpy(initials, player_names[0], INITIALS_COUNT);
    if (solo_name_set) return;
    uint8_t previous = _current_ram_bank;
    SWITCH_RAM_BANK(SCORE_BANK, RAM_BANKS_ONLY);
    const volatile record_save_t *pair = saves;
    uint8_t slot = save_slot;
    for (uint8_t i = 0; slot == 2 && i < sizeof(course_boards) / sizeof(course_boards[0]); ++i) {
        pair = course_boards[i];
        slot = course_slot(pair, COURSE_SAVE_VERSION + i);
    }
    if (slot == 2) { pair = original_nine; slot = course_slot(pair, 4); }
    if (slot == 2) { pair = five_hole; slot = course_slot(pair, 3); }
    if (slot == 2) { pair = two_hole; slot = course_slot(pair, 2); }
    if (slot < 2) memcpy(initials, (const void *)pair[slot].last_name, INITIALS_COUNT);
    SWITCH_RAM_BANK(previous, RAM_BANKS_AND_FLAGS);
}

static void commit_board(record_t *rows) {
    uint8_t previous = _current_ram_bank;
    SWITCH_RAM_BANK(SCORE_BANK, RAM_BANKS_ONLY);
    save_slot = save_slot == 0 ? 1 : 0;
    volatile record_save_t *next = &saves[save_slot];
    next->tag = 0;
    next->version = save_version;
    next->generation = ++generation;
    memcpy((void *)next->records, rows, sizeof(next->records));
    memcpy((void *)next->last_name, initials, INITIALS_COUNT);
    next->tag = SCORE_TAG;
    SWITCH_RAM_BANK(previous, RAM_BANKS_AND_FLAGS);
}

void record_round(uint16_t total) BANKED {
    read_boards();
    load_initials();
    record_t *rows = records + challenge * RANK_COUNT;
    for (rank = 0; rank < RANK_COUNT && rows[rank].total && rows[rank].total <= total; ++rank) {}
    if (rank < RANK_COUNT) {
        for (uint8_t i = RANK_COUNT - 1; i > rank; --i) rows[i] = rows[i - 1];
        rows[rank].total = total;
        memcpy(rows[rank].name, initials, INITIALS_COUNT);
        commit_board(rows);
    }
    history_append(initials);
    merge_records();
}

// A rename replaces this round in both places. It never inserts another score.
void update_initials(void) BANKED {
    record_t *rows = records + challenge * RANK_COUNT;
    if (rank < RANK_COUNT && memcmp(rows[rank].name, initials, INITIALS_COUNT)) {
        memcpy(rows[rank].name, initials, INITIALS_COUNT);
        commit_board(rows);
    }
    history_rename(initials);
    memcpy(player_names[0], initials, INITIALS_COUNT);
    solo_name_set = TRUE;
}
