#pragma bank 255

#include <gb/cgb.h>
#include "living_course.h"
#include "bankdata.h"
#include "data_manager.h"
#include "palette.h"
#include "fade_manager.h"
#include "park_results.h"

typedef struct {
    const uint8_t *frames;
    const uint16_t *cells;
    uint8_t bank, count, visitors;
} living_scene_t;
#include "living_frames.inc"

// GB Studio may relocate a tile into either VRAM bank as art is edited.
// Resolve once per load, from the entire scene rather than the visible map.
static uint8_t tile_ids[LIVING_CAPACITY], tile_banks[LIVING_CAPACITY];
static const living_scene_t *scene_art;
static const uint8_t *pixels, *first_frame, *resting;
static uint8_t visit_phase, night;
static uint8_t staged, pose, hold, mill_row, mill_first;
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
            // Window glass, blossoms and fireflies share the brightest ink.
            // Keep the rail, HUD and flag ramps independent of this glow.
            if (light == 2 && (i == 16 || i == 24 || (i == 20 && course_id != COURSE_PELICAN))) {
                r = 31; g = i == 16 ? 29 : 25; b = i == 16 ? 14 : 11;
            }
            colors[i] = CGB_COLOR(r,g,b);
        }
    }
    if (!fade_timer) set_bkg_palette(1, 7, (const palette_color_t *)(BkgPalette + 1));
}

void course_ambience_init(uint8_t hole_index, uint8_t light) BANKED {
    scene_art = &living_scenes[course_id * COURSE_HOLES + hole_index];
    light_course(light);
    for (uint8_t i = 0; i < scene_art->count; ++i) {
        uint16_t k = scene_art->cells[i];
        tile_ids[i] = ReadBankedUBYTE(image_ptr + k, image_bank);
        tile_banks[i] = (ReadBankedUBYTE(image_attr_ptr + k, image_attr_bank) >> 3) & 1;
    }
    night = light == 2;
    uint16_t stride = (uint16_t)scene_art->count << 7;
    first_frame = scene_art->frames + (night ? stride : 0);
    resting = scene_art->frames + stride * 2;
    pixels = first_frame;
    visit_phase = 0;
    pose = staged = hold = 0;
    mill_row = 0;
    mill_first = TRUE;
    sails = living_frames_0;
}

void course_ambience_tick(void) BANKED {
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
    // as a unit. A larger landmark streams over several frames.
    uint8_t count = scene_art->count;
    uint8_t budget = 5;
    uint8_t end = count - scene_art->visitors;
    do {
        // Defer at the end of VBlank so a partially uploaded animal or
        // flag cannot be scanned out on the next frame.
        while (LY_REG >= 145) {}
        const uint8_t *src = pixels;
        if (!night && visit_phase && staged >= end)
            src = resting + ((staged - end) << 4);
        VBK_REG = tile_banks[staged];
        SetBankedBkgData(tile_ids[staged++], 1, src, scene_art->bank);
        pixels += 16;
    } while (staged < count && --budget);
    VBK_REG = 0;
    if (staged != count) return;
    staged = 0;
    hold = scene_art == living_scenes ? 2 : 8;
    mill_row = 0;
    if (++pose == LIVING_PHASES) {
        pose = 0;
        pixels = first_frame;
        visit_phase = (visit_phase + 1) & 3;
        sails = living_frames_0;
    }
}
