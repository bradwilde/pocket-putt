// GB Studio's slots occupy SRAM banks 0..2. Keep two committed copies in bank 3.
// The old score-only slots at A000 remain readable until a named record is saved.
enum { RANK_COUNT = 5, INITIALS_COUNT = 3, SCORE_BANK = 3, SCORE_TAG = 0xc5 };
typedef struct {
    uint8_t tag, version, generation;
    uint16_t totals[RANK_COUNT];
} legacy_save_t;
typedef struct {
    uint16_t total;
    char name[INITIALS_COUNT];
} record_t;
typedef struct {
    uint8_t tag, version, generation;
    record_t records[RANK_COUNT];
    char last_name[INITIALS_COUNT];
} record_save_t;
static volatile legacy_save_t * const legacy = (volatile legacy_save_t *)0xa000;
static volatile record_save_t * const saves = (volatile record_save_t *)0xa040;
static record_t records[RANK_COUNT];
static char initials[INITIALS_COUNT];
static uint8_t save_slot, generation, rank;

static uint8_t latest_slot(uint8_t a, uint8_t b, uint8_t gen_a, uint8_t gen_b) {
    if (!a && !b) return 2;
    return b && (!a || (uint8_t)(gen_b - gen_a) == 1);
}

static void load_records(uint16_t total) {
    uint8_t previous_bank = _current_ram_bank;
    SWITCH_RAM_BANK(SCORE_BANK, RAM_BANKS_ONLY);
    save_slot = latest_slot(saves[0].tag == SCORE_TAG && saves[0].version == 2,
                            saves[1].tag == SCORE_TAG && saves[1].version == 2,
                            saves[0].generation, saves[1].generation);
    if (save_slot < 2) {
        generation = saves[save_slot].generation;
        for (uint8_t i = 0; i < RANK_COUNT; ++i) records[i] = saves[save_slot].records[i];
        for (uint8_t j = 0; j < INITIALS_COUNT; ++j) initials[j] = saves[save_slot].last_name[j];
    } else {
        uint8_t old = latest_slot(legacy[0].tag == SCORE_TAG && legacy[0].version == 1,
                                  legacy[1].tag == SCORE_TAG && legacy[1].version == 1,
                                  legacy[0].generation, legacy[1].generation);
        memset(records, 0, sizeof(records));
        if (old < 2) for (uint8_t i = 0; i < RANK_COUNT; ++i) {
            records[i].total = legacy[old].totals[i];
            memcpy(records[i].name, "OLD", INITIALS_COUNT);
        }
        memcpy(initials, "AAA", INITIALS_COUNT);
        generation = 255;
    }
    SWITCH_RAM_BANK(previous_bank, RAM_BANKS_AND_FLAGS);
    // Earlier rounds keep their position on ties.
    for (rank = 0; rank < RANK_COUNT && records[rank].total && records[rank].total <= total; ++rank) {}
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
    next->version = 2;
    next->generation = ++generation;
    for (uint8_t i = 0; i < RANK_COUNT; ++i) next->records[i] = records[i];
    for (uint8_t j = 0; j < INITIALS_COUNT; ++j) next->last_name[j] = initials[j];
    next->tag = SCORE_TAG;
    SWITCH_RAM_BANK(previous_bank, RAM_BANKS_AND_FLAGS);
}
