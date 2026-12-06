#pragma bank 255

#include <gb/cgb.h>
#include "bankdata.h"
#include "input.h"
#include "interrupts.h"
#include "music_manager.h"
#include "scroll.h"
#include "ui.h"
#include "clubhouse_guide.h"
#include "tour.h"
#include "v2_menus.h"

typedef struct {
    const uint8_t *data;
    uint8_t bank;
    uint16_t count;
    uint8_t palette;
} menu_page_t;
#include "v2_menu_art.inc"

enum { PARK_CARD, MAGNOLIA_CARD, PLAYERS, STATS, TROPHIES, BESTS, SETTINGS, PAUSED, CONFIRM, INITIALS };
enum { PAPER, ACTIVE, GOLD, MINT, BALL };
enum { MAP_CELLS = 20 * 18, FONT_COUNT = 128 - FONT_START };

static void page(uint8_t index) {
    const menu_page_t *art = pages + index;
    uint16_t count = art->count;
    const uint8_t *data = art->data;
    const uint8_t *map = data + count * 16u;
    uint8_t bank = art->bank;
    display_off();
    HIDE_SPRITES;
    VBK_REG = 0;
    SetBankedBkgData(0, count > 128 ? 128 : (uint8_t)count, data, bank);
    SetBankedBkgTiles(0, 0, 20, 18, map, bank);
    VBK_REG = 1;
    if (count > 128) {
        count -= 128;
        data += 128u * 16u;
        SetBankedBkgData(0, count > FONT_START ? FONT_START : (uint8_t)count, data, bank);
        // Only the postcards borrow title.c's sign staging and menu tiles.
        // All pages that can open on a green use background-only slots.
        if (count > FONT_START) {
            count -= FONT_START;
            data += FONT_START * 16u;
            SetBankedBkgData(128, count > 28 ? 28 : (uint8_t)count, data, bank);
            if (count > 28) SetBankedBkgData(157, (uint8_t)(count - 28), data + 448u, bank);
        }
    }
    set_bkg_data(FONT_START, FONT_COUNT, glyphs);
    SetBankedBkgTiles(0, 0, 20, 18, map + MAP_CELLS, bank);
    VBK_REG = 0;
    set_bkg_palette(0, 8, menu_colors[art->palette]);
}

static uint8_t tile(char c) {
    if (c >= 'A' && c <= 'Z') return FONT_START + 1 + c - 'A';
    if (c >= '0' && c <= '9') return FONT_START + 27 + c - '0';
    switch (c) {
        case '+': return FONT_START + 37;
        case '-': return FONT_START + 38;
        case '.': return FONT_START + 39;
        case '/': return FONT_START + 40;
        case '<': return FONT_START + 41;
        case '>': return FONT_START + 42;
        case ':': return FONT_START + 43;
        case '*': return FONT_START + 44;
    }
    return FONT_START;
}

static void text(uint8_t x, uint8_t y, const char *s, uint8_t pal) {
    uint8_t data[20], attrs[20], n = 0;
    while (*s && n + x < 20u) {
        data[n] = tile(*s++);
        attrs[n++] = pal | 8;
    }
    if (!n) return;
    set_bkg_tiles(x, y, n, 1, data);
    VBK_REG = 1;
    set_bkg_tiles(x, y, n, 1, attrs);
    VBK_REG = 0;
}

static void number(uint8_t right, uint8_t y, uint16_t value, uint8_t pal) {
    char buf[6];
    uint8_t n = 5;
    buf[5] = 0;
    do {
        buf[--n] = '0' + (uint8_t)(value % 10u);
        value /= 10u;
    } while (value);
    text(right + n - 4, y, buf + n, pal);
}

static void poll(void) {
    wait_vbl_done();
    input_update();
}

static uint8_t step(uint8_t index, uint8_t size, uint8_t back) {
    if (back) return index ? index - 1 : size - 1;
    return index + 1 == size ? 0 : index + 1;
}

void v2_audio(void) BANKED {
    // Keep the tracker running silently so its cues still move the title ball.
    music_global_mute_mask = career.sound ? MUTE_MASK_NONE : 15;
    music_effective_mute = driver_set_mute_mask(music_global_mute_mask | music_mute_mask);
    if (!career.sound) {
        music_sound_cut();
        // The scene starts the tracker after title_init. Silence the APU
        // during that first frame too, preserving the tracker's visual cues.
        NR52_REG = 0;
    } else if (!(NR52_REG & 0x80)) sfx_sound_init();
}

