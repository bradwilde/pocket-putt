#pragma bank 255

#include <gb/cgb.h>
#include <string.h>
#include "bankdata.h"
#include "input.h"
#include "interrupts.h"
#include "music_manager.h"
#include "scroll.h"
#include "ui.h"
#include "clubhouse_guide.h"
#include "tour.h"
#include "round_history.h"
#include "v2_menus.h"

typedef struct {
    const uint8_t *data;
    uint8_t bank;
    uint16_t count;
    uint8_t palette;
} menu_page_t;
#include "v2_menu_art.inc"

enum { PARK_CARD, MAGNOLIA_CARD, PELICAN_CARD, PLAYERS, STATS, TROPHIES, BESTS,
       SETTINGS, PAUSED, CONFIRM, CHALLENGE_BESTS, RECENT };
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
    if (index==PLAYERS || index==SETTINGS)
        set_bkg_data(0, sizeof(choice_tiles) / 16, choice_tiles);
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

void v2_course_background(void) BANKED {
    page(course_id);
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

// Traverse the settings, then the ball colors, then each golfer's three
// initials. The main choices stay close together even with four golfers.
enum { SET_COUNT, SET_FORMAT, SET_RULES, FIRST_BALL };
#define FIRST_LETTER (FIRST_BALL + count)
#define SETUP_FIELDS (FIRST_LETTER + 3 * count)

static void golfer_row(uint8_t i, uint8_t focus) {
    uint8_t y = 11 + i;
    if (i >= count) {
        text(1, y, "            ", PAPER);
        text(14, y, "     ", PAPER);
        return;
    }
    uint8_t first = FIRST_LETTER + 3 * i;
    uint8_t ball = focus == FIRST_BALL + i;
    uint8_t active = ball || (focus >= first && focus < first + 3);
    text(1, y, "P", active ? GOLD : PAPER);
    number(2, y, i + 1, active ? GOLD : PAPER);
    text(4, y, "*", BALL + shades[i]);
    text(6, y, colors[shades[i]], ball ? ACTIVE : PAPER);
    text(15, y, names[i], PAPER);
    if (!ball && active) {
        uint8_t k = focus - first;
        char letter[2] = { names[i][k], 0 };
        text(15 + k, y, letter, ACTIVE);
    }
}

// The full-width selection includes both arrows and the spaces around
// the value. These strips share the font's background tile bank.
static void choice(uint8_t y, uint8_t index, uint8_t pal) {
    set_bkg_tiles(1, y, 18, 1, choice_rows[index]);
    VBK_REG = 1;
    fill_bkg_rect(1, y, 18, 1, pal | 8);
    VBK_REG = 0;
}

static void setup_field(uint8_t field, uint8_t focus) {
    uint8_t p = field == focus ? ACTIVE : PAPER;
    if (field == SET_COUNT) {
        choice(4, ROW_PLAYERS + count - 1, p);
    } else if (field == SET_FORMAT) {
        choice(6, ROW_FORMAT + (count == 1 ? 0 : match ? 1 : 2), count == 1 ? MINT : p);
    } else if (field == SET_RULES) {
        choice(8, ROW_RULES + hard, p);
    } else {
        golfer_row(field < FIRST_LETTER ? field - FIRST_BALL : (field - FIRST_LETTER) / 3, focus);
    }
}

static void setup_arrows(uint8_t editing) {
    const menu_page_t *art = pages + PLAYERS;
    const uint8_t *row = art->data + art->count * 16u + 15 * 20;
    // Swap both the arrow tiles and their mirror attributes.
    for (uint8_t bank = 0; bank < 2; ++bank) {
        VBK_REG = bank;
        SetBankedBkgTiles(1, 15, 3, 1, row + (editing ? 9 : 1), art->bank);
        SetBankedBkgTiles(9, 15, 3, 1, row + (editing ? 1 : 9), art->bank);
        row += MAP_CELLS;
    }
    VBK_REG = 0;
}

static void change_field(uint8_t field, uint8_t back) {
    if (field == SET_COUNT) {
        count = 1 + step(count - 1, 4, back);
        setup_field(SET_FORMAT, field);
        for (uint8_t i = 0; i < 4; ++i) golfer_row(i, field);
    } else if (field == SET_FORMAT) match ^= 1;
    else if (field == SET_RULES) hard ^= 1;
    else if (field < FIRST_LETTER) {
        // Trade colors with the previous owner, including unused slots.
        uint8_t i = field - FIRST_BALL;
        uint8_t next = step(shades[i], 4, back);
        for (uint8_t j = 0; j < 4; ++j) {
            if (shades[j] != next) continue;
            shades[j] = shades[i];
            if (j < count) golfer_row(j, field);
            break;
        }
        shades[i] = next;
    } else {
        uint8_t offset = field - FIRST_LETTER;
        char *letter = &names[offset / 3][offset % 3];
        *letter = 'A' + step(*letter - 'A', 26, back);
    }
    setup_field(field, field);
}

void v2_players(void) BANKED {
    uint8_t field = SET_COUNT, repeat = 0, blocked = 0;
    count = player_count;
    match = match_play;
    hard = challenge;
    for (uint8_t i = 0; i < 4; ++i) {
        shades[i] = ball_colors[i];
        for (uint8_t j = 0; j < 4; ++j) names[i][j] = player_names[i][j];
    }
    page(PLAYERS);
    for (uint8_t i = 0; i < FIRST_LETTER; ++i) setup_field(i, field);
    DISPLAY_ON;
    while (TRUE) {
        poll();
        if (INPUT_B_PRESSED) return;
        if (INPUT_PRESSED(J_A | J_START)) {
            player_count = count;
            match_play = count > 1 && match;
            challenge = hard;
            if (memcmp(player_names[0], names[0], 3)) solo_name_set = TRUE;
            for (uint8_t i = 0; i < 4; ++i) {
                ball_colors[i] = shades[i];
                for (uint8_t j = 0; j < 4; ++j) player_names[i][j] = names[i][j];
            }
            return;
        }
        uint8_t dir = joy & (J_UP | J_DOWN | J_LEFT | J_RIGHT);
        blocked &= dir;
        if (dir != J_UP && dir != J_DOWN && dir != J_LEFT && dir != J_RIGHT) {
            repeat = 0;
            continue;
        }
        if (blocked) continue;
        if (joy_pressed & dir) repeat = 18;
        else if (repeat) { --repeat; continue; }
        else repeat = 5;
        uint8_t editing = field >= FIRST_LETTER;
        if (editing ? (dir == J_LEFT || dir == J_RIGHT) : (dir == J_UP || dir == J_DOWN)) {
            uint8_t previous = field;
            do field = step(field, SETUP_FIELDS, dir == J_UP || dir == J_LEFT);
            while (field == SET_FORMAT && count == 1);
            if (editing != (field >= FIRST_LETTER)) {
                // A held movement must never become an edit at the boundary.
                blocked = dir;
                setup_arrows(!editing);
            }
            setup_field(previous, field);
            setup_field(field, field);
        } else change_field(field, editing ? dir == J_DOWN : dir == J_LEFT);
    }
}

static void option(uint8_t i, uint8_t active) {
    uint8_t index = i == 2 ? ROW_LIGHTING + career.lighting :
                    i == 1 ? ROW_INTROS + career.intros : ROW_SOUND + career.sound;
    choice(6 + i * 2, index, active ? ACTIVE : PAPER);
}

static void settings(void) {
    uint8_t row = 0, changed = FALSE;
    page(SETTINGS);
    for (uint8_t i = 0; i < 3; ++i) option(i, !i);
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

static void stat(uint8_t y, const char *key, uint16_t value) {
    text(2, y, key, PAPER);
    number(17, y, value, GOLD);
}

static uint8_t recent_card(uint8_t index) {
    static const char * const courses[] = {
        "   POCKET PARK    ", "MAGNOLIA NATIONAL ", "   PELICAN BAY    "
    };
    static const char * const lengths[] = {"FRONT 9", "BACK 9", "ALL 18"};
    recent_round_t round;
    uint8_t size = history_read(index, &round);
    if (!size) {
        text(3, 6, "NO ROUNDS YET", GOLD);
        text(3, 10, "FINISH A ROUND", PAPER);
        text(3, 11, "TO SEE IT HERE", PAPER);
        text(1, 15, "         ", PAPER);
        return 0;
    }
    text(1, 4, courses[round.course], BALL + round.course);
    text(1, 6, lengths[round.mode], PAPER);
    if (round.hard) text(10, 6, "CHALLENGE", GOLD);
    else text(12, 6, "CLASSIC", GOLD);
    text(1, 7, round.count == 1 ? "SOLO" : round.match ? "MATCH PLAY" : "STROKE PLAY", MINT);
    text(13, 7, round.mode == ROUND_ALL ? "PAR 72" : "PAR 36", MINT);

    text(2, 9, "PLAYER", MINT);
    if (round.match) {
        text(9, 9, "SHOTS", MINT);
        text(15, 9, "WINS", MINT);
    } else text(12, 9, "STROKES", MINT);
    for (uint8_t i = 0; i < round.count; ++i) {
        text(2, 10 + i, round.names[i], PAPER);
        number(round.match ? 13 : 18, 10 + i, round.scores[i], round.match ? PAPER : GOLD);
        if (round.match) number(18, 10 + i, round.wins[i], GOLD);
    }
    if (size == 1) text(2, 15, "  ", PAPER);
    uint8_t slash = size > 9 ? 15 : 16;
    number(slash - 1, 15, index + 1, GOLD);
    text(slash, 15, "/", MINT);
    number(17, 15, size, PAPER);
    return size;
}

static uint8_t clubhouse_page(uint8_t screen, uint8_t index) {
    uint8_t recent_count = 0;
    page(screen);
    if (screen == STATS) {
        stat(5, "ROUNDS", career.rounds);
        stat(6, "HOLES", career.holes);
        stat(7, "STROKES", career.strokes);
        stat(10, "BIRDIES", career.birdies);
        stat(11, "EAGLES", career.eagles);
        stat(12, "ACES", career.aces);
        stat(14, "GAME WINS", career.wins);
    } else if (screen == TROPHIES) {
        // The background reserves palette zero for the frame and one
        // palette per medal. Recolor only the badges the player earned.
        const uint16_t *ink = menu_colors[pages[TROPHIES].palette];
        uint16_t earned[] = {ink[0], ink[2], ink[2], ink[2]};
        for (uint8_t i = 0; i < 7; ++i)
            if (career.trophies & (1u << i)) set_bkg_palette(i+1, 1, earned);
    } else if (screen == RECENT) {
        recent_count = recent_card(index);
    } else {
        for (uint8_t i = 0; i < 9; ++i) {
            uint8_t y = 5 + i + i / 3;
            uint16_t best = screen == BESTS ? career.best[i] : challenge_best(i);
            text(2, y, i % 3 == 0 ? "FRONT" : i % 3 == 1 ? "BACK" : "ALL 18", PAPER);
            if (best) number(17, y, best, GOLD);
            else text(16, y, "--", PAPER);
        }
    }
    DISPLAY_ON;
    return recent_count;
}

void v2_clubhouse(void) BANKED {
    static const uint8_t screens[] = {STATS, TROPHIES, BESTS, CHALLENGE_BESTS, RECENT};
    uint8_t tab = 0, index = 0;
    uint8_t recent_count = clubhouse_page(screens[tab], index);
    while (TRUE) {
        poll();
        if (INPUT_PRESSED(J_B | J_START)) return;
        if (INPUT_A_PRESSED) settings();
        else if (INPUT_PRESSED(J_LEFT | J_RIGHT)) {
            tab = step(tab, sizeof(screens), INPUT_LEFT_PRESSED);
            index = 0;
        } else if (recent_count > 1 && INPUT_PRESSED(J_UP | J_DOWN)) {
            index = step(index, recent_count, INPUT_UP_PRESSED);
        } else continue;
        recent_count = clubhouse_page(screens[tab], index);
    }
}

static void pause_row(uint8_t row, uint8_t active) {
    // Alternate 2-tile and 1-tile strips for the 12px-spaced actions.
    VBK_REG = 1;
    fill_bkg_rect(2, 10 + ((row * 3 + 1) >> 1), 16, 2 - (row & 1), active ? ACTIVE : MINT);
    VBK_REG = 0;
}

static uint8_t confirm(uint8_t row) {
    uint8_t yes = FALSE;
    page(CONFIRM);
    if (row == 1) text(4, 5, "RESTART ROUND", GOLD);
    else text(5, 5, "QUIT ROUND", GOLD);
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
        number(hole < 9 ? 6 : 7, 4, hole + 1, GOLD);
        if (match_play) {
            text(9, 4, "SHOTS", PAPER);
            text(15, 4, "WINS", GOLD);
        } else text(12, 4, "STROKES", GOLD);
        for (uint8_t rank = 0; rank < player_count; ++rank) {
            uint8_t i = order[rank];
            uint8_t y = player_count == 1 ? 7 : 6 + (player_count == 2 ? rank * 2 : rank);
            if (i == current_player) text(1, y, ">", GOLD);
            text(3, y, "*", BALL + ball_colors[i]);
            text(5, y, player_names[i], PAPER);
            number(match_play ? 13 : 18, y, totals[i], match_play ? PAPER : GOLD);
            if (match_play) number(18, y, holes_won[i], GOLD);
        }
        pause_row(row, TRUE);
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
