#pragma bank 255

#include <gb/cgb.h>
#include <string.h>
#include "system.h"
#include "bankdata.h"
#include "input.h"
#include "music_manager.h"
#include "park_results.h"
#include "tour.h"
#include "celebrations.h"
#include "scores.inc"
#include "park_art.inc"

BANKREF_EXTERN(score_labels)
extern const uint8_t scorecard_names[], board_headers[], board_start_keys[], result_badges[], entry_keys[];

// The title scene references this same tracker asset.
BANKREF_EXTERN(song_first_light_Data)
extern const TRACK_T song_first_light_Data;

enum { SUMMARY, ENTRY, RECORDS, PAGE_TILES = 20 * 18 };
enum { WOOD = 4, GOLD = 5, ENAMEL = 6, PAPER = 7, BANK_ONE = 8 };
enum { FONT = 64, ROW_TOP = 104, ROW_BOTTOM = 144, LARGE = 192, GLYPHS = 40 };
static uint8_t page, cursor, repeat_delay;
static uint16_t round_score, round_par;
static const uint16_t *round_card;
static const uint8_t *round_pars;
static uint8_t card_first;
extern uint8_t return_to_round_menu;

static void draw_page(uint8_t next) {
    uint16_t offset = (uint16_t)next * PAGE_TILES;
    page = next;
    VBK_REG = 1;
    set_bkg_tiles(0, 0, 20, 18, park_attributes + offset);
    VBK_REG = 0;
    set_bkg_tiles(0, 0, 20, 18, park_map + offset);
}

static uint8_t glyph_index(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'A' && c <= 'Z') return c - 'A' + 10;
    if (c == '-') return 36;
    if (c == '>') return 37;
    if (c == '+') return 39;
    return 38;
}

// Each letter has a single-tile face and a centred, two-tile-high plank face.
// The latter carries the timber's top and bottom edges through the live text.
static void load_letters(void) {
    uint8_t tile[16];
    for (uint8_t g = 0; g < GLYPHS; ++g) {
        const uint8_t *bits = park_glyphs + (uint16_t)g * 8;
        memset(tile, 0, sizeof(tile));
        for (uint8_t y = 0; y < 8; ++y) tile[y * 2] = bits[y];
        set_bkg_data(FONT + g, 1, tile);
        memset(tile, 0, sizeof(tile));
        tile[1] = 255;
        for (uint8_t y = 3; y < 8; ++y) tile[y*2] = bits[y-3];
        set_bkg_data(ROW_TOP + g, 1, tile);
        memset(tile, 0, sizeof(tile));
        for (uint8_t y = 0; y < 3; ++y) tile[y*2] = bits[y+5];
        tile[14] = tile[15] = 255;
        set_bkg_data(ROW_BOTTOM + g, 1, tile);
    }
}

static void glyph_at(uint8_t x, uint8_t y, char c, uint8_t palette, uint8_t plank) {
    uint8_t g = glyph_index(c);
    uint8_t attr[2] = {BANK_ONE | palette, BANK_ONE | palette};
    uint8_t tiles[2] = {plank ? ROW_TOP + g : FONT + g, ROW_BOTTOM + g};
    uint8_t height = plank ? 2 : 1;
    VBK_REG = 1;
    set_bkg_tiles(x, y, 1, height, attr);
    VBK_REG = 0;
    set_bkg_tiles(x, y, 1, height, tiles);
}

static void text_at(uint8_t x, uint8_t y, const char *text, uint8_t palette) {
    while (*text) glyph_at(x++, y, *text++, palette, FALSE);
}

static uint8_t number_at(uint8_t x, uint8_t y, uint16_t number, uint8_t palette, uint8_t plank) {
    do {
        glyph_at(x--, y, '0' + number % 10, palette, plank);
        number /= 10;
    } while (number);
    return x;
}

