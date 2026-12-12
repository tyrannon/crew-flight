#pragma bank 3
#include <gb/gb.h>
#include <string.h>
#include "../build/title_pixels.h"

void title_pixels(void) BANKED {
    VBK_REG=1;
    memcpy((void *)0x8000,pixels,sizeof pixels);
    VBK_REG=0;
}
