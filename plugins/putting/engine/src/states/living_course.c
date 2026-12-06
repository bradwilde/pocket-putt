#pragma bank 255

#include <gb/cgb.h>
#include "living_course.h"
#include "bankdata.h"
#include "data_manager.h"
#include "palette.h"
#include "fade_manager.h"
#include "music_manager.h"
#include "park_results.h"

typedef struct {
    const uint8_t *frames;
    const uint16_t *cells;
    uint8_t bank, count;
} living_scene_t;
#include "living_frames.inc"

// GB Studio may relocate a tile into either VRAM bank as art is edited.
// Resolve once per load, from the entire scene rather than the visible map.
static uint8_t tile_ids[LIVING_CAPACITY], tile_banks[LIVING_CAPACITY];
static const living_scene_t *scene_art;
static const uint8_t *pixels;
static uint8_t staged, pose, hold, chirp_delay, night, mill_row, mill_first;
static const uint8_t *sails;

// Read fresh native colors on every restore instead of repeatedly tinting
// an already tinted palette. The normal fade and book restore use BkgPalette.
extern UBYTE do_load_palette(palette_entry_t *dest, const palette_t *palette, UBYTE bank) BANKED;
static void light_course(uint8_t light) {
    const scene_t *scene = current_scene.ptr;
    far_ptr_t palette;
    ReadBankedFarPtr(&palette, (const uint8_t *)&scene->palette, current_scene.bank);
    do_load_palette(BkgPalette, palette.ptr, palette.bank);
    if (light) {
        uint16_t *colors = (uint16_t *)BkgPalette;
        for (uint8_t i = 4; i < 32; ++i) {
            // Keep the pin enamel and its highlight bright over the fairway.
            if (i == 12 || i == 13) continue;
            uint16_t color = colors[i];
            uint8_t r = color & 31, g = (color >> 5) & 31, b = (color >> 10) & 31;
            if (light == 1) {
                // Warm, amber highlights and plummy shadows.
                r = r + ((31 - r) >> 2);
                g -= g >> 3;
                b = b - (b >> 2) + (r < 16 ? 3 : 1);
            } else {
                // Blue shadows, silver highlights. Preserve dark rail edges
                // and a brighter strip of turf for sight dots and the cup.
                r = (r >> 1) + (b >> 3);
                g = (g >> 1) + (g >> 3);
                b = b - (b >> 2) + 5;
                if ((i >> 2) == 2 || i == 14) {
                    g += 3;
                    b += 2;
                }
            }
            colors[i] = CGB_COLOR(r,g,b);
        }
    }
    if (!fade_timer) set_bkg_palette(1, 7, (const palette_color_t *)(BkgPalette + 1));
}

// Quiet channel-two calls, preemptible by a putt, a bounce or the cup.
#define NOTE(t, pitch, vol) ((uint8_t)(((t)-1u)*16u+1u)), 0x79, ((uint8_t)(128u-(t))), (vol), \
                            ((uint8_t)((pitch)&255u)), ((uint8_t)(0xc0u|((pitch)>>8)))
static const uint8_t warbler[] = {
    NOTE(6,1964,0x21), NOTE(6,1976,0x31), NOTE(9,1983,0x21), 0xf0,
    NOTE(7,1973,0x21), NOTE(8,1967,0x21), 0x01,0x07
};
static const uint8_t robin[] = {
    NOTE(8,1952,0x31), NOTE(10,1962,0x21), 0xf0, 0xf0,
    NOTE(6,1970,0x21), NOTE(6,1979,0x21), NOTE(10,1973,0x21), 0x01,0x07
};
static const uint8_t cricket[] = {
    NOTE(4,2001,0x21), 0x40, NOTE(4,2000,0x21), 0x40, NOTE(4,2001,0x21), 0x01,0x07
};

void course_ambience_init(uint8_t hole_index, uint8_t light) BANKED {
    scene_art = &living_scenes[course_id * COURSE_HOLES + hole_index];
    light_course(light);
    for (uint8_t i = 0; i < scene_art->count; ++i) {
        uint16_t k = scene_art->cells[i];
        tile_ids[i] = ReadBankedUBYTE(image_ptr + k, image_bank);
        tile_banks[i] = (ReadBankedUBYTE(image_attr_ptr + k, image_attr_bank) >> 3) & 1;
    }
    pixels = scene_art->frames;
    pose = staged = hold = 0;
    night = light == 2;
    chirp_delay = 30 + hole_index;
    mill_row = 0;
    mill_first = TRUE;
    sails = living_frames_0;
}

void course_ambience_tick(uint8_t sound) BANKED {
    if (hold) { --hold; return; }
    // The mill fills six rows on the fixed first hole. Upload a single
    // hidden row per tick, so even a long shot midway through cannot leave
    // half-rotated sails. The original scene uses 179..191 in high bank 1,
    // the HUD uses 128..151. Pages fit entirely in the unused space.
    if (scene_art == living_scenes && mill_row < 7) {
        const uint8_t *page = mill_maps + ((pose & 1) ? 36 : 0);
        if (mill_row < 6) {
            VBK_REG = 1;
            SetBankedBkgData(page[mill_row * 6], 6, sails, BANK(living_frames_0));
            sails += 96;
            VBK_REG = 0;
        } else {
            if (mill_first) {
                VBK_REG = 1;
                set_bkg_tiles(0, 2, 6, 6, mill_attrs);
                VBK_REG = 0;
                mill_first = FALSE;
            }
            set_bkg_tiles(0, 2, 6, 6, page);
        }
        ++mill_row;
        return;
    }
    // Bounded transfers. The flag is always in the first batch and appears
    // as a unit. A larger landmark streams over several idle frames.
    uint8_t count = scene_art->count;
    uint8_t budget = 6;
    do {
        VBK_REG = tile_banks[staged];
        SetBankedBkgData(tile_ids[staged++], 1, pixels, scene_art->bank);
        pixels += 16;
    } while (staged < count && --budget);
    VBK_REG = 0;
    if (staged != count) return;
    staged = 0;
    hold = scene_art == living_scenes ? 2 : 8;
    mill_row = 0;
    if (++pose == LIVING_PHASES) {
        pose = 0;
        pixels = scene_art->frames;
        sails = living_frames_0;
    }
    if (!--chirp_delay) {
        chirp_delay = 60 + ((uint8_t)sys_time & 31);
        if (sound && sfx_play_bank == SFX_STOP_BANK) {
            const uint8_t *call = night ? cricket : course_id == COURSE_MAGNOLIA ? robin : warbler;
            music_play_sfx(CURRENT_BANK, call, MUSIC_CH_2, MUSIC_SFX_PRIORITY_MINIMAL);
        }
    }
}
