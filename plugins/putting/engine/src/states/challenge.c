#pragma bank 255
#include <gb/cgb.h>
#include "actor.h"
#include "palette.h"
#include "system.h"
#include "tour.h"
#include "challenge.h"
#include "challenge_art.inc"

feature_t feature;
uint8_t phase;
static uint8_t ticks;
static const metasprite_t strip[] = {
    METASPR_ITEM(8, -4, 0, 5), METASPR_ITEM(0, 8, 2, 5), METASPR_ITEM(0, 8, 4, 5), METASPR_TERM
};
static const metasprite_t *const frames[] = {strip};
static const spritesheet_t sheet = {.n_metasprites=1, .metasprites=frames};
static const palette_entry_t colors[] = {
    {0,RGB(31,29,18),RGB(28,9,5),RGB(8,5,4)}, {0,RGB(29,31,8),RGB(9,22,7),RGB(1,10,7)},
    {0,RGB(31,30,21),RGB(30,23,11),RGB(16,10,4)}, {0,RGB(22,31,31),RGB(3,20,28),RGB(1,9,16)},
    {0,RGB(31,25,12),RGB(3,19,29),RGB(3,8,12)}, {0,RGB(31,29,12),RGB(22,13,8),RGB(3,5,6)},
    {0,RGB(24,30,9),RGB(6,18,6),RGB(1,9,4)}, {0,RGB(31,31,27),RGB(30,8,6),RGB(6,4,11)}
};
static const palette_entry_t balls[] = {
    {0,RGB(31,31,31),RGB(22,26,28),RGB(1,7,6)}, {0,RGB(31,8,7),RGB(24,3,3),RGB(8,1,2)},
    {0,RGB(31,30,4),RGB(31,18,0),RGB(10,5,1)}, {0,RGB(9,21,31),RGB(3,10,30),RGB(1,3,10)}
};
void paint_ball(void) BANKED {
    if (player_count==1 && !ball_colors[0]) return;
    SprPalette[0]=balls[ball_colors[current_player]];
    set_sprite_palette(0,1,(const palette_color_t *)&SprPalette[0]);
}
static void set_piece(actor_t *a,uint8_t x,uint8_t y,uint8_t tile) {
    a->sprite.ptr=(void *)&sheet;
    a->sprite.bank=CURRENT_BANK;
    a->anim_tick=255;
    a->frame=0;
    a->base_tile=tile;
    a->flags=(a->flags | ACTOR_FLAG_PERSISTENT) & ~(ACTOR_FLAG_DISABLED|ACTOR_FLAG_HIDDEN|ACTOR_FLAG_PINNED);
    a->pos.x=PX_TO_SUBPX(x);
    a->pos.y=PX_TO_SUBPX(y);
}
void obstacle_open(uint8_t index) BANKED {
    feature=layout[course_id*18u+index];
    phase=ticks=0;
    VBK_REG=0;
    uint8_t start=first_pattern[feature.kind];
    set_piece(&actors[6],feature.x,feature.y,8);
    if (feature.kind==TUNNEL) set_piece(&actors[5],feature.exit_x,feature.exit_y,14);
    uint8_t moving=feature.kind==MILL_GATE || feature.kind==BRIDGE || feature.kind==ROTOR;
    set_sprite_data(8,moving?48:feature.kind==TUNNEL?12:6,patterns[start]);
    SprPalette[5]=colors[feature.kind];
    set_sprite_palette(5,1,(const palette_color_t *)&SprPalette[5]);
}
void obstacle_tick(void) BANKED {
    if (feature.kind!=MILL_GATE && feature.kind!=BRIDGE && feature.kind!=ROTOR) return;
    if (++ticks<9) return;
    ticks=0;
    phase=(phase+1u)&7u;
    actors[6].base_tile=8+phase*6u;
}
