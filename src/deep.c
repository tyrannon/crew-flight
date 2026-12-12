#ifdef __SDCC
#pragma bank 4
#include <gb/gb.h>
#include "deep_api.h"
#define line(x,y,u,v) segment(((uint16_t)(x)<<8)|(y),((uint16_t)(u)<<8)|(v))
#else
#define stamp(data,layers) ((void)(data))
#endif
#include "../build/deep.h"

// Each hidden map keeps its own list of foreground tiles. Restore them
// before reusing that map, even if the last link has already disappeared.
uint8_t priority_count[2];
static uint8_t priority_tiles[2][45];
static void priority(uint8_t offset,uint8_t flag) {
#ifdef __SDCC
    __critical {
        VBK_REG=1;
        set_vram_byte((uint8_t *)(back ? 0x9d02 : 0x9902)+offset,flag|(back<<3));
        VBK_REG=0;
    }
#else
    maps[(back ? 1282 : 258)+offset]=flag|(back<<3);
#endif
}

// Both planes set gives index 3 even over blank sky. The fourth byte
// restores the static grid before draw() advances its moving scanlines.
// DE points to records, C counts them, B selects draw or restoration.
#ifdef __SDCC
static void link_pixels(const uint8_t *s,uint16_t mode) __naked {
    s; mode;
    __asm
        ld a,b
        or a
        jr z,00502$
00501$:
        ld a,(de)
        inc de
        ld l,a
        ld a,(de)
        inc de
        ld h,a
        ld a,(de)
        inc de
        inc de
        ld b,a
        or (hl)
        ld (hl+),a
        ld a,b
        or (hl)
        ld (hl),a
        dec c
        jr nz,00501$
        ret
00502$:
        ld a,(de)
        inc de
        ld l,a
        ld a,(de)
        inc de
        ld h,a
        inc de
        ld a,(de)
        inc de
        ld (hl),a
        dec c
        jr nz,00502$
        ret
    __endasm;
}
#else
static void link_pixels(const uint8_t *s,uint16_t mode) {
    for(uint8_t n=mode;n;--n,s+=4) {
        uint16_t addr=s[0]|((uint16_t)s[1]<<8);
        assert(addr>=0xcc00 && addr<0xd200 && !(addr&1));
        uint8_t *p=canvas+(addr-0xc800);
        assert(s[3]==sky[addr-0xc800]);
        if(mode&256) { *p|=s[2]; p[1]|=s[2]; }
        else *p=s[3];
    }
}
#endif
static const uint8_t *previous_link[5];
static uint8_t previous_size[5];
void erase_links(void) BANKED {
    uint8_t n=priority_count[back];
    while(n) priority(priority_tiles[back][--n],0);
    priority_count[back]=0;
    n=drawn_links;
    while(n) {
        --n;
        link_pixels(previous_link[n],previous_size[n]);
    }
    drawn_links=0;
}
static void link_stamp(const uint8_t *s,uint8_t head) {
    uint8_t n=*s++, k=priority_count[back];
    while(n--) {
        priority_tiles[back][k++]=*s;
        priority(*s++,128);
    }
    priority_count[back]=k;
    n=s[head];
    s+=2;
    previous_link[drawn_links]=s;
    previous_size[drawn_links]=n;
    link_pixels(s,256u+n);
    ++drawn_links;
}

