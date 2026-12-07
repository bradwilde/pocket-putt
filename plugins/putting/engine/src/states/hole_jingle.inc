// Two bars in 6/8. An eighth lasts 40 audio ticks at 256 Hz. Split waits
// into packets of at most 16 ticks without retriggering the instruments.
#define EIGHTH(n, ...) SFX_FRAME(16, n), __VA_ARGS__, SFX_FRAME(16, 0), SFX_FRAME(8, 0)
#define SIXTEENTH(n, ...) SFX_FRAME(16, n), __VA_ARGS__, SFX_FRAME(4, 0)

enum { E4 = 1650, F4 = 1673, G4 = 1714, B4 = 1783, C5 = 1798, D5 = 1825,
       E5 = 1849, G5 = 1881, A5 = 1899, B5 = 1915, C6 = 1923, D6 = 1936 };
enum { BASS_G2 = 1379, BASS_C3 = 1547, BASS_D3 = 1602, BASS_F3 = 1673, BASS_G3 = 1714 };

// Square 2 takes the melody. Square 1 answers more quietly. Sustained
// notes use the volume envelope instead of the 64-tick length counter.
#define LEAD(note, length) PULSE(2, length, 0xa3, note)
#define RING(note) 0x79, 0x80, 0xa3, ((note) & 0xff), (0x80 | ((note) >> 8))
#define HARMONY(note) 0xf8, 0, 0x50, 0x64, ((note) & 0xff), (0xc0 | ((note) >> 8))
#define BASS(note, length) 0xfa, 0x80, ((uint8_t)(256u - (length))), 0x40, ((note) & 0xff), (0xc0 | ((note) >> 8))
#define BRUSH NOISE(4, 0x62, 0x36)

static const uint8_t hole_jingle[] = {
    // Load a triangle into the wave channel during the breath after the cup.
    SFX_FRAME(14, 1), 0x05,
    0x01, 0x23, 0x45, 0x67, 0x89, 0xab, 0xcd, 0xef,
    0xfe, 0xdc, 0xba, 0x98, 0x76, 0x54, 0x32, 0x10,
    // Bar 1: the rising call opens out over a change from C to F.
    EIGHTH(4, LEAD(E5, 33), HARMONY(G4), BASS(BASS_C3, 65), BRUSH),
    EIGHTH(1, LEAD(G5, 30)),
    EIGHTH(3, LEAD(C6, 36), HARMONY(E5), BASS(BASS_G3, 33)),
    EIGHTH(4, RING(A5), HARMONY(F4), BASS(BASS_F3, 72), BRUSH),
    EIGHTH(1, HARMONY(C5)),
    EIGHTH(2, LEAD(G5, 31), BASS(BASS_D3, 33)),
    // Bar 2: a little turn over G, then a held C chord.
    EIGHTH(4, LEAD(B5, 35), HARMONY(D5), BASS(BASS_G3, 73), BRUSH),
    SIXTEENTH(2, LEAD(D6, 17), HARMONY(G4)),
    SIXTEENTH(1, LEAD(C6, 17)),
    EIGHTH(3, LEAD(G5, 30), HARMONY(B4), BASS(BASS_G2, 32)),
    EIGHTH(4, RING(C6), HARMONY(E4), BASS(BASS_C3, 34), BRUSH),
    EIGHTH(2, HARMONY(E5), BASS(BASS_G3, 35)),
    EIGHTH(2, HARMONY(G4), BASS(BASS_C3, 36)),
    SFX_FRAME(1, 3), 0x20, 0, 0x21, 0, 0x82, 0,
    SFX_END
};

// Magnolia's descending pentatonic answer, played by two soft pulses.
static const uint8_t magnolia_jingle[] = {
    SFX_FRAME(14, 1), 0x05,
    0x01, 0x23, 0x45, 0x67, 0x89, 0xab, 0xcd, 0xef,
    0xfe, 0xdc, 0xba, 0x98, 0x76, 0x54, 0x32, 0x10,
    EIGHTH(3, LEAD(D6, 26), HARMONY(G4), BASS(BASS_G2, 112)),
    SIXTEENTH(1, LEAD(B5, 17)), SIXTEENTH(1, LEAD(A5, 17)),
    EIGHTH(3, RING(G5), HARMONY(D5), BASS(BASS_G3, 83)),
    EIGHTH(1, HARMONY(B4)),
    EIGHTH(3, LEAD(E5, 28), HARMONY(C5), BASS(BASS_C3, 80)),
    EIGHTH(1, LEAD(G5, 25)),
    EIGHTH(3, RING(A5), HARMONY(F4), BASS(BASS_F3, 78)),
    EIGHTH(1, HARMONY(C5)),
    EIGHTH(3, LEAD(D5, 28), HARMONY(B4), BASS(BASS_D3, 42)),
    EIGHTH(3, RING(G5), HARMONY(G4), BASS(BASS_G2, 116)),
    EIGHTH(1, HARMONY(B4)),
    EIGHTH(1, HARMONY(D5)),
    SFX_FRAME(1, 3), 0x20, 0, 0x21, 0, 0x82, 0, SFX_END
};

// Pelican Bay: the island tune's syncopated sixth, with a short pickup
// before the final F. Keep the same two-bar window for buffered advance.
static const uint8_t pelican_jingle[] = {
    SFX_FRAME(14, 1), 0x05,
    0x01, 0x23, 0x45, 0x67, 0x89, 0xab, 0xcd, 0xef,
    0xfe, 0xdc, 0xba, 0x98, 0x76, 0x54, 0x32, 0x10,
    EIGHTH(4, LEAD(A5, 31), HARMONY(C5), BASS(BASS_F3, 59), BRUSH),
    SIXTEENTH(1, HARMONY(F4)),
    SIXTEENTH(2, LEAD(C6, 17), BASS(BASS_C3, 31)),
    EIGHTH(2, LEAD(D6, 33), HARMONY(A5)),
    EIGHTH(3, RING(C6), HARMONY(F4), BASS(BASS_F3, 69)),
    SIXTEENTH(1, BRUSH),
    SIXTEENTH(2, LEAD(A5, 18), HARMONY(C5)),
    EIGHTH(2, LEAD(G5, 29), BASS(BASS_G3, 32)),
    EIGHTH(4, LEAD(E5, 29), HARMONY(G4), BASS(BASS_C3, 68), BRUSH),
    SIXTEENTH(1, HARMONY(C5)),
    SIXTEENTH(2, LEAD(G5, 17), BASS(BASS_G2, 31)),
    EIGHTH(2, LEAD(C6, 30), HARMONY(E5)),
    EIGHTH(4, RING(A5), HARMONY(C5), BASS(BASS_F3, 112), BRUSH),
    EIGHTH(1, HARMONY(D5)),
    EIGHTH(1, HARMONY(F4)),
    SFX_FRAME(1, 3), 0x20, 0, 0x21, 0, 0x82, 0, SFX_END
};
