#include <gb/gb.h>
#include "music.h"

extern const uint8_t *const songs[];
volatile uint8_t music_muted, music_song;
volatile uint16_t music_ticks;
static const uint8_t *volatile cursor;
static volatile uint8_t remaining;
static const uint8_t triangle[] = {
    0x89,0xab,0xcd,0xef,0xfe,0xdc,0xba,0x98,
    0x76,0x54,0x32,0x10,0x01,0x23,0x45,0x67
};

static void silence(void) {
    NR51_REG = 0;
    NR12_REG = NR22_REG = NR30_REG = NR42_REG = 0;
    music_song = MUSIC_OFF;
    cursor = 0;
    remaining = 1;
}

void music_init(void) {
    uint8_t i;
    NR52_REG = 0x80;
    silence();
    music_ticks = music_muted = 0;
    NR50_REG = 0x77;
    NR10_REG = 0;
    NR11_REG = 0x80;
    NR21_REG = 0x40;
    for (i = 0; i < 16; ++i) AUD3WAVE[i] = triangle[i];
}

void music_stop(void) {
    __critical { silence(); }
}

void music_play(uint8_t id) {
    __critical {
        silence();
        if (id < MUSIC_COUNT) {
            music_song = id;
            cursor = songs[id];
            if (!music_muted) NR51_REG = 0xff;
        }
    }
}

void music_set_mute(uint8_t on) {
    __critical {
        music_muted = !!on;
        NR51_REG = (on || music_song == MUSIC_OFF) ? 0 : 0xff;
    }
}

// One packet per onset. A null cursor after the last packet cues bar one.
void music_tick(void) {
    const uint8_t *p;
    uint8_t flags;
    ++music_ticks;
    if (music_song == MUSIC_OFF || --remaining) return;
    p = cursor;
    if (!p) {
        music_song = MUSIC_THEME;
        p = songs[MUSIC_THEME];
    }
    remaining = *p++;
    flags = *p++;
    if (flags & 1) {
        NR12_REG = *p++;
        NR13_REG = *p++;
        NR14_REG = *p++;
    }
    if (flags & 2) {
        NR22_REG = *p++;
        NR23_REG = *p++;
        NR24_REG = *p++;
    }
    if (flags & 4) {
        NR30_REG = 0x80;
        NR32_REG = *p++;
        NR33_REG = *p++;
        NR34_REG = *p++;
    }
    if (flags & 8) {
        NR42_REG = *p++;
        NR43_REG = *p++;
        NR44_REG = 0x80;
    }
    cursor = (flags & 128) ? 0 : p;
}
