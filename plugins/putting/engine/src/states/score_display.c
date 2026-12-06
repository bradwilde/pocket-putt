#pragma bank 255
#include <string.h>
#include "system.h"
#include "data_manager.h"
#include "bankdata.h"
#include "ui.h"
#include "scroll.h"
#include "tour.h"
#include "challenge.h"
#include "score_display.h"
#include "hud.inc"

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

void invalidate_hud(void) BANKED {
    // Scene loading and the field guide may replace the tile map and patterns.
    last_hud_hole = 255;
}

static void draw_strokes(uint16_t strokes, uint8_t par) {
    uint16_t value = strokes;
    uint8_t x = 90;
    memcpy(score_tiles, par == 5 ? hud_par_5 : par == 4 ? hud_par_4 : hud_par_3, sizeof(score_tiles));
    if (player_count>1) {
        // Keep the hole plaque and par. The gold player number and initials
        // occupy the old STROKES legend; the large counter stays on the right.
        memset(score_tiles+64,255,80);
        for (uint8_t i=0;i<5;++i) {
            const uint8_t *face = !i ? hud_letters+15*6 :
                i==1 ? hud_digits+(current_player+1u)*6 :
                hud_letters+(player_names[current_player][i-2]-'A')*6;
            uint8_t px=34u+i*6u+(i>1 ? 3u:0u);
            uint8_t *tile=score_tiles+(px>>3)*16+2;
            for(uint8_t y=0;y<6;++y,tile+=2) {
                uint16_t mask=((uint16_t)face[y]<<12)>>(px&7);
                if(i>1) tile[0]&=~(mask>>8);
                tile[1]&=~(mask>>8);
                if(i>1) tile[16]&=~mask;
                tile[17]&=~mask;
            }
        }
    }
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

static const uint8_t *result_label(uint16_t strokes, uint8_t par) {
    if (strokes == 1) return hud_result_ace;
    if (strokes < par) {
        uint8_t under = par - strokes;
        if (under >= 3) return hud_result_albatross;
        if (under == 2) return hud_result_eagle;
        return hud_result_birdie;
    }
    if (strokes == par) return hud_result_par;
    if (strokes == par + 1u) return hud_result_bogey;
    if (strokes == par + 2u) return hud_result_double;
    return hud_result_holed;
}

static void draw_meter(uint8_t fresh, uint8_t power_level) {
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

static const uint8_t *const labels[] = {hud_mill,hud_slope,hud_sand,hud_water,hud_bridge,hud_tunnel,hud_rough,hud_rotor};
static uint8_t last_player;
void paint_hud(uint8_t hole_index, uint8_t state, uint16_t strokes,
               uint8_t power_level, uint8_t bank_read, uint8_t scouting) BANKED {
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
    if (new_hole || strokes != last_hud_strokes || last_player != current_player) draw_strokes(strokes,course_pars[hole_index]);

    if (state == CHARGE || state == ROLL) {
        uint8_t fresh = new_hole || (last_hud_state != CHARGE && last_hud_state != ROLL);
        if (fresh || last_hud_state != state)
            set_bkg_data(HUD_STATUS, 4, state == CHARGE ? hud_release : hud_rolling);
        draw_meter(fresh,power_level);
    } else if (state == WIN) {
        set_bkg_data(HUD_STATUS, 6, result_label(strokes,course_pars[hole_index]));
        set_bkg_data((uint8_t)(HUD_STATUS + 6u), 6, (player_count>1 || hole_index != ROUND_LAST_HOLE) ? hud_next_key : hud_card_key);
    } else if (state == DROP) {
        set_bkg_data(HUD_STATUS,6,hud_water_penalty);
        set_bkg_data((uint8_t)(HUD_STATUS+6u),6,hud_next_key);
    } else if (challenge && !scouting && !bank_read) {
        set_bkg_data(HUD_STATUS,6,labels[feature.kind]);
        set_bkg_data((uint8_t)(HUD_STATUS+6u),6,hud_aim_power);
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
    last_player = current_player;
}
