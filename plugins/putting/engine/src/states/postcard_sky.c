#pragma bank 255

#include <gb/cgb.h>
#include "park_results.h"
#include "postcard_sky.h"
#include "postcard_sky.inc"

// Borrow the attract sky's scratch tiles while the sign is hidden. The
// postcards and their menu overlays leave this part of bank zero untouched.
enum { SKY_FIRST = 192, SKY_HOLD = 18 };
static const uint8_t sky_map[SKY_TILES] = {192, 193, 194, 195, 196, 197};
static uint8_t sky_phase, sky_ticks;

static void paint_sky(void) {
    // Let the LCD finish the short band before replacing its six tiles.
    if (LCDC_REG & LCDCF_ON) while (LY_REG >= 144 || LY_REG < (SKY_Y + 1) * 8) {}
    VBK_REG = 0;
    set_bkg_data(SKY_FIRST, SKY_TILES, postcard_clouds[course_id][sky_phase]);
}

void postcard_sky_mount(void) BANKED {
    paint_sky();
    // The original cells already use palette two, bank zero, no flipping.
    set_bkg_tiles(SKY_X, SKY_Y, SKY_TILES, 1, sky_map);
}

void postcard_sky_tick(void) BANKED {
    if (++sky_ticks < SKY_HOLD) return;
    sky_ticks = 0;
    if (++sky_phase == SKY_STEPS) sky_phase = 0;
    paint_sky();
}
