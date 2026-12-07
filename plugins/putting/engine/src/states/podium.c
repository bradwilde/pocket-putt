#pragma bank 255

#include <gb/cgb.h>
#include "system.h"
#include "bankdata.h"
#include "input.h"
#include "music_manager.h"
#include "tour.h"
#include "celebrations.h"
#include "podium_art.inc"

BANKREF_EXTERN(song_first_light_Data)
extern const TRACK_T song_first_light_Data;
extern uint8_t return_to_round_menu;

enum { ENAMEL = 2, BRASS = 3, PAPER = 4, SCORING_GOLD = 6, SECOND_BANK = 8 };
enum { FONT_BALL = 39, SIDE_KEYS = 41, TAG_TILES = 47, PAGE_SIZE = 360 };
static uint8_t standings[4], showing_card, card_index, first_hole;

static void page(uint8_t card) {
    uint16_t offset = card ? PAGE_SIZE : 0;
    showing_card = card;
    VBK_REG = 1;
    set_bkg_tiles(0, 0, 20, 18, podium_attrs + offset);
    VBK_REG = 0;
    set_bkg_tiles(0, 0, 20, 18, podium_ids + offset);
}

static void tile(uint8_t x, uint8_t y, uint8_t id, uint8_t color) {
    uint8_t attr = color | SECOND_BANK;
    VBK_REG = 1;
    set_bkg_tiles(x, y, 1, 1, &attr);
    VBK_REG = 0;
    set_bkg_tiles(x, y, 1, 1, &id);
}

static void print(uint8_t x, uint8_t y, const char *s, uint8_t color) {
    while (*s) {
        char c = *s++;
        uint8_t id = c >= 'A' && c <= 'Z' ? c - 'A' + 10 :
            c >= '0' && c <= '9' ? c - '0' : 38;
        tile(x++, y, id, color);
    }
}

static void ball(uint8_t x, uint8_t y, uint8_t p) {
    uint8_t color = ball_colors[p];
    tile(x, y, color ? FONT_BALL + 1 : FONT_BALL, color ? color + 4 : ENAMEL);
}

static uint8_t number(uint8_t x, uint8_t y, uint16_t n, uint8_t color) {
    do {
        tile(x--, y, n % 10, color);
        n /= 10;
    } while (n);
    return x;
}

static void score(uint8_t y, uint16_t strokes, uint8_t par, uint8_t color) {
    number(5, y, par, color);
    number(strokes < 10000u ? 10 : 11, y, strokes, color);
    if (strokes == par) print(16, y, "E", color);
    else {
        uint16_t d = strokes < par ? par - strokes : strokes - par;
        uint8_t right = d < 100 ? 16 : d < 1000 ? 17 : 18;
        uint8_t x = number(right, y, d, color);
        tile(x, y, strokes < par ? 36 : 37, color);
    }
}

static void draw_card(void) {
    uint8_t p = standings[card_index];
    uint16_t side = 0;
    uint8_t par = 0, round_par = 0;
    display_off();
    page(TRUE);
    ball(1, 2, p);
    print(3, 2, player_names[p], ENAMEL);
    print(7, 2, "P", ENAMEL);
    number(8, 2, p+1, ENAMEL);
    print(11, 2, first_hole ? "BACK 9" : "FRONT 9", ENAMEL);
    for (uint8_t j = 0; j < SIDE_HOLES; ++j) {
        uint8_t h = first_hole + j;
        uint16_t value = cards[p][h];
        side = value > UINT16_MAX - side ? UINT16_MAX : side + value;
        par += course_pars[h];
        number(2, j+4, h+1, PAPER);
        score(j+4, value, course_pars[h], PAPER);
    }
    for (uint8_t h = ROUND_FIRST_HOLE; h <= ROUND_LAST_HOLE; ++h)
        round_par += course_pars[h];
    score(14, side, par, PAPER);
    score(15, totals[p], round_par, ENAMEL);
    if (round_mode == ROUND_ALL)
        for (uint8_t i = 0; i < 6; ++i) tile(8+i, 17, SIDE_KEYS+i, ENAMEL);
    DISPLAY_ON;
}

// Stable ordering uses the selected format only. Tied contestants share
// a place even if one took fewer shots in a match decided by holes won.
static uint16_t result(uint8_t p) {
    return match_play ? COURSE_HOLES - holes_won[p] : totals[p];
}

