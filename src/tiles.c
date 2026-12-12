#pragma bank 2
#include <string.h>
#include <gb/gb.h>
#include <gb/cgb.h>
#include "../build/tiles.h"

// Only used with display and interrupts off.
void load_tiles(uint8_t menu, const uint8_t *crew, const uint8_t *faces) BANKED {
    uint8_t i;
    if(menu) {
        set_bkg_data(160,46,font);
        set_bkg_data(255,1,font+736);
        for(i=0;i<6;i++) set_sprite_data(206+i*6,6,ship+288u*i+96);
        return;
    }
    set_sprite_data(242,12,bubble);
    for(i=0;i<3;i++) {
        if(i==2) VBK_REG=1;
        set_sprite_data(i==2 ? 214 : 206+18*i,18,ship+288u*crew[i]);
    }
    for(i=0;i<3;i++) set_sprite_data(160+i*18,18,face+288u*faces[crew[i]]);
    set_sprite_data(232,9,face+288u*faces[2]+144);
    set_sprite_data(241,2,box);
    set_sprite_data(243,2,box+64);
    set_sprite_data(245,1,heart);
    set_sprite_data(246,6,wall);
    VBK_REG=0;
}

// Flight colours 2 and 3 are both wires, including over the sun.
static const palette_color_t plum[]={
    RGB(6,2,10),RGB(19,6,17),RGB(8,31,31),RGB(31,31,31)
};
#define BAND(r,g,b,s,t,u) RGB(r,g,b),RGB(s,t,u),RGB(8,31,31),RGB(3,1,8)
static const palette_color_t bands[]={
    RGB(6,3,15),RGB(18,8,20),RGB(8,31,31),RGB(31,31,31),
    BAND(13,4,17,31,20,8),
    BAND(21,6,14,31,17,5),
    BAND(26,9,6,31,15,4)
};

#define VEIL(r,g,b) RGB(1,2,7),RGB(r,g,b),RGB(31,21,6),RGB(31,31,28)
static const palette_color_t deep[]={
    VEIL(2,9,10), VEIL(3,20,13), VEIL(2,17,17), VEIL(3,12,17),
    VEIL(11,8,20), VEIL(14,10,23), VEIL(4,16,19)
};

// Enter with LCD off. Both tile maps share the same palette layout.
void scenery(uint8_t dusk,uint8_t *pixels,const palette_color_t *night) BANKED {
    uint8_t i;
    uint8_t *a=(uint8_t *)0x9882;
    set_bkg_palette(0,1,dusk==2 ? deep : dusk ? plum : night);
    if(dusk==2) {
        set_bkg_palette(2,6,deep+4);
        memcpy(pixels,aurora,sizeof aurora);
    } else if(dusk) {
        set_bkg_palette(2,4,bands);
        memcpy(pixels,sunset,sizeof sunset);
    }
    set_bkg_data(0,160,pixels);
    for(i=0;i<160;i++) a[1024+32*(i>>4)+(i&15)]=a[32*(i>>4)+(i&15)]=i;
    VBK_REG=1;
    for(i=0;i<10;i++,a+=32) {
        uint8_t attr=dusk && i<4 ? 2+i : 0;
        if(dusk==2 && i<4) {
            for(uint8_t j=0;j<16;j++) {
                attr=2+((j+i)%6);
                a[j]=attr;
                a[j+1024]=attr+8;
            }
            continue;
        }
        memset(a,attr,16);
        memset(a+1024,attr+8,16);
    }
    VBK_REG=0;
}
