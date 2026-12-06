#pragma bank 255

#include <gb/cgb.h>
#include "clubhouse_guide.h"
#include "park_results.h"
#include "data_manager.h"
#include "bankdata.h"
#include "interrupts.h"
#include "input.h"
#include "scroll.h"
#include "ui.h"
#include "palette.h"

typedef struct {
    const uint8_t *data;
    uint8_t bank;
    uint16_t tile_count;
} book_page_t;
#include "clubhouse_pages.inc"

enum { PAGE_COUNT = COURSE_HOLES + 1, MAP_SIZE = 20 * 18 };

static void draw_book_page(uint8_t index) {
    uint8_t offset = (course_id == COURSE_MAGNOLIA && index) ? COURSE_HOLES : 0;
    const book_page_t *page = &book_pages[offset + index];
    const uint8_t *map = page->data + page->tile_count * 16u;
    uint8_t first_count = page->tile_count > 128u ? 128u : (uint8_t)page->tile_count;

    display_off();
    HIDE_SPRITES;
    VBK_REG = 0;
    SetBankedBkgData(0, first_count, page->data, page->bank);
    SetBankedBkgTiles(0, 0, 20, 18, map, page->bank);
    VBK_REG = 1;
    if (page->tile_count > 128u) {
        SetBankedBkgData(0, (uint8_t)(page->tile_count - 128u),
                         page->data + 128u * 16u, page->bank);
    }
    SetBankedBkgTiles(0, 0, 20, 18, map + MAP_SIZE, page->bank);
    VBK_REG = 0;
    set_bkg_palette(0, 1, book_palette);
    DISPLAY_ON;
}

// GB Studio exposes this background-only loader in core/data_manager.c.
// Reloading its static map lets the player resume without re-entering a scene.
extern void load_background(const background_t *background, UBYTE bank) BANKED;

// The caller has disabled the display. Restore the current scene's native tiles,
// map and palette after a full-screen book or standings page.
void clubhouse_restore_background(void) BANKED {
    const scene_t *scene = current_scene.ptr;
    far_ptr_t bg;
    ReadBankedFarPtr(&bg, (const uint8_t *)&scene->background, current_scene.bank);
    VBK_REG = 0;
    load_background(bg.ptr, bg.bank);
    SetBankedBkgTiles(0, 0, image_tile_width, image_tile_height, image_ptr, image_bank);
    VBK_REG = 1;
    SetBankedBkgTiles(0, 0, image_tile_width, image_tile_height, image_attr_ptr, image_attr_bank);
    VBK_REG = 0;
    set_bkg_palette(0, 8, (const palette_color_t *)BkgPalette);
}

void clubhouse_guide(uint8_t page) BANKED {
    uint8_t old_hide = hide_sprites;
    // The modal page is a full-screen map, including when it opens over a
    // scrolled green. The game loop (and its camera) remains suspended here.
    int16_t old_scroll = draw_scroll_y;
    uint8_t old_window_y = win_pos_y;
    ui_set_pos(0, MENU_CLOSED_Y);
    draw_scroll_y = 0;
    SCY_REG = 0;
    hide_sprites = TRUE;
    draw_book_page(page);
    while (TRUE) {
        wait_vbl_done();
        input_update();
        if (INPUT_PRESSED(J_A | J_B | J_START | J_SELECT)) break;
        if (INPUT_RIGHT_PRESSED) {
            page = page + 1u == PAGE_COUNT ? 0 : page + 1u;
        } else if (INPUT_LEFT_PRESSED) {
            page = page ? page - 1u : PAGE_COUNT - 1u;
        } else continue;
        draw_book_page(page);
    }
    // Consume the closing press so that A never becomes a putt and a held
    // Start never skips the title. A held direction can resume with the game.
    while (joy & (J_A | J_B | J_START | J_SELECT)) {
        wait_vbl_done();
        input_update();
    }
    display_off();
    clubhouse_restore_background();
    draw_scroll_y = old_scroll;
    SCY_REG = (uint8_t)old_scroll;
    ui_set_pos(0, old_window_y);
    hide_sprites = old_hide;
    if (!hide_sprites) SHOW_SPRITES;
    DISPLAY_ON;
}
