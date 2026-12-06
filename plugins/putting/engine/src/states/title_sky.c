#pragma bank 255

#include <gb/cgb.h>
#include "bankdata.h"
#include "title_sky.h"

typedef struct {
    const uint8_t *data;
    uint8_t bank;
} sky_bank_t;
#include "title_sky.inc"

enum { SKY_TILES = 52, BATCH = 4, BANK_FRAMES = 40, SKY_HOLD = 18 };
static uint8_t offset, staged, last_change, first_page;

void reset_sky(void) BANKED {
    // Page zero overlaps the initial background, so fill page one first.
    offset = 1;
    staged = 0;
    first_page = TRUE;
    last_change = (uint8_t)sys_time;
}

static void map_edges(const uint8_t *tiles) {
    set_bkg_tiles(0, 2, 3, 1, tiles);
    set_bkg_tiles(17, 2, 3, 1, tiles + 3);
    set_bkg_tiles(0, 3, 3, 1, tiles + 6);
    set_bkg_tiles(17, 3, 3, 1, tiles + 9);
}

void drift_clouds(void) BANKED {
    const uint8_t *page = (offset & 1) ? sky_page_1 : sky_page_0;
    if (staged < SKY_TILES) {
        // Each bank starts with 40 maps of little-endian tile offsets.
        const sky_bank_t *src = &sky_banks[offset / BANK_FRAMES];
        uint16_t tiles[BATCH];
        uint16_t index = (uint16_t)(offset % BANK_FRAMES) * SKY_TILES + staged;
        MemcpyBanked(tiles, src->data + index * 2u, sizeof(tiles), src->bank);
        VBK_REG = staged >= 32;
        for (uint8_t i = 0; i < BATCH; ++i)
            SetBankedBkgData(page[staged++], 1, src->data + tiles[i], src->bank);
        VBK_REG = 0;
        return;
    }
    if ((uint8_t)(sys_time - last_change) < SKY_HOLD) return;
    if (LCDC_REG & LCDCF_ON) while (LY_REG >= 144 || LY_REG < 32) {}
    if (first_page) {
        // Both pages share the same palettes and bank flags.
        static const uint8_t attrs[] = {
            14, 14, 14, 8, 8, 14, 14, 14,
            14, 14, 8, 8, 14, 14, 14, 8, 8, 8, 8, 14
        };
        VBK_REG = 1;
        set_bkg_tiles(12, 1, 8, 1, attrs);
        map_edges(attrs + 8);
        VBK_REG = 0;
        first_page = FALSE;
    }
    set_bkg_tiles(0, 0, 20, 2, page);
    map_edges(page + 40);
    staged = 0;
    if (++offset == 160) offset = 0;
    last_change = (uint8_t)sys_time;
}
