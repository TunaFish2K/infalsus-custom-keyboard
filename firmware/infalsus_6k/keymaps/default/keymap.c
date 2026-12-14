#include QMK_KEYBOARD_H

// Default In Falsus 6K + Esc layout
// Order matches LAYOUT(Esc, A, S, D, F, LShift, Space)
const uint16_t PROGMEM keymaps[][MATRIX_ROWS][MATRIX_COLS] = {
    [0] = LAYOUT(
        KC_ESC,  KC_A, KC_S, KC_D, KC_F,
        KC_LSFT,
        KC_SPC
    )
};
