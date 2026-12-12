#ifndef CREW_MUSIC_H
#define CREW_MUSIC_H
#include <stdint.h>
enum { MUSIC_THEME, MUSIC_LAUNCH, MUSIC_ARRIVAL, MUSIC_VICTORY, MUSIC_COUNT, MUSIC_OFF = 255 };
extern volatile uint8_t music_muted, music_song;
extern volatile uint16_t music_ticks;
void music_init(void);
void music_play(uint8_t song_id);
void music_tick(void);
void music_stop(void);
void music_set_mute(uint8_t on);
#endif
