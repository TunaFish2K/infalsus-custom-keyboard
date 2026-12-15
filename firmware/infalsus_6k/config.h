#pragma once

// 1000Hz USB Polling Rate + Always-on NKRO for In Falsus rhythm gameplay
#define USB_POLLING_INTERVAL_MS 1
#define FORCE_NKRO
#define QMK_KEYS_PER_SCAN 12

// Per-key asymmetric debounce (0ms eager press, 5ms defer release — configured in rules.mk)
#define DEBOUNCE 5

// RP2040-Zero Direct Pin definition (1 row x 7 cols, active LOW to GND)
// GP0=LShift, GP1=A, GP2=S, GP3=D, GP4=F, GP5=Space, GP6=Esc
// Bootmagic key is mapped to recessed Esc [0, 6] in info.json to prevent accidental LShift trigger on plug-in
#define MATRIX_ROWS 1
#define MATRIX_COLS 7
#define DIRECT_PINS { { GP0, GP1, GP2, GP3, GP4, GP5, GP6 } }
