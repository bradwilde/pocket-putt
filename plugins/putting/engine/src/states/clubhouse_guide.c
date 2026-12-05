#pragma bank 255

#include <gb/cgb.h>
#include "clubhouse_guide.h"
#include "data_manager.h"
#include "bankdata.h"
#include "interrupts.h"
#include "input.h"
#include "palette.h"

typedef struct {
    uint16_t offset, tile_bytes, tile_count;
} book_page_t;
#include "clubhouse_pages.inc"

enum { PAGE_COUNT = sizeof(book_pages) / sizeof(book_pages[0]), MAP_SIZE = 20 * 18 };
static uint8_t tilemap[MAP_SIZE];

typedef struct {
    const uint8_t *next;
    uint8_t count;
    uint8_t repeat;
} byte_stream_t;

static uint8_t next_byte(byte_stream_t *s) {
    if (!s->count) {
        uint8_t command = *s->next++;
        s->count = (command & 127u) + 1u;
        s->repeat = command & 128u;
    }
    uint8_t value = *s->next;
    if (!--s->count || !s->repeat) ++s->next;
    return value;
}

static void draw_book_page(uint8_t index) {
    const book_page_t *p = &book_pages[index];
    byte_stream_t stream = {book_bytes + p->offset, 0, 0};
    uint8_t pixels[16];
    display_off();
    HIDE_SPRITES;
    // Tile slots 0..127 in each bank belong exclusively to backgrounds.
    // Sprite graphics and the putting state stay intact throughout the book.
    for (uint16_t t = 0; t < p->tile_count; ++t) {
        for (uint8_t i = 0; i != sizeof(pixels); ++i) pixels[i] = next_byte(&stream);
        VBK_REG = t >> 7;
        set_bkg_data(t & 127u, 1, pixels);
    }
    stream.next = book_bytes + p->offset + p->tile_bytes;
    stream.count = 0;
    for (uint16_t i = 0; i < MAP_SIZE; ++i) tilemap[i] = next_byte(&stream);
    VBK_REG = 1;
    for (uint8_t y = 0; y < 18; ++y) {
        uint8_t attrs[20];
        uint8_t *row = tilemap + (uint16_t)y * 20u;
        for (uint8_t x = 0; x < 20; ++x) {
            attrs[x] = row[x] & 128u ? 8u : 0u;
            row[x] &= 127u;
        }
        set_bkg_tiles(0, y, 20, 1, attrs);
    }
    VBK_REG = 0;
    set_bkg_tiles(0, 0, 20, 18, tilemap);
    set_bkg_palette(0, 1, book_palette);
    DISPLAY_ON;
}

// GB Studio exposes this background-only loader in core/data_manager.c.
// Reloading its static map lets the player resume without re-entering a scene.
extern void load_background(const background_t *background, UBYTE bank) BANKED;

void clubhouse_guide(uint8_t page) BANKED {
    uint8_t old_hide = hide_sprites;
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
    // Start never skips the title. A released button is the resume boundary.
    while (INPUT_ANY) {
        wait_vbl_done();
        input_update();
    }
    display_off();
    const scene_t *scene = current_scene.ptr;
    far_ptr_t bg;
    ReadBankedFarPtr(&bg, (const uint8_t *)&scene->background, current_scene.bank);
    VBK_REG = 0;
    load_background(bg.ptr, bg.bank);
    SetBankedBkgTiles(0, 0, 20, 18, image_ptr, image_bank);
    VBK_REG = 1;
    SetBankedBkgTiles(0, 0, 20, 18, image_attr_ptr, image_attr_bank);
    VBK_REG = 0;
    set_bkg_palette(0, 8, (const palette_color_t *)BkgPalette);
    hide_sprites = old_hide;
    if (!hide_sprites) SHOW_SPRITES;
    DISPLAY_ON;
}
