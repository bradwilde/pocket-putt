// Only tiles 128..151 in VRAM bank 1 belong to the HUD. Course art supplies
// the landmark name and number at the left. All holes share palette 0.
// GB Studio's window layer stays above the scrolling course through line 15.
extern uint8_t overlay_cut_scanline;
enum { HUD_BASE = 128, HUD_WIDTH = 12, HUD_STATUS = HUD_BASE + HUD_WIDTH,
       METER_BASE = HUD_STATUS + 4 };
static const uint8_t hud_attributes[24] = {
    8,8,8,8,8,8,8,8,8,8,8,8, 8,8,8,8,8,8,8,8,8,8,8,8
};
static const uint8_t hud_map[24] = {
    128,129,130,131,132,133,134,135,136,137,138,139,
    140,141,142,143,144,145,146,147,148,149,150,151
};
static uint8_t score_tiles[HUD_WIDTH * 16];
static uint8_t last_hud_hole = 255, last_hud_state, last_meter_level;
static uint16_t last_hud_strokes;

static void invalidate_hud(void) {
    // Scene loading and the field guide may replace the tile map and patterns.
    last_hud_hole = 255;
}

static void draw_strokes(void) {
    uint16_t value = strokes;
    uint8_t x = 90;
    memcpy(score_tiles, hole->par == 5 ? hud_par_5 : hole->par == 4 ? hud_par_4 : hud_par_3, sizeof(score_tiles));
    do {
        const uint8_t *face = hud_digits + (value % 10) * 6;
        uint8_t *tile = score_tiles + (x >> 3) * 16 + 2;
        for (uint8_t y = 0; y < 6; ++y, tile += 2) {
            uint16_t mask = ((uint16_t)face[y] << 12) >> (x & 7);
            tile[0] &= ~(uint8_t)(mask >> 8);
            tile[1] &= ~(uint8_t)(mask >> 8);
            if ((uint8_t)mask) {
                tile[16] &= ~(uint8_t)mask;
                tile[17] &= ~(uint8_t)mask;
            }
        }
        value /= 10;
        x -= 5;
    } while (value);
    set_bkg_data(HUD_BASE, HUD_WIDTH, score_tiles);
}

static const uint8_t *result_label(void) {
    if (strokes == 1) return hud_result_ace;
    if (strokes < hole->par) {
        uint8_t under = hole->par - strokes;
        if (under >= 3) return hud_result_albatross;
        if (under == 2) return hud_result_eagle;
        return hud_result_birdie;
    }
    if (strokes == hole->par) return hud_result_par;
    if (strokes == hole->par + 1u) return hud_result_bogey;
    if (strokes == hole->par + 2u) return hud_result_double;
    return hud_result_holed;
}

static void draw_meter(uint8_t fresh) {
    // Charge climbs monotonically, so each newly lit notch normally costs
    // one 16-byte write. Holding full power costs no additional VRAM traffic.
    if (fresh) {
        set_bkg_data(METER_BASE, POWER_LEVELS, hud_meter_off);
        last_meter_level = 0;
    }
    if (power_level > last_meter_level) {
        set_bkg_data(METER_BASE + last_meter_level, power_level - last_meter_level,
                     hud_meter_on + (uint16_t)last_meter_level * 16);
        last_meter_level = power_level;
    }
}

static void draw_hud(void) {
    uint8_t new_hole = last_hud_hole != hole_index;
    if (new_hole) {
        // The scene painting owns each plaque's patterns and CGB attributes,
        // including flipped tiles. Mirror them onto the fixed window map.
        for (uint8_t y = 0; y < 2; ++y) {
            uint8_t offset = y * image_tile_width;
            VBK_REG = 0;
            SetBankedWinTiles(0, y, 8, 1, image_ptr + offset, image_bank);
            VBK_REG = 1;
            SetBankedWinTiles(0, y, 8, 1, image_attr_ptr + offset, image_attr_bank);
        }
        set_win_tiles(8, 0, HUD_WIDTH, 2, hud_attributes);
        VBK_REG = 0;
        set_win_tiles(8, 0, HUD_WIDTH, 2, hud_map);
        overlay_cut_scanline = 15;
        ui_set_pos(0, 0);
    }
    VBK_REG = 1;
    if (new_hole || strokes != last_hud_strokes) draw_strokes();

    if (state == CHARGE || state == ROLL) {
        uint8_t fresh = new_hole || (last_hud_state != CHARGE && last_hud_state != ROLL);
        if (fresh || last_hud_state != state)
            set_bkg_data(HUD_STATUS, 4, state == CHARGE ? hud_release : hud_rolling);
        draw_meter(fresh);
    } else if (state == WIN) {
        set_bkg_data(HUD_STATUS, 6, result_label());
        set_bkg_data((uint8_t)(HUD_STATUS + 6u), 6, hole_index + 1 < COURSE_HOLES ? hud_next_key : hud_card_key);
    } else if (scroll_y_max) {
        set_bkg_data(HUD_STATUS, 4, hud_putt);
        set_bkg_data((uint8_t)(HUD_STATUS + 4u), 4, bank_read ? hud_bank_active : hud_bank);
        set_bkg_data((uint8_t)(HUD_STATUS + 8u), 4, scouting ? hud_look_active : hud_look);
    } else {
        set_bkg_data(HUD_STATUS, 6, hud_aim_power);
        set_bkg_data((uint8_t)(HUD_STATUS + 6u), 6, bank_read ? hud_bank_read : hud_read_key);
    }
    VBK_REG = 0;
    last_hud_state = state;
    last_hud_hole = hole_index;
    last_hud_strokes = strokes;
    hud_dirty = 0;
}
