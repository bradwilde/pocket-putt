#pragma bank 255
#include <gb/cgb.h>
#include <string.h>
#include "system.h"
#include "bankdata.h"
#include "tour.h"
#include "round_history.h"
#include "scores.h"

uint8_t player_count, match_play, current_player, challenge;
char player_names[4][4];
uint8_t solo_name_set;
uint8_t ball_colors[4], holes_won[4], course_pars[18];
uint16_t totals[4], cards[4][18];
tour_stats_t career;
static uint8_t ready, active, serial;

// Bank 3, after all eighteen scoreboards. The old career stays at 0xa500.
// Commit the tag last. An interrupted write leaves the older copy intact.
typedef struct {
    uint8_t tag, version, serial;
    tour_stats_t data;
    uint8_t check;
} career_save_t;
static volatile career_save_t *const slots = (volatile career_save_t *)0xac00;
static uint8_t checksum(const volatile career_save_t *save, uint8_t length) {
    const volatile uint8_t *p = (const volatile uint8_t *)&save->data;
    uint8_t c = save->serial ^ 0x63;
    for (uint8_t i=0; i<length; ++i)
        c = ((c<<1) | (c>>7)) ^ p[i];
    return c;
}
static uint8_t valid(const volatile career_save_t *save) {
    return save->tag == 0x9a && save->version == 2 && save->data.sound <= 1 &&
           save->data.intros <= 1 && save->data.lighting < 3 && checksum(save, sizeof(tour_stats_t)) == save->check;
}
// 2.0 used six personal bests. Validate both 35-byte copies before
// importing the counters, scores and five trailing settings/trophy bytes.
static void import_v1(void) {
    enum { PREFIX = 26, LENGTH = PREFIX + 5, STRIDE = LENGTH + 4 };
    const volatile uint8_t *raw = (const volatile uint8_t *)0xa500;
    uint8_t found = 0;
    for (uint8_t slot=0; slot<2; ++slot, raw+=STRIDE) {
        if (raw[0]!=0x9a || raw[1]!=1 || raw[3+PREFIX+1]>1 || raw[3+PREFIX+2]>1 ||
            raw[3+PREFIX+3]>2 || checksum((const volatile career_save_t *)raw,LENGTH)!=raw[3+LENGTH])
            continue;
        if (found && (uint8_t)(raw[2]-serial)!=1) continue;
        found=1;
        serial=raw[2];
        memcpy(&career, (const void *)(raw+3), PREFIX);
        memcpy(&career.trophies, (const void *)(raw+3+PREFIX), LENGTH-PREFIX);
    }
}
void tour_init(void) BANKED {
    if (ready) return;
    ready = player_count = 1;
    memcpy(player_names, "ACE\0BEE\0CAT\0DOC", sizeof(player_names));
    for (uint8_t i=0; i<4; ++i) ball_colors[i]=i;
    career.sound = career.intros = 1;
    uint8_t old = _current_ram_bank;
    SWITCH_RAM_BANK(3, RAM_BANKS_ONLY);
    uint8_t a = valid(slots), b = valid(slots+1);
    if (a || b) {
        active = b && (!a || (uint8_t)(slots[1].serial - slots[0].serial)==1);
        serial = slots[active].serial;
        career = slots[active].data;
    } else import_v1();
    SWITCH_RAM_BANK(old, RAM_BANKS_AND_FLAGS);
}
void tour_save(void) BANKED {
    uint8_t old = _current_ram_bank;
    SWITCH_RAM_BANK(3, RAM_BANKS_ONLY);
    active ^= 1;
    volatile career_save_t *save = slots + active;
    save->tag = 0;
    save->version = 2;
    save->serial = ++serial;
    save->data = career;
    save->check = checksum(save, sizeof(tour_stats_t));
    save->tag = 0x9a;
    SWITCH_RAM_BANK(old, RAM_BANKS_AND_FLAGS);
}
void tour_reset(void) BANKED {
    memset(cards,0,sizeof(cards));
    memset(totals,0,sizeof(totals));
    memset(holes_won,0,sizeof(holes_won));
    memset(course_pars,0,sizeof(course_pars));
}
void tour_score_hole(uint8_t h) BANKED {
    if (player_count == 1) return;
    uint8_t tied=0, best=0;
    for (uint8_t i=1; i<player_count; ++i) {
        if (cards[i][h] < cards[best][h]) { best=i; tied=0; }
        else if (cards[i][h] == cards[best][h]) tied=1;
    }
    if (!tied) ++holes_won[best];
}
static uint16_t add(uint16_t a, uint16_t b) {
    uint16_t sum = a+b;
    return sum<a ? UINT16_MAX : sum;
}
void tour_finish(void) BANKED {
    // One device career, counting every golfer's completed card.
    uint8_t par=0, tied=0, top=0, board=course_id*3u+round_mode;
    for (uint8_t h=ROUND_FIRST_HOLE; h<=ROUND_LAST_HOLE; ++h) par+=course_pars[h];
    career.trophies |= 1;
    if (round_mode == ROUND_ALL) career.courses |= 1u<<course_id;
    if ((career.courses & 3) == 3) career.trophies |= 16;
    if (career.courses == 7) career.trophies |= 64;
    for (uint8_t p=0; p<player_count; ++p) {
        career.rounds=add(career.rounds,1);
        career.strokes=add(career.strokes,totals[p]);
        if (!challenge && (!career.best[board] || totals[p]<career.best[board]))
            career.best[board]=totals[p];
        if (totals[p]<par) {
            career.trophies |= 2;
            if (course_id==COURSE_MAGNOLIA && round_mode==ROUND_ALL) career.trophies |= 8;
        }
        for (uint8_t h=ROUND_FIRST_HOLE; h<=ROUND_LAST_HOLE; ++h) {
            uint16_t score=cards[p][h];
            career.holes=add(career.holes,1);
            if (score==1) { career.aces=add(career.aces,1); career.trophies |= 4; }
            else if (score==course_pars[h]-1u) career.birdies=add(career.birdies,1);
            else if (score==course_pars[h]-2u) career.eagles=add(career.eagles,1);
        }
        if (p) {
            if (match_play ? holes_won[p]>holes_won[top] : totals[p]<totals[top]) { top=p; tied=0; }
            else if (match_play ? holes_won[p]==holes_won[top] : totals[p]==totals[top]) tied=1;
        }
    }
    if (player_count>1 && !tied) { career.wins=add(career.wins,1); career.trophies |= 32; }
    tour_save();
    if (player_count > 1) history_append(NULL);
    else record_round(totals[0]);
}
