#ifndef POCKET_COURSE_AUDIO_H
#define POCKET_COURSE_AUDIO_H

#include <gb/gb.h>

void course_audio_init(uint8_t hole_index) BANKED;
void course_audio_tick(void) BANKED;
void course_audio_stop(void) BANKED;

#endif