void v2_course_card(void) BANKED {
    // Center the active setup in the mint ink shared with the water palette.
    uint8_t solo = player_count == 1;
    uint8_t left = solo ? 4 : match_play ? 8 : 9;
    uint8_t right = challenge ? 9 : 7;
    uint8_t gap = challenge && !solo ? 1 : 3;
    uint8_t x = (20 - left - right - gap) / 2;
    page(course_id);
    if (solo) text(x, 13, "SOLO", 4);
    else {
        number(x, 13, player_count, 4);
        text(x + 1, 13, match_play ? "P MATCH" : "P STROKE", 4);
    }
    text(x + left + (gap >> 1), 13, "/", 4);
    text(x + left + gap, 13, challenge ? "CHALLENGE" : "CLASSIC", 4);
    DISPLAY_ON;
}

static const char * const colors[] = {"WHITE ", "RED   ", "YELLOW", "BLUE  "};
static char names[4][4];
static uint8_t shades[4], count, match, hard;

static void edit_name(uint8_t player) {
    char draft[4];
    uint8_t cursor = 0, repeat = 0;
    for (uint8_t i = 0; i < 4; ++i) draft[i] = names[player][i];
    page(INITIALS);
    text(6, 5, "PLAYER", GOLD);
    number(13, 5, player + 1, GOLD);
    text(4, 9, "*", BALL + shades[player]);
    text(4, 13, "LEFT / RIGHT", MINT);
    while (TRUE) {
        for (uint8_t i = 0; i < 3; ++i) {
            char c[2];
            c[0] = draft[i]; c[1] = 0;
            text(7 + 3 * i, 9, c, i == cursor ? ACTIVE : PAPER);
        }
        DISPLAY_ON;
        while (TRUE) {
            poll();
            if (INPUT_B_PRESSED) return;
            if (INPUT_START_PRESSED || (INPUT_A_PRESSED && cursor == 2)) {
                for (uint8_t i = 0; i < 3; ++i) names[player][i] = draft[i];
                return;
            }
            if (INPUT_PRESSED(J_A | J_LEFT | J_RIGHT)) {
                cursor = step(cursor, 3, INPUT_LEFT_PRESSED);
                break;
            }
            if (!INPUT_UP && !INPUT_DOWN) { repeat = 0; continue; }
            if (repeat) { --repeat; continue; }
            repeat = INPUT_PRESSED(J_UP | J_DOWN) ? 16 : 4;
            draft[cursor] = 'A' + step(draft[cursor] - 'A', 26, INPUT_DOWN);
            break;
        }
    }
}

static void setup_row(uint8_t row, uint8_t active) {
    uint8_t p = active ? ACTIVE : PAPER;
    if (!row) {
        text(1, 4, "PLAYERS", p);
        text(10, 4, "<   1   >", p);
        number(14, 4, count, p);
    } else if (row == 1) {
        text(1, 6, "FORMAT", p);
        text(10, 6, count == 1 ? "  SOLO   " : match ? "< MATCH >" : "<STROKE >", p);
    } else if (row == 2) {
        text(1, 8, "RULES", p);
        text(10, 8, hard ? "CHALLENGE" : " CLASSIC ", p);
    } else if (row == 7) {
        text(4, 15, " SAVE SETUP ", p);
    } else {
        uint8_t i = row - 3;
        uint8_t y = i + 10;
        if (i >= count) { text(1, y, "                  ", PAPER); return; }
        text(1, y, "P", p);
        number(2, y, i + 1, p);
        text(4, y, names[i], p);
        text(8, y, "*", BALL + shades[i]);
        text(10, y, "<", p);
        text(12, y, colors[shades[i]], p);
        text(18, y, ">", p);
    }
}