static void rank_players(void) {
    for (uint8_t p = 0; p < player_count; ++p) {
        uint8_t j = p;
        while (j && result(p) < result(standings[j-1])) {
            standings[j] = standings[j-1];
            --j;
        }
        standings[j] = p;
    }
}

static void draw_podium(void) {
    uint8_t first = standings[0];
    uint8_t rank = 1;
    display_off();
    page(FALSE);
    // The yellow ball palette shares the table's enamel background.
    // Its first ink highlights WINS or STROKES without touching the artwork.
    VBK_REG = 1;
    fill_bkg_rect(match_play ? 10 : 14, 7, match_play ? 3 : 5, 1, SCORING_GOLD);
    VBK_REG = 0;
    if (result(first) == result(standings[1])) print(5, 6, "SHARED WIN", BRASS);
    else {
        print(6, 6, player_names[first], BRASS);
        print(10, 6, "WINS", BRASS);
    }
    if (player_count < 4) {
        // The two and three player layouts use the full width at row 11
        // or rows 9 and 13, which otherwise hold horizontal separators.
        uint8_t start = player_count == 3 ? 11 : 9;
        for (uint8_t row = start; row <= 13; row += 4) {
            VBK_REG = 1;
            fill_bkg_rect(0, row, 20, 1, SECOND_BANK | ENAMEL);
            VBK_REG = 0;
            fill_bkg_rect(0, row, 20, 1, 38);
        }
    }
    for (uint8_t j = 0; j < player_count; ++j) {
        uint8_t p = standings[j];
        uint8_t y = 8 + 2*j;
        if (player_count == 2) y += 1 + 2*j;
        if (player_count == 3) y += j;
        if (j && result(p) != result(standings[j-1])) rank = j+1;
        number(1, y, rank, ENAMEL);
        ball(3, y, p);
        print(5, y, player_names[p], ENAMEL);
        number(11, y, holes_won[p], match_play ? SCORING_GOLD : ENAMEL);
        number(18, y, totals[p], match_play ? ENAMEL : SCORING_GOLD);
    }
    for (uint8_t i = 0; i < 14; ++i) {
        uint8_t y = 15 + i / 7;
        tile(1 + i % 7, y, TAG_TILES + 14 * match_play + i, ENAMEL);
        tile(12 + i % 7, y, TAG_TILES + 14 * (2 + round_mode) + i, ENAMEL);
    }
    fireworks_open();
    DISPLAY_ON;
}

void podium_open(void) BANKED {
    rank_players();
    display_off();
    VBK_REG = 0;
    set_bkg_data(0, 128, podium_tiles);
    set_bkg_data(128, sizeof(podium_tiles) / 16 - 128, podium_tiles + 128u*16);
    VBK_REG = 1;
    set_bkg_data(0, sizeof(podium_font) / 16, podium_font);
    set_bkg_data(SIDE_KEYS, sizeof(side_keys) / 16, side_keys);
    set_bkg_data(TAG_TILES, sizeof(round_tags) / 16, round_tags);
    VBK_REG = 0;
    set_bkg_palette(0, 8, podium_palette);
    draw_podium();
    if (career.sound) music_load(BANK(song_first_light_Data), &song_first_light_Data);
}

uint8_t podium_update(void) BANKED {
    if (showing_card) {
        if (INPUT_B_PRESSED) draw_podium();
        else if (INPUT_PRESSED(J_LEFT | J_RIGHT)) {
            if (INPUT_PRESSED(J_LEFT)) card_index = card_index ? card_index-1 : player_count-1;
            else if (++card_index == player_count) card_index = 0;
            draw_card();
        } else if (round_mode == ROUND_ALL && INPUT_PRESSED(J_UP | J_DOWN)) {
            first_hole = first_hole ? 0 : SIDE_HOLES;
            draw_card();
        }
    } else if (INPUT_B_PRESSED || INPUT_A_PRESSED) {
        celebrate_close();
        music_stop();
        if (INPUT_B_PRESSED) {
            return_to_round_menu = TRUE;
            return RESULTS_MENU;
        }
        return RESULTS_REPLAY;
    } else if (INPUT_PRESSED(J_LEFT | J_RIGHT)) {
        celebrate_close();
        card_index = INPUT_PRESSED(J_LEFT) ? player_count-1 : 0;
        first_hole = ROUND_FIRST_HOLE;
        draw_card();
    } else fireworks_tick();
    return RESULTS_WAIT;
}
