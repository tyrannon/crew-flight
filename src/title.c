#pragma bank 2
#include <gb/gb.h>
#include <gb/cgb.h>
#include <string.h>
#include "music.h"
#include "scores.h"
#include "../build/title_map.h"

extern volatile uint8_t endings_seen;
volatile uint8_t on_title;
volatile uint8_t on_scores;
void block(uint8_t slot,uint8_t x,uint8_t y,uint8_t tile,uint8_t prop,uint8_t rows);
static const uint8_t empty[12]={0};
static const uint8_t bob[]={0,1,2,2,2,1,0,0};

static void title_formation(uint8_t step) {
    block(0,40,106+bob[step],212,1,2);
    block(6,76,97+bob[(step+2)&7],206,0,2);
    block(12,112,106+bob[(step+4)&7],230,4,2);
}

uint8_t title_screen(void) BANKED {
    uint16_t idle=0;
    uint8_t held_exit=endings_seen ? joypad() & (J_START|J_A) : 0;
    uint8_t key,blink=0,step=0;
#ifdef TITLE_EXTRA
    set_bkg_data(0,TITLE_EXTRA,extra_pixels);
#endif
    set_bkg_palette(0,sizeof title_pal/8,title_pal);
    set_bkg_tiles(0,0,20,18,title_map);
    VBK_REG=1;
    set_bkg_tiles(0,0,20,18,title_attr);
    VBK_REG=0;
    scores_load();
    title_formation(0);
    music_play(MUSIC_THEME);
    on_title=1;
    DISPLAY_ON;
    enable_interrupts();
    for(;;) {
        vsync();
        key=joypad();
        held_exit &= key;
        key &= ~held_exit;
        if(key & (J_START|J_A)) break;
        if(key) idle=0;
        else if(++idle==300) break;
        if(++blink==60) blink=0;
        if(!blink || blink==30)
            set_bkg_tiles(4,15,12,1,blink ? empty : title_map+304);
        if(!(++step&7)) title_formation((step>>3)&7);
    }
    if(!key) {
        disable_interrupts();
        DISPLAY_OFF;
        IF_REG=0;
        memset((void *)shadow_OAM,0,160);
        LCDC_REG=LCDCF_BG8000|LCDCF_BGON;
        scores_show();
        on_scores=1;
        DISPLAY_ON;
        enable_interrupts();
        for(idle=0;idle<240;idle++) {
            vsync();
            key=joypad() & (J_START|J_A);
            if(key) break;
        }
    }
    music_stop();
    disable_interrupts();
    DISPLAY_OFF;
    IF_REG=0;
    on_scores=0;
    on_title=0;
    LCDC_REG=LCDCF_BG8000|LCDCF_BGON|LCDCF_OBJON;
    memset((void *)shadow_OAM,0,160);
    return key;
}