void v2_players(void) BANKED {
    uint8_t row = 0;
    count = player_count; match = match_play; hard = challenge;
    for (uint8_t i = 0; i < 4; ++i) {
        shades[i] = ball_colors[i];
        for (uint8_t j = 0; j < 4; ++j) names[i][j] = player_names[i][j];
    }
    while (TRUE) {
        page(PLAYERS);
        for (uint8_t i = 0; i < 8; ++i) setup_row(i, i == row);
        DISPLAY_ON;
        while (TRUE) {
            poll();
            if (INPUT_B_PRESSED) return;
            if (INPUT_START_PRESSED || (INPUT_A_PRESSED && row == 7)) {
                player_count = count;
                match_play = count > 1 && match;
                challenge = hard;
                for (uint8_t i = 0; i < 4; ++i) {
                    ball_colors[i] = shades[i];
                    for (uint8_t j = 0; j < 4; ++j) player_names[i][j] = names[i][j];
                }
                return;
            }
            if (INPUT_PRESSED(J_UP | J_DOWN)) {
                uint8_t prev = row;
                do row = step(row, 8, INPUT_UP_PRESSED);
                while ((row >= 3 + count && row < 7) || (row == 1 && count == 1));
                setup_row(prev, FALSE);
                setup_row(row, TRUE);
            } else if (INPUT_PRESSED(J_LEFT | J_RIGHT | J_A)) {
                if (!row) {
                    count = 1 + step(count - 1, 4, INPUT_LEFT_PRESSED);
                    setup_row(1, FALSE);
                    for (uint8_t i = 3; i < 7; ++i) setup_row(i, FALSE);
                } else if (row == 1) match ^= 1;
                else if (row == 2) hard ^= 1;
                else if (row < 7) {
                    if (INPUT_A_PRESSED) { edit_name(row - 3); break; }
                    // Swap colors, including unused slots, so every ball stays unique.
                    uint8_t i = row - 3;
                    uint8_t next = step(shades[i], 4, INPUT_LEFT_PRESSED);
                    for (uint8_t j = 0; j < 4; ++j) if (shades[j] == next) {
                        shades[j] = shades[i];
                        if (j < count) setup_row(j + 3, FALSE);
                        break;
                    }
                    shades[i] = next;
                }
                setup_row(row, TRUE);
            }
        }
    }
}

static const char * const light_names[] = {"DAY   ", "SUNSET", "NIGHT "};
static void option(uint8_t i, uint8_t active) {
    uint8_t p = active ? ACTIVE : PAPER;
    uint8_t y = 5 + i * 3;
    text(1, y, !i ? "SOUND" : i == 1 ? "INTROS" : "LIGHTING", p);
    text(10, y, "<", p);
    text(18, y, ">", p);
    if (i == 2) text(12, y, light_names[career.lighting], p);
    else text(12, y, (!i ? career.sound : career.intros) ? "ON " : "OFF", p);
}

static void settings(void) {
    uint8_t row = 0, changed = FALSE;
    page(SETTINGS);
    for (uint8_t i = 0; i < 3; ++i) option(i, !i);
    text(3, 14, "AUTO SAVE ON B", MINT);
    DISPLAY_ON;
    while (TRUE) {
        poll();
        if (INPUT_PRESSED(J_B | J_START)) {
            if (changed) tour_save();
            return;
        }
        if (INPUT_PRESSED(J_UP | J_DOWN)) {
            option(row, FALSE);
            row = step(row, 3, INPUT_UP_PRESSED);
        } else if (INPUT_PRESSED(J_LEFT | J_RIGHT | J_A)) {
            changed = TRUE;
            if (!row) { career.sound ^= 1; v2_audio(); }
            else if (row == 1) career.intros ^= 1;
            else career.lighting = step(career.lighting, 3, INPUT_LEFT_PRESSED);
        } else continue;
        option(row, TRUE);
    }
}

static const char * const medals[] = {
    "FINISH A ROUND", "BREAK PAR", "HOLE IN ONE", "MAGNOLIA 18 <PAR", "PLAY BOTH 18S", "WIN MULTIPLAYER"
};

static void stat(uint8_t y, const char *key, uint16_t value) {
    text(2, y, key, PAPER);
    number(17, y, value, GOLD);
}

static void clubhouse_page(uint8_t screen) {
    page(screen);
    if (screen == STATS) {
        stat(4, "ROUNDS", career.rounds);
        stat(6, "HOLES", career.holes);
        stat(8, "STROKES", career.strokes);
        stat(10, "BIRDIES", career.birdies);
        stat(11, "EAGLES", career.eagles);
        stat(12, "ACES", career.aces);
        stat(14, "GAME WINS", career.wins);
    } else if (screen == TROPHIES) {
        for (uint8_t i = 0; i < 6; ++i) {
            uint8_t won = career.trophies & (1u << i);
            text(1, 4 + i * 2, won ? "*" : "-", won ? BALL + 2 : MINT);
            text(3, 4 + i * 2, medals[i], won ? GOLD : PAPER);
        }
    } else {
        text(3, 4, "CLASSIC SCORES", GOLD);
        text(2, 6, "POCKET PARK", MINT);
        text(2, 11, "MAGNOLIA NATIONAL", MINT);
        for (uint8_t i = 0; i < 6; ++i) {
            uint8_t y = i < 3 ? 7 + i : 9 + i;
            text(2, y, i % 3 == 0 ? "FRONT" : i % 3 == 1 ? "BACK" : "ALL 18", PAPER);
            if (career.best[i] && career.best[i] != 65535u) number(17, y, career.best[i], GOLD);
            else text(16, y, "--", PAPER);
        }
    }
    DISPLAY_ON;
}

