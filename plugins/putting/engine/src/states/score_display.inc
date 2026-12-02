// Reserve 24 consecutive bank-one tiles for the two 12-tile live HUD rows.
enum { HUD_BASE = 128, HUD_WIDTH = 12 };
static uint8_t tile_buffer[20 * 16], map_row[20];
static const uint8_t bank_one[20] = {8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8};

static void map_text(uint8_t x, uint8_t y, uint8_t width) {
    VBK_REG = 1;
    set_bkg_tiles(x, y, width, 1, bank_one);
    VBK_REG = 0;
    set_bkg_tiles(x, y, width, 1, map_row);
}

static void write_number(char *dest, uint16_t value) {
    char digits[5];
    uint8_t count = 0;
    do {
        digits[count++] = '0' + value % 10;
        value /= 10;
    } while (value);
    while (count) *dest++ = digits[--count];
    *dest = 0;
}

// Rasterise at a five-pixel pitch to keep the mill portrait and hole number.
static void hud_line(uint8_t x, uint8_t y, uint8_t width, uint8_t base, const char *line) {
    memset(tile_buffer, 255, (uint16_t)width * 16);
    for (uint8_t col = 0; *line && col + 4 <= width * 8; ++line, col += 5) {
        const uint8_t *glyph = lettering[*line - ' '];
        uint8_t *tile = &tile_buffer[(col >> 3) * 16 + 2];
        for (uint8_t row = 0; row != 6; ++row, tile += 2) {
            uint16_t ink = ((uint16_t)glyph[row] << 12) >> (col & 7);
            tile[0] &= ~(uint8_t)(ink >> 8);
            tile[1] = tile[0];
            if ((uint8_t)ink) {
                tile[16] &= ~(uint8_t)ink;
                tile[17] = tile[16];
            }
        }
    }
    for (uint8_t i = 0; i != width; ++i) map_row[i] = base + i;
    VBK_REG = 1;
    set_bkg_data(base, width, tile_buffer);
    map_text(x, y, width);
}

static void draw_hud(void) {
    char line[24] = "PAR 0 STROKES ";
    line[4] = '0' + hole->par;
    write_number(line + 14, strokes);
    hud_line(8, 0, HUD_WIDTH, HUD_BASE, line);
    const char *hint = "TAP SHORT HOLD FULL";
    if (state == CHARGE) hint = hold_frames >= FULL_HOLD_FRAMES ? "RELEASE FOR FULL" : "RELEASE FOR SHORT";
    else if (state == ROLL) hint = "ROLLING";
    else if (state == WIN) {
        if (hole_index + 1 < COURSE_HOLES) hint = strokes == 1 ? "ACE!  A NEXT HOLE" : "HOLED! A NEXT HOLE";
        else hint = strokes == 1 ? "ACE! ROUND COMPLETE" : "ROUND COMPLETE";
    }
    hud_line(8, 1, HUD_WIDTH, HUD_BASE + HUD_WIDTH, hint);
    hud_dirty = 0;
}
