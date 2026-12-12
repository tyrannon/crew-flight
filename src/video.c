#pragma bank 1
#include <gb/gb.h>
#include <gb/cgb.h>
#include <string.h>
#include "music.h"
#include "scores.h"
#include "../build/art.h"

void landscape(uint8_t number);
void load_tiles(uint8_t menu,const uint8_t *crew,const uint8_t *faces) BANKED;
static const palette_color_t pink[]={0,RGB(31,3,10),RGB(31,12,22),RGB(31,30,31)};
static const palette_color_t glow[]={0,RGB(3,15,23),RGB(6,29,31),RGB(31,31,31)};

void video(uint8_t level,const uint8_t *crew,const uint8_t *faces) BANKED {
    uint8_t *a=(uint8_t *)0x9800,*b=(uint8_t *)0x9c00;
    uint8_t i,p,f;


    load_tiles(0,crew,faces);
    for(i=0;i<3;i++) set_sprite_palette(i,1,ship_pal+4*crew[i]);
    memset(a,160,2048);
    if(music_muted) label(16,0,"MUTE");
    label(1,1,"FPS 00"); label(12,1,"RING 000");
    memset(a+98,255,6);
    memset(a+108,255,6);
    memset(a+450,255,16);
    // Mirror the top left quadrant of the portrait frame.
    for(i=0;i<16;i++)
        a[8+(i>>2)*32+(i&3)]=241+((i^(i>>1))&1)+2*(((i>>2)^(i>>3))&1);
    memcpy(b,a,1024);
    VBK_REG=1;
    memset(a,1,2048);
    VBK_REG=0;
    landscape(level);
    for(i=0;i<5;i++) for(p=0;p<16;p++) ((uint8_t *)0x8000)[bars[i]+16*p]=255;
    VBK_REG=1;
    for(i=0;i<16;i++) a[8+(i>>2)*32+(i&3)]=b[8+(i>>2)*32+(i&3)]=9+((i&2)?32:0)+((i&8)?64:0);
    for(i=0;i<3;i++) {
        f=faces[crew[i]];
        set_sprite_palette(3+i,1,face_pal+4*f);
    }
    set_sprite_palette(6,1,glow);
    set_sprite_palette(7,1,pink);
    VBK_REG=0;
}


// Only the visible map changes. PIXEL 12-11: "PAUSED" goes on the comm line (tile row 16, below the flight view)
// so no ship sprite can cover it (mid-view it sat under the left wingman). The whole 20-tile row is saved, blanked
// and restored; attributes are untouched. Called at the beginning of VBlank.
void pause_label(uint8_t show,uint8_t back) BANKED {
    static uint8_t saved[20];
    uint8_t *row=(uint8_t *)0x9800+(back ? 0 : 1024)+32*16;
    NR51_REG=show || music_muted || music_song==MUSIC_OFF ? 0 : 255;
    VBK_REG=0;
    if(show) {
        memcpy(saved,row,20);
        memset(row,160,20);
        label(7,back ? 16 : 48,"PAUSED");
    } else memcpy(row,saved,20);
}
