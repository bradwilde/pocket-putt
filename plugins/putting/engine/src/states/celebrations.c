#pragma bank 255

#include <gb/cgb.h>
#include "actor.h"
#include "system.h"
#include "tour.h"
#include "celebrations.h"
#include "celebration_art.inc"

// Use one of the six persistent aim dots while the sight is hidden. The
// engine draws the whole effect into its normal double-buffered OAM list.
// These are OBJ tiles below the signed background region, even on the
// largest greens. Never touch the field tiles or the scrolling HUD.
enum { FX_TILE = 64, FX_PALETTE = 6, SOLO_BURST = 17, PODIUM_BURST = 33 };
static const spritesheet_t victory_sheet = {
    .n_metasprites = 49,
    .metasprites = victory_frames
};
static const palette_color_t spark_colors[] = {
    RGB(0,0,0), RGB(31,24,6), RGB(1,6,7), RGB(31,31,26),
    RGB(0,0,0), RGB(31,10,10), RGB(2,15,16), RGB(12,31,29)
};
static far_ptr_t dot_sprite;
static upoint16_t dot_pos;
static uint8_t dot_tile, dot_flags, dot_frame, dot_tick, in_use, tick, party;

static void attach(void) {
    actor_t *dot = &actors[1];
    if (!in_use || dot->sprite.ptr != (void *)&victory_sheet || dot->sprite.bank != CURRENT_BANK) {
        dot_sprite = dot->sprite;
        dot_pos = dot->pos;
        dot_tile = dot->base_tile;
        dot_frame = dot->frame;
        dot_tick = dot->anim_tick;
        dot_flags = dot->flags;
    }
    in_use = TRUE;
    tick = 0;
    dot->sprite.bank = CURRENT_BANK;
    dot->sprite.ptr = (void *)&victory_sheet;
    dot->base_tile = FX_TILE;
    dot->anim_tick = 255;
    dot->pos.x = PX_TO_SUBPX(80);
    dot->pos.y = PX_TO_SUBPX(32);
    dot->flags = (dot->flags | ACTOR_FLAG_PINNED) & ~(ACTOR_FLAG_DISABLED | ACTOR_FLAG_HIDDEN);
    VBK_REG = 0;
    set_sprite_data(FX_TILE + 20, 12, sparks);
    set_sprite_palette(FX_PALETTE, 2, spark_colors);
}

void celebrate_close(void) BANKED {
    if (!in_use) return;
    actor_t *dot = &actors[1];
    dot->sprite = dot_sprite;
    dot->pos = dot_pos;
    dot->base_tile = dot_tile;
    dot->frame = dot_frame;
    dot->anim_tick = dot_tick;
    dot->flags = dot_flags;
    in_use = FALSE;
}

void celebrate_open(uint8_t par, uint16_t strokes) BANKED {
    uint8_t label;
    if (strokes == 1) label = 0;
    else if (strokes < par) label = par - strokes >= 3 ? 1 : 4 - (par - strokes);
    else if (strokes == par) label = 4;
    else if (strokes == par + 1u) label = 5;
    else if (strokes == par + 2u) label = 6;
    else label = 7;
    attach();
    set_sprite_data(FX_TILE, 20, ribbons + (uint16_t)label * 320u);
    party = strokes < par;
    actors[1].pos.y = PX_TO_SUBPX(24);
    actors[1].frame = party;
}

void celebrate_tick(void) BANKED {
    // The ribbon drops into place, overshoots slightly, then settles.
    static const uint8_t bounce[] = {24,26,29,32,35,37,38,38,37,35,34,33,33,34};
    if (!in_use || tick >= 144) return;
    ++tick;
    if (tick < sizeof(bounce)) actors[1].pos.y = PX_TO_SUBPX(bounce[tick]);
    if (party) actors[1].frame = tick < 144 ? 1 + ((tick >> 2) & 15) : 0;
}

void fireworks_open(void) BANKED {
    attach();
    actors[1].frame = player_count > 1 ? PODIUM_BURST : SOLO_BURST;
}

void fireworks_tick(void) BANKED {
    if (!in_use) return;
    ++tick;
    actors[1].frame = (player_count > 1 ? PODIUM_BURST : SOLO_BURST) + ((tick >> 2) & 15);
}