static void draw_card_strokes(uint8_t y, uint16_t value) {
    // Extend long scores into the unused right margin, preserving the par divider.
    uint8_t right = 17;
    if (value >= 1000u) ++right;
    if (value >= 10000u) ++right;
    number_at(right, y, value, PAPER, FALSE);
}

static void draw_initials(void) {
    for (uint8_t i = 0; i < INITIALS_COUNT; ++i) {
        uint8_t base = LARGE + i * 4, col = 4 + i * 5;
        uint8_t palette = cursor == i ? GOLD : ENAMEL;
        uint8_t field_attrs[16];
        const uint8_t *field = &park_attributes[ENTRY * PAGE_TILES + 7 * 20 + col - 1];
        for (uint8_t row = 0; row < 4; ++row) {
            for (uint8_t x = 0; x < 4; ++x)
                field_attrs[row * 4 + x] = palette | (field[row * 20 + x] & BANK_ONE);
        }
        uint8_t tiles[64] = {0};
        const uint8_t *bits = park_glyphs + (uint16_t)glyph_index(initials[i]) * 8;
        for (uint8_t y = 0; y < 8; ++y) {
            for (uint8_t x = 0; x < 8; ++x) {
                if (!(bits[y] & (0x80 >> x))) continue;
                uint8_t at = (y >> 2) * 32 + (x >> 2) * 16 + (y & 3) * 4;
                uint8_t ink = 0xc0 >> ((x & 3) * 2);
                tiles[at] |= ink;
                tiles[at + 2] |= ink;
            }
        }
        uint8_t ids[4] = {base, base+1, base+2, base+3}, attr[4];
        memset(attr, BANK_ONE | palette, sizeof(attr));
        VBK_REG = 1;
        set_bkg_tiles(col - 1, 7, 4, 4, field_attrs);
        set_bkg_data(base, 4, tiles);
        set_bkg_tiles(col, 8, 2, 2, attr);
        VBK_REG = 0;
        set_bkg_tiles(col, 8, 2, 2, ids);
    }
}

// Headers and footer strips share the title-case sign lettering with the scorecard.
static void draw_board_strip(uint8_t y, uint8_t base, const uint8_t *label) {
    uint8_t ids[20];
    for (uint8_t i = 0; i < 20; ++i) ids[i] = base + i;
    VBK_REG = 1;
    SetBankedBkgData(base, 20, label, BANK(score_labels));
    fill_bkg_rect(0, y, 20, 1, BANK_ONE | ENAMEL);
    VBK_REG = 0;
    set_bkg_tiles(0, y, 20, 1, ids);
}

// The badges use the same enamel and gold as the surrounding sign.
static void draw_badge(uint8_t y, uint8_t index) {
    uint8_t ids[16];
    for (uint8_t i=0; i<16; ++i) ids[i]=232+i;
    VBK_REG = 1;
    SetBankedBkgData(232, 16, result_badges + (uint16_t)index * 256u, BANK(score_labels));
    fill_bkg_rect(11, y, 8, 2, BANK_ONE | ENAMEL);
    VBK_REG = 0;
    set_bkg_tiles(11, y, 8, 2, ids);
}

static void entry_controls(void) {
    draw_board_strip(17, (uint8_t)(LARGE + 12u), entry_keys + (uint16_t)cursor * 320u);
}

