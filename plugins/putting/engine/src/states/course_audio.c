#pragma bank 255

#include "course_audio.h"
#include "music_manager.h"
#include "scroll.h"
#include "tour.h"

// The title and records use GB Studio's song driver. On the green the two
// pulse channels trade phrases over a soft wave bass. A shot always owns
// pulse 2 and noise first. If busy, omit that response and stay in time.
typedef struct {
    uint8_t frames, lead, reply, bass;
} phrase_step_t;
#include "course_music.inc"

static const phrase_step_t *score, *step;
static uint8_t last_frame, until_note, until_surf, water_y, wash, load_wave;
static uint16_t until_bird;
static const uint8_t soft_bass[] = {
    0x88,0x9a,0xbc,0xcc,0xcc,0xba,0xa9,0x98,
    0x87,0x76,0x65,0x44,0x44,0x45,0x67,0x78
};

// Register packets run from the existing 256 Hz sound timer. Natural calls
// have minimal priority and yield even if the shot lands mid-syllable.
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
static const uint8_t gull[] = {
    NOTE(8,1890,0x21), NOTE(6,1911,0x21), NOTE(7,1925,0x31), NOTE(9,1931,0x31),
    NOTE(9,1927,0x21), NOTE(8,1918,0x21), NOTE(8,1907,0x21), NOTE(9,1891,0x11),
    0xf0, 0xf0, NOTE(9,1921,0x21), NOTE(9,1912,0x21), NOTE(8,1898,0x11), 0x01,0x07
};

void course_audio_init(uint8_t hole_index) BANKED {
    // Enter on successive four-bar phrases so short holes aren't a loop
    // of the opening bars. Keep a beat of silence after the scene fade.
    uint8_t section = hole_index & 3;
    water_y = 0;
    if (course_id == COURSE_PARK) {
        score = park_score;
        step = score + park_starts[section];
        if (hole_index == 7) water_y = 95;
        if (hole_index == 14) water_y = 53;
    } else if (course_id == COURSE_MAGNOLIA) {
        score = magnolia_score;
        step = score + magnolia_starts[section];
        if (hole_index == 11) water_y = 79;
    } else {
        score = bay_score;
        step = score + bay_starts[section];
    }
    last_frame = (uint8_t)sys_time;
    until_note = 100;
    until_bird = 310 + ((uint16_t)hole_index << 3);
    until_surf = 108;
    wash = 0;
    load_wave = TRUE;
}

static void play_step(void) {
    uint16_t period;
    if (step->lead) {
        period = periods[step->lead];
        NR10_REG = 0;
        NR11_REG = course_id == COURSE_MAGNOLIA ? 0x80 : 0x40;
        NR12_REG = course_id == COURSE_MAGNOLIA ? 0x47 : course_id == COURSE_PARK ? 0x44 : 0x53;
        NR13_REG = (uint8_t)period;
        NR14_REG = 0x80 | (period >> 8);
    }
    if (step->reply && sfx_play_bank == SFX_STOP_BANK) {
        period = periods[step->reply];
        NR21_REG = course_id == COURSE_PELICAN ? 0x1c : 0x80;
        NR22_REG = course_id == COURSE_MAGNOLIA ? 0x35 : 0x33;
        NR23_REG = (uint8_t)period;
        NR24_REG = 0xc0 | (period >> 8);
    }
    if (step->bass) {
        if (load_wave) {
            NR30_REG = 0;
            for (uint8_t i = 0; i < 16; ++i) _AUD3WAVERAM[i] = soft_bass[i];
            load_wave = FALSE;
        }
        period = periods[step->bass];
        NR30_REG = 0x80;
        NR31_REG = course_id == COURSE_MAGNOLIA ? 78 : 154;
        NR32_REG = 0x60;
        NR33_REG = (uint8_t)period;
        NR34_REG = 0xc0 | (period >> 8);
    }
    ++step;
    if (!step->frames) step = score;
}

// Short overlapping washes swell and recede at the Bay. Inland, the water
// gets louder when the fall or fountain scrolls into view. Hardware volume
// envelopes fade to silence even when the player pauses or opens the guide.
static void water(void) {
    static const uint8_t breakers[] = {0x12,0x15,0x24,0x25,0x25,0x24,0x17,0x14};
    if (sfx_play_bank != SFX_STOP_BANK) return;
    if (course_id == COURSE_PELICAN) {
        NR42_REG = breakers[wash & 7];
        NR43_REG = wash & 4 ? 0x54 : 0x56;
    } else {
        if (!water_y || scroll_y > water_y + 36) return;
        NR42_REG = scroll_y > water_y ? 0x15 : 0x25;
        NR43_REG = wash & 1 ? 0x45 : 0x46;
    }
    NR44_REG = 0x80;
    ++wash;
}

void course_audio_tick(void) BANKED {
    if (!career.sound || music_current_track_bank != MUSIC_STOP_BANK) return;
    uint8_t now = (uint8_t)sys_time;
    uint8_t elapsed = now - last_frame;
    last_frame = now;
    if (!elapsed) return;
    // Ignore elapsed time in a blocking menu, while accounting for frames
    // spent scrolling or redrawing terrain. Never catch up in a busy loop.
    if (elapsed > 8) elapsed = 1;
    if (until_bird <= elapsed) {
        until_bird = 476 + now;
        if (sfx_play_bank == SFX_STOP_BANK) {
            const uint8_t *call = career.lighting == 2 ? cricket : course_id == COURSE_MAGNOLIA ? robin :
                                  course_id == COURSE_PELICAN ? gull : warbler;
            music_play_sfx(CURRENT_BANK, call, MUSIC_CH_2, MUSIC_SFX_PRIORITY_MINIMAL);
        }
    } else until_bird -= elapsed;
    if (until_surf <= elapsed) {
        water();
        until_surf = course_id == COURSE_PELICAN ? 13 : 8;
    } else until_surf -= elapsed;
    if (until_note <= elapsed) {
        until_note += step->frames;
        play_step();
    }
    until_note -= elapsed;
}

void course_audio_stop(void) BANKED {
    // Leave no hanging voice when the jingle or a menu takes ownership.
    if (music_sfx_priority == MUSIC_SFX_PRIORITY_MINIMAL) {
        sfx_reset_sample();
        music_mute_mask = MUTE_MASK_NONE;
    }
    music_sound_cut();
    NR30_REG = 0;
    // A following golfer can resume this phrase after the cup fanfare,
    // which loads its own wave instrument.
    load_wave = TRUE;
    until_note = 25;
    until_surf = 32;
}
