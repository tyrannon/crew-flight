#pragma bank 6
#include <gb/gb.h>
#include <gb/cgb.h>
#include <string.h>
#include "music.h"
#include "scores.h"
#include "../build/home.h"

volatile uint8_t on_ending;
volatile uint8_t endings_seen;
void stop_display(void);
void block(uint8_t slot,uint8_t x,uint8_t y,uint8_t tile,uint8_t prop,uint8_t rows);

static const char *const roster[]={
    "PIXEL","JARVIS","8B","ULTRON","MOCHI","ROCK LOBSTER","PAX",
    "DUET","FRIDAY","DIRECTOR","BOB","KITTY SCOUT","CHATTY","DOT"
};
static const palette_color_t sunrise[]={
    RGB(2,3,9),RGB(6,17,24),RGB(31,20,8),RGB(31,30,19),
    RGB(6,5,15),RGB(16,12,22),RGB(31,17,5),RGB(31,30,19),
    RGB(12,8,19),RGB(24,14,21),RGB(31,17,5),RGB(31,30,19),
    RGB(19,10,19),RGB(31,17,19),RGB(31,17,5),RGB(31,30,19),
    RGB(26,13,16),RGB(31,20,16),RGB(31,17,5),RGB(31,30,19),
    RGB(31,18,12),RGB(31,23,13),RGB(31,17,5),RGB(31,30,19),
    RGB(13,10,19),RGB(19,12,19),RGB(31,20,8),RGB(31,30,19),
    RGB(2,3,9),RGB(6,9,17),RGB(8,23,26),RGB(22,31,31)
};
static const uint8_t bands_home[]={0,0,1,1,2,3,4,5,6,6,2,2,1,1,7,7,7,7};

enum { DEPART, HOME, LOGBOOK, CREW, CREW_LAST, THANKS, FINISH };
static const uint16_t duration[]={240,120,210,180,150,120,600};

static void formation_home(uint8_t t) {
    uint8_t offset=6*(t/48), spread=48-t/6, y=131-(t>>2);
    block(0,76,y,offset,8,2);
    block(6,76-spread,y+(spread>>2),30+offset,9,2);
    block(12,76+spread,y+(spread>>2),60+offset,10,2);
}

static void center_home(uint8_t y,const char *s) {
    label((20-strlen(s))/2,y,s);
}

static void logbook(const uint8_t *team,uint16_t rings) {
    char digits[6],*p=digits+5;
    *p=0;
    do {
        *--p='0'+rings%10;
        rings/=10;
    } while(rings);
    center_home(2,"PILOT");
    center_home(4,roster[team[0]]);
    center_home(7,"WINGS");
    center_home(9,roster[team[1]]);
    center_home(10,"+");
    center_home(11,roster[team[2]]);
    center_home(14,"RINGS");
    center_home(16,p);
}

#define HOME_MAP ((uint8_t *)0x9800)
static void page_home(uint8_t page,const uint8_t *team,uint16_t rings) {
    uint8_t i;

    LCDC_REG=LCDCF_BG8000|LCDCF_BGON;
    memset((void *)shadow_OAM,0,160);
    memset(HOME_MAP,160,576);
    VBK_REG=1;
    memset(HOME_MAP,7,576);
    VBK_REG=0;
    if(page==DEPART) {
        LCDC_REG|=LCDCF_OBJON;
        set_bkg_palette(0,8,sunrise);
        set_bkg_data(0,sizeof dawn/16,dawn);
        set_bkg_data(206,3,marks);
        set_bkg_tiles(0,0,20,18,vista);
        VBK_REG=1;
        for(i=0;i<18;i++) memset(HOME_MAP+32*i,bands_home[i],20);
        // Object palettes 0-2 still belong to the current formation.
        for(i=0;i<3;i++) set_sprite_data(30*i,30,fleet+480u*team[i]);
        set_bkg_data(96,64,banner);
        VBK_REG=0;
        formation_home(0);
    } else if(page==HOME || page==FINISH) {
        // THE CREW / FLIES HOME, doubled from the menu glyphs.
        for(i=0;i<64;i++) HOME_MAP[98+32*(i>>4)+(i&15)]=96+i;
        VBK_REG=1;
        for(i=3;i<7;i++) memset(HOME_MAP+32*i+2,8,16);
        VBK_REG=0;
        if(page==HOME) {
            set_bkg_tiles(0,8,20,10,vista+40);
            VBK_REG=1;
            for(i=8;i<18;i++) memset(HOME_MAP+32*i,bands_home[i-6],20);
            VBK_REG=0;
        } else {
            center_home(10,"(C) 2026 KAIYA +");
            center_home(11,"KITTYLAND CREW");
            center_home(15,"START OR A");
            set_bkg_tiles(0,0,20,2,vista);
            set_bkg_tiles(0,16,20,2,vista+320);
        }
    } else if(page==LOGBOOK) {
        logbook(team,rings);
        VBK_REG=1;
        memset(HOME_MAP+32*2,0,20);
        memset(HOME_MAP+32*7,0,20);
        memset(HOME_MAP+32*14,0,20);
        VBK_REG=0;
    } else if(page==CREW || page==CREW_LAST) {
        center_home(1,"THE KITTYLAND CREW");
        if(page==CREW) {
            uint8_t row=4;
            for(i=0;i<10;i+=2,row+=3) {
                const char *right=roster[i+1];
                uint8_t margin=(20-strlen(roster[i])-strlen(right)-2)/2;
                label(margin,row,roster[i]);
                label(20-margin-strlen(right),row,right);
            }
        } else {
            for(i=10;i<14;i++) center_home(5+3*(i-10),roster[i]);
        }
        VBK_REG=1;
        memset(HOME_MAP+32,0,20);
        VBK_REG=0;
    } else {
        center_home(8,"THANKS FOR FLYING!");
        set_bkg_tiles(0,0,20,2,vista);
        set_bkg_tiles(0,12,20,6,vista+80);
        VBK_REG=1;
        for(i=12;i<18;i++) memset(HOME_MAP+32*i,bands_home[i-8],20);
        VBK_REG=0;
    }
}

// All page changes enter and leave with interrupts masked and LCD off.
void show_ending(const uint8_t *team,uint16_t rings) BANKED {
    uint8_t page,key,previous=joypad();
    uint16_t t;
    music_play(MUSIC_VICTORY);
    ++endings_seen;
    on_ending=1;
    for(page=DEPART;page<=FINISH;page++) {
        page_home(page,team,rings);
        DISPLAY_ON;
        enable_interrupts();
        for(t=1;t<=duration[page];t++) {
            vsync();
            key=joypad();
            uint8_t press=key & ~previous;
            previous=key;
            if(page==FINISH) {
                if(press & (J_START|J_A)) break;
            } else if((page!=DEPART || t>=180) && press) {
                page=FINISH-1;
                break;
            } else if(page==DEPART && t<240) formation_home(t);
        }
        stop_display();
    }
    memset((void *)shadow_OAM,0,160);
    on_ending=0;
}