static void show_records(uint8_t preview) {
    display_off();
    // The summary borrows the top half of the rank letters for its header.
    if (!preview) { VBK_REG = 1; load_letters(); }
    draw_page(RECORDS);
    uint8_t board = course_id * 3 + round_mode;
    draw_board_strip(5, LARGE, board_headers + (uint16_t)board * 20u * 16u);
    if (challenge) draw_badge(3, RANK_COUNT);
    if (preview) draw_board_strip(17, (uint8_t)(LARGE + 20u), board_start_keys);
    if (!records[0].total) {
        VBK_REG = 1;
        fill_bkg_rect(0, 6, 20, 11, BANK_ONE | ENAMEL);
        VBK_REG = 0;
        fill_bkg_rect(0, 6, 20, 11, FONT + glyph_index(' '));
        text_at(3, 9, "NO SCORES YET", ENAMEL);
        text_at(1, 11, "SET THE FIRST SCORE", ENAMEL);
        DISPLAY_ON;
        return;
    }
    for (uint8_t i = 0; i < RANK_COUNT; ++i) {
        uint8_t y = 7 + 2*i;
        uint8_t palette = i == rank ? GOLD : WOOD;
        if (i == rank) {
            uint8_t attrs[40];
            const uint8_t *original = park_attributes + RECORDS * PAGE_TILES + (uint16_t)y * 20;
            for (uint8_t j = 0; j < sizeof(attrs); ++j) attrs[j] = GOLD | (original[j] & BANK_ONE);
            VBK_REG = 1;
            set_bkg_tiles(0, y, 20, 2, attrs);
            VBK_REG = 0;
            glyph_at(1, y, '>', GOLD, TRUE);
        }
        glyph_at(2, y, '1'+i, palette, TRUE);
        if (records[i].total) {
            for (uint8_t j = 0; j < INITIALS_COUNT; ++j)
                glyph_at(6+j, y, records[i].name[j], palette, TRUE);
            number_at(17, y, records[i].total, palette, TRUE);
        } else {
            glyph_at(6, y, '-', WOOD, TRUE);
            glyph_at(17, y, '-', WOOD, TRUE);
        }
    }
    DISPLAY_ON;
    if (!preview && career.sound) music_load(BANK(song_first_light_Data), &song_first_light_Data);
}

static void draw_summary(uint8_t first) {
    display_off();
    card_first = first;
    draw_page(SUMMARY);
    uint8_t side = round_mode == ROUND_ALL ? 9u + course_id * 2u + (first == SIDE_HOLES)
                                         : course_id * 3u + round_mode;
    draw_board_strip(2, ROW_TOP, board_headers + (uint16_t)side * 320u);
    if (course_id != COURSE_PARK || first == SIDE_HOLES) {
        uint8_t group = course_id == COURSE_PARK ? 0 : course_id * 2 - 1 + (first == SIDE_HOLES);
        uint8_t ids[7], attrs[7];
        memset(attrs, BANK_ONE | PAPER, sizeof(attrs));
        VBK_REG = 1;
        SetBankedBkgData(LARGE, 7 * SIDE_HOLES, scorecard_names + (uint16_t)group * 7u * SIDE_HOLES * 16u, BANK(score_labels));
        for (uint8_t row = 0; row < SIDE_HOLES; ++row) {
            for (uint8_t j = 0; j < 7; ++j) ids[j] = LARGE + row * 7 + j;
            VBK_REG = 1;
            set_bkg_tiles(4, 5 + row, 7, 1, attrs);
            VBK_REG = 0;
            set_bkg_tiles(4, 5 + row, 7, 1, ids);
        }
    }
    for (uint8_t row = 0; row < SIDE_HOLES; ++row) {
        uint8_t i = first + row;
        glyph_at(2, 5 + row, '0' + (i + 1) / 10, PAPER, FALSE);
        glyph_at(3, 5 + row, '0' + (i + 1) % 10, PAPER, FALSE);
        number_at(12, 5 + row, round_pars[i], PAPER, FALSE);
        draw_card_strokes(5 + row, round_card[i]);
    }
    number_at(12, 15, round_par, PAPER, FALSE);
    draw_card_strokes(15, round_score);
    if (round_score == round_par) glyph_at(18, 3, 'E', ENAMEL, FALSE);
    else {
        uint16_t margin = round_score > round_par ? round_score - round_par : round_par - round_score;
        uint8_t col = number_at(18, 3, margin, ENAMEL, FALSE);
        glyph_at(col, 3, round_score > round_par ? '+' : '-', ENAMEL, FALSE);
    }
    if (round_mode == ROUND_ALL)
        text_at(0, 17, first ? " B FRONT 9   A NEXT " : "     A BACK NINE    ", ENAMEL);
    DISPLAY_ON;
}

