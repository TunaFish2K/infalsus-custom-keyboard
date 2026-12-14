#pragma once

#include "quantum.h"

// Direct-pin order: { GP0(LShift), GP1(A), GP2(S), GP3(D), GP4(F), GP5(Space), GP6(Esc) }
#define LAYOUT( \
    k06, k01, k02, k03, k04, \
    k00,                     \
    k05                      \
) { \
    { k00, k01, k02, k03, k04, k05, k06 } \
}
