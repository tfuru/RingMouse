#pragma once

#include <stdint.h>

#include "input_logic.h"

extern DebouncedInput g_btnLeft;
extern DebouncedInput g_btnRight;

bool        leftPressed();
bool        rightPressed();

void        initButtons();
void        pollButtons(uint32_t now);
ChordResult updateChord(uint32_t now);
bool        chordActive();
bool        chordPairArmed();
bool        chordPowerArmed();
void        resetChordState();