static void load_results_art(void) {
    display_off();
    VBK_REG = 0;
    enum { TILE_COUNT = sizeof(park_tiles) / 16 };
    set_bkg_data(0, TILE_COUNT < 128 ? TILE_COUNT : 128, park_tiles);
    if (TILE_COUNT > 128)
        set_bkg_data(128, TILE_COUNT < 256 ? TILE_COUNT - 128 : 128, park_tiles + 128u * 16);
    VBK_REG = 1;
    if (TILE_COUNT > 256)
        set_bkg_data(0, TILE_COUNT - 256, park_tiles + 256u * 16);
    load_letters();
    set_bkg_palette(0, 8, park_palette);
}

void park_leaderboard_preview(void) BANKED {
    load_records();
    rank = RANK_COUNT;
    load_results_art();
    show_records(TRUE);
}

void park_results_open(const uint16_t *scorecard, uint16_t total, const uint8_t *pars) BANKED {
    round_card = scorecard;
    round_pars = pars;
    round_score = total;
    round_par = 0;
    for (uint8_t i = ROUND_FIRST_HOLE; i <= ROUND_LAST_HOLE; ++i) round_par += pars[i];
    load_records();
    // Earlier rounds keep their position on ties.
    for (rank = 0; rank < RANK_COUNT && records[rank].total && records[rank].total <= total; ++rank) {}
    load_results_art();
    draw_summary(ROUND_FIRST_HOLE);
    if (round_score < round_par) fireworks_open();
}

uint8_t park_results_update(void) BANKED {
    if (page == RECORDS) {
        if (INPUT_B_PRESSED) {
            music_stop();
            return_to_round_menu = TRUE;
            return RESULTS_MENU;
        }
        if (!INPUT_A_PRESSED) return RESULTS_WAIT;
        music_stop();
        return RESULTS_REPLAY;
    }
    if (page == SUMMARY) {
        if (round_score < round_par) fireworks_tick();
        if (round_mode == ROUND_ALL) {
            if (card_first == 0 && INPUT_PRESSED(J_A | J_RIGHT)) {
                draw_summary(SIDE_HOLES);
                return RESULTS_WAIT;
            }
            if (card_first == SIDE_HOLES && INPUT_PRESSED(J_B | J_LEFT)) {
                draw_summary(0);
                return RESULTS_WAIT;
            }
        }
        if (!INPUT_A_PRESSED) return RESULTS_WAIT;
        if (round_score < round_par) celebrate_close();
        if (rank == RANK_COUNT) show_records(FALSE);
        else {
            cursor = repeat_delay = 0;
            display_off();
            draw_page(ENTRY);
            draw_badge(4, rank);
            entry_controls();
            draw_initials();
            DISPLAY_ON;
        }
        return FALSE;
    }
    if (INPUT_A_PRESSED) {
        if (cursor == INITIALS_COUNT-1) {
            save_record(round_score);
            show_records(FALSE);
        } else {
            ++cursor;
            entry_controls();
            draw_initials();
        }
    } else if (INPUT_B_PRESSED && cursor) {
        --cursor;
        entry_controls();
        draw_initials();
    } else {
        uint8_t direction = joy & (J_UP | J_DOWN);
        if (direction != J_UP && direction != J_DOWN) repeat_delay = 0;
        else if ((joy_pressed & direction) || !repeat_delay) {
            char c = initials[cursor];
            if (direction == J_UP) initials[cursor] = c == 'Z' ? 'A' : c+1;
            else initials[cursor] = c == 'A' ? 'Z' : c-1;
            repeat_delay = (joy_pressed & direction) ? 18 : 5;
            draw_initials();
        } else --repeat_delay;
    }
    return FALSE;
}
