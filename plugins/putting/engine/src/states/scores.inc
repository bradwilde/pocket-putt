// GB Studio's slots occupy SRAM banks 0..2. Keep two committed copies in bank 3.
// Each course edition has its own pair of slots. Only initials carry forward.
enum { RANK_COUNT = 5, INITIALS_COUNT = 3, SCORE_BANK = 3, SCORE_TAG = 0xc5, COURSE_SAVE_VERSION = 5 };
typedef struct {
    uint16_t total;
    char name[INITIALS_COUNT];
} record_t;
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
static record_t records[RANK_COUNT];
static char initials[INITIALS_COUNT];
static uint8_t save_slot, generation, rank;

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

static void load_records(void) {
    uint8_t board = round_mode + (course_id == COURSE_PELICAN ? (challenge ? 15 : 12) :
                                  course_id * 3u + (challenge ? 6 : 0));
    uint8_t previous_bank = _current_ram_bank;
    SWITCH_RAM_BANK(SCORE_BANK, RAM_BANKS_ONLY);
    saves = course_boards[board];
    save_version = COURSE_SAVE_VERSION + board;
    save_slot = course_slot(saves, save_version);
    if (save_slot < 2) {
        generation = saves[save_slot].generation;
        for (uint8_t i = 0; i < RANK_COUNT; ++i) records[i] = saves[save_slot].records[i];
        for (uint8_t j = 0; j < INITIALS_COUNT; ++j) initials[j] = saves[save_slot].last_name[j];
    } else {
        const volatile record_save_t *old_course = NULL;
        uint8_t old_slot = 2;
        for (uint8_t mode = 0; mode < sizeof(course_boards) / sizeof(course_boards[0]) && old_slot == 2; ++mode) {
            if (mode == board) continue;
            old_course = course_boards[mode];
            old_slot = course_slot(old_course, COURSE_SAVE_VERSION + mode);
        }
        if (old_slot == 2) {
            old_course = original_nine;
            old_slot = course_slot(original_nine, 4);
        }
        if (old_slot == 2) {
            old_course = five_hole;
            old_slot = course_slot(five_hole, 3);
        }
        if (old_slot == 2) {
            old_course = two_hole;
            old_slot = course_slot(two_hole, 2);
        }
        memset(records, 0, sizeof(records));
        memcpy(initials, "AAA", INITIALS_COUNT);
        if (old_slot < 2) {
            for (uint8_t j = 0; j < INITIALS_COUNT; ++j)
                initials[j] = old_course[old_slot].last_name[j];
        }
        generation = 255;
    }
    SWITCH_RAM_BANK(previous_bank, RAM_BANKS_AND_FLAGS);

}

static void save_record(uint16_t total) {
    for (uint8_t i = RANK_COUNT - 1; i > rank; --i) records[i] = records[i - 1];
    records[rank].total = total;
    memcpy(records[rank].name, initials, INITIALS_COUNT);
    uint8_t previous_bank = _current_ram_bank;
    SWITCH_RAM_BANK(SCORE_BANK, RAM_BANKS_ONLY);
    save_slot = save_slot == 0 ? 1 : 0;
    volatile record_save_t *next = &saves[save_slot];
    next->tag = 0;
    next->version = save_version;
    next->generation = ++generation;
    for (uint8_t i = 0; i < RANK_COUNT; ++i) next->records[i] = records[i];
    for (uint8_t j = 0; j < INITIALS_COUNT; ++j) next->last_name[j] = initials[j];
    next->tag = SCORE_TAG;
    SWITCH_RAM_BANK(previous_bank, RAM_BANKS_AND_FLAGS);
}