// Bit zero records the head, including a possible frame-zero kill.
// Freeze the thread on impact so each burst has a distinct position.
static uint8_t severed, cascade;
void serpent(uint8_t t) BANKED {
    uint8_t i=5,join=0,x=0,y=0;
    if(!t) severed=cascade=0;
    trigger=0;
    // Tail first. A missing link interrupts the connecting thread.
    while(i) {
        uint8_t age,bit;
        --i;
        bit=1u<<i;
        age=((severed&1) ? cascade : t)-3*i;
        const struct Link *p;
        if((severed&1) && age>=36) age=0;
        if(age>=36 || (severed&bit)) { join=0; continue; }
        p=trail+age;
        if((severed&1) ? t>=cascade+3*i : impact(p->x,p->y,age,i ? 7 : 12)) {
            severed|=bit;
            ++drones_shot;
            if(!i) { ++serpents_broken; cascade=t; }
            explode(p->u,p->v);
            join=0;
            continue;
        }
        if(join) line(x,y,p->u,p->v);
        link_stamp(link_ink+p->mask,!i);
        join=1; x=p->u; y=p->v;
        if(!(severed&1)) {
            // Track immediately, but let all five links enter before autofire.
            aim_x=p->x; aim_y=p->y; trigger=t>=16;
            if(age==35 && (uint8_t)(px-p->x+12)<=24 && (uint8_t)(py-p->y+9)<=18)
                miss();
        }
    }
}

static uint8_t lit[6],rotation,hold,pulse,source_x,source_y,interval;
// The wave converges on (64,52). Test a four-pixel margin around
// the same octagon drawn at depth, leaving both escape routes open.
static uint8_t on_rim(uint8_t x,uint8_t y) {
    uint8_t a=x>64 ? x-64 : 64-x,b=y>52 ? y-52 : 52-y;
    uint8_t m=a>b ? a : b;
    return m<=26 && a+b<=37 && (m>=18 || a+b>=25);
}
static void shock(void) {
    uint8_t z=pulse++,r=2+((5*z)>>3),s=(r*13)>>5;
    uint8_t x=source_x+(((64-(int16_t)source_x)*z)>>5);
    uint8_t y=source_y+(((52-(int16_t)source_y)*z)>>5);
    line(x-r,y-s,x-s,y-r); line(x-s,y-r,x+s,y-r);
    line(x+s,y-r,x+r,y-s); line(x+r,y-s,x+r,y+s);
    line(x+r,y+s,x+s,y+r); line(x+s,y+r,x-s,y+r);
    line(x-s,y+r,x-r,y+s); line(x-r,y+s,x-r,y-s);
    if(z==32) {
        pulse=0;
        if(on_rim(px,py)) miss();
    }
}
static const struct Lamp *panel(uint8_t pos) {
    return lamps+(pos>=48 ? pos-48 : pos);
}
void wheel(uint8_t t) BANKED {
    uint8_t i,pos;
    // The course flip increments phase before the first descent draw.
    if(stage==1 && t<=1) {
        rotation=hold=pulse=0;
        interval=20;
        for(i=0;i<6;i++) lit[i]=2;
    }
    if(++hold==5) {
        hold=0;
        if(++rotation==48) rotation=0;
    }
    stamp(ink,1);
    trigger=0;
    if(stage==2 && broken<6 && interval) --interval;
    for(i=0,pos=rotation;i<6;i++,pos+=8) {
        const struct Lamp *p;
        if(!lit[i]) continue;
        p=panel(pos);
        if(stage==2) {
            if(!interval) {
                source_x=p->x; source_y=p->y; pulse=1; interval=96;
            }
            // Predict the panel position at laser depth eight ticks ahead.
            if(!trigger) {
                const struct Lamp *q=panel(pos+(hold+8)/5);
                if(q->y>=33 && q->y<=57) {
                    aim_x=2*q->x-64;
                    aim_y=q->y>51 ? 72 : 2*q->y-31;
                    trigger=1;
                }
            }
            if(impact(2*p->x-64,2*p->y-31,3,12)) {
                --boss_hp;
                if(!--lit[i]) {
                    explode(p->x,p->y);
                    darkened();
                    continue;
                }
            }
        }
        stamp(ink+p->mask,lit[i]);
    }
    if(broken<6) stamp(ink+SEAL,1);
    else {
        trigger=1; aim_x=64; aim_y=53;
        if(impact(64,53,3,13)) --boss_hp;
        if(t&4) {
            line(60,42,64,38); line(64,38,68,42);
            line(68,42,64,46); line(64,46,60,42);
        }
    }
    if(pulse) shock();
}
#ifndef __SDCC
#undef stamp
#endif