void v2_clubhouse(void) BANKED {
    uint8_t screen = STATS;
    clubhouse_page(screen);
    while (TRUE) {
        poll();
        if (INPUT_PRESSED(J_B | J_START)) return;
        if (INPUT_A_PRESSED) settings();
        else if (INPUT_PRESSED(J_LEFT | J_RIGHT))
            screen = STATS + step(screen - STATS, 3, INPUT_LEFT_PRESSED);
        else continue;
        clubhouse_page(screen);
    }
}

static const char * const actions[] = {
    "    RESUME    ", " RESTART ROUND", "   SETTINGS   ", "  QUIT ROUND  "
};

static void pause_row(uint8_t row, uint8_t active) {
    text(3, 11 + row, actions[row], active ? ACTIVE : PAPER);
}

static uint8_t confirm(uint8_t row) {
    uint8_t yes = FALSE;
    page(CONFIRM);
    text(3, 5, actions[row], GOLD);
    text(2, 8, "CURRENT PROGRESS", PAPER);
    text(3, 9, "WILL BE LOST", PAPER);
    while (TRUE) {
        text(4, 12, " NO ", yes ? PAPER : ACTIVE);
        text(11, 12, " YES ", yes ? ACTIVE : PAPER);
        DISPLAY_ON;
        do poll(); while (!INPUT_ANY_PRESSED);
        if (INPUT_B_PRESSED) return FALSE;
        if (INPUT_A_PRESSED) return yes;
        if (INPUT_PRESSED(J_LEFT | J_RIGHT | J_UP | J_DOWN)) yes ^= 1;
    }
}

static uint8_t paused(uint8_t hole) {
    // Sort indices only, retaining the tee order on a tie. Player IDs still
    // index the gameplay data and color swatches after a change of leader.
    uint8_t order[4], row = 0;
    for (uint8_t i = 0; i < player_count; ++i) {
        uint8_t at = i;
        while (at) {
            uint8_t prev = order[at - 1];
            if (match_play ? holes_won[prev] >= holes_won[i] : totals[prev] <= totals[i]) break;
            order[at] = prev;
            --at;
        }
        order[at] = i;
    }
    while (TRUE) {
        page(PAUSED);
        text(1, 4, "HOLE", GOLD);
        number(6, 4, hole + 1, GOLD);
        text(9, 4, match_play ? "SHOTS WON" : "  STROKES", GOLD);
        for (uint8_t rank = 0; rank < player_count; ++rank) {
            uint8_t i = order[rank];
            uint8_t y = 6 + rank;
            if (i == current_player) text(1, y, ">", GOLD);
            text(3, y, "*", BALL + ball_colors[i]);
            text(5, y, player_names[i], PAPER);
            number(match_play ? 13 : 17, y, totals[i], match_play ? PAPER : GOLD);
            if (match_play) number(17, y, holes_won[i], GOLD);
        }
        for (uint8_t i = 0; i < 4; ++i) pause_row(i, i == row);
        DISPLAY_ON;
        while (TRUE) {
            poll();
            if (INPUT_PRESSED(J_B | J_START)) return PAUSE_RESUME;
            if (INPUT_A_PRESSED) {
                if (!row) return PAUSE_RESUME;
                if (row == 2) settings();
                else if (confirm(row)) return row == 1 ? PAUSE_RESTART : PAUSE_QUIT;
                break;
            }
            if (INPUT_PRESSED(J_UP | J_DOWN)) {
                pause_row(row, FALSE);
                row = step(row, 4, INPUT_UP_PRESSED);
                pause_row(row, TRUE);
            }
        }
    }
}

uint8_t v2_pause(uint8_t hole_index) BANKED {
    uint8_t old_hide = hide_sprites, old_window_y = win_pos_y;
    int16_t old_scroll = draw_scroll_y;
    ui_set_pos(0, MENU_CLOSED_Y);
    draw_scroll_y = 0;
    SCY_REG = 0;
    hide_sprites = TRUE;
    uint8_t result = paused(hole_index);
    while (joy & (J_A | J_B | J_START | J_SELECT)) poll();
    display_off();
    clubhouse_restore_background();
    draw_scroll_y = old_scroll;
    SCY_REG = (uint8_t)old_scroll;
    ui_set_pos(0, old_window_y);
    hide_sprites = old_hide;
    if (!old_hide) SHOW_SPRITES;
    DISPLAY_ON;
    return result;
}
