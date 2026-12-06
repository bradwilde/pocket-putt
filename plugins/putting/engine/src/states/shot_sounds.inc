// GB Studio SFX packets. The timer runs at 256 Hz. Length counters silence
// each voice independently, leaving space between the cup's three contacts.
#define SFX_FRAME(ticks, voices) ((uint8_t)(((ticks) - 1u) * 16u + (voices)))
#define PULSE(duty, length, envelope, pitch) \
    0x79, ((uint8_t)((duty) * 64u + 64u - (length))), (envelope), \
    ((pitch) & 0xff), (0xc0 | ((pitch) >> 8))
#define NOISE(length, envelope, filter) \
    0x7b, (64 - (length)), (envelope), (filter), 0xc0
#define SFX_END 0x01, 0x07

// A bright, narrow tick with a little grit on contact.
static const uint8_t putter_tap[] = {
    SFX_FRAME(8, 2), PULSE(0, 6, 0x91, 1928), NOISE(2, 0x61, 0x22),
    SFX_END
};

// A lower, rounder wooden knock.
static const uint8_t rail_knock[] = {
    SFX_FRAME(14, 2), PULSE(2, 12, 0x91, 1580), NOISE(4, 0x71, 0x47),
    SFX_END
};

// The ball rattles into the cup, then a quick E-G-C arpeggio rings out.
static const uint8_t cup_drop[] = {
    SFX_FRAME(9, 2), PULSE(1, 8, 0xa1, 1840), NOISE(3, 0x71, 0x35),
    SFX_FRAME(10, 2), PULSE(2, 9, 0x81, 1692), NOISE(4, 0x51, 0x43),
    SFX_FRAME(8, 1), PULSE(2, 7, 0x61, 1516),
    SFX_FRAME(11, 1), PULSE(1, 10, 0x82, 1849),
    SFX_FRAME(14, 1), PULSE(1, 13, 0x92, 1881),
    SFX_FRAME(16, 1), PULSE(2, 32, 0xa1, 1923),
    SFX_FRAME(16, 0),
    SFX_END
};


// Short wash of noise with a descending bubble.
static const uint8_t splash_sound[] = {
    SFX_FRAME(12, 2), PULSE(2, 10, 0x61, 1830), NOISE(11, 0x73, 0x36),
    SFX_FRAME(12, 1), PULSE(2, 11, 0x52, 1698),
    SFX_FRAME(15, 1), PULSE(2, 14, 0x42, 1432),
    SFX_END
};
