#include <gb/gb.h>
#include <gb/cgb.h>
#include <stdint.h>
#include <string.h>
#include "../build/art.h"
#include "music.h"
#include "scores.h"

volatile uint16_t frames_drawn;
volatile uint16_t vbl_count;
volatile uint8_t frame_vbl;
volatile uint8_t worst_vbl[5];
static uint8_t frame_start;
volatile uint8_t rings_hit; // legacy low byte
volatile uint16_t flight_rings;
static uint8_t recording, homebound;
void show_ending(const uint8_t *crew,uint16_t rings) BANKED;
static uint8_t hundreds=161,tens=161,ones=161;
volatile uint8_t drones_shot;
volatile uint8_t serpents_broken;
volatile uint8_t serpent_links;
volatile uint8_t drawn_links;
volatile uint8_t boss_kind;
volatile uint8_t stage;
volatile uint8_t level=1;
static const struct { const char *name; uint8_t dusk; } levels[]={
    {"NIGHT COURSE",0},{"SUNSET RUN",1},{"AURORA DEEP",2}
};
static uint8_t dusk, intermission;
void scenery(uint8_t warm,uint8_t *pixels,const palette_color_t *night) BANKED;
volatile uint8_t boss_hp;
volatile uint8_t bosses_beaten;
volatile uint8_t wing_left, wing_right;
void load_tiles(uint8_t menu, const uint8_t *crew, const uint8_t *faces) BANKED;
volatile uint8_t fire, aim_x=64, aim_y=55, trigger;
static uint8_t held, shortcut, start_held;
static volatile uint8_t flying, want_mute;
static volatile uint16_t fight_time;
volatile uint8_t paused;
static uint8_t attract, start_wait, pause_request;
void pause_label(uint8_t show,uint8_t back) BANKED;

static uint8_t __at (0xc800) canvas[2560];
volatile uint8_t pending, crossing, phase;
static uint8_t path=6;
uint8_t px=64, py=55;
uint8_t back=1;
static uint8_t manual, ticks, flash, fps;
static uint16_t baseline;
static const palette_color_t world[]={
    RGB(2,3,9),RGB(6,17,24),RGB(31,15,7),RGB(31,30,19),
    RGB(2,3,9),RGB(8,23,26),RGB(31,15,7),RGB(22,31,31)
};
volatile uint8_t shield_timer;
volatile uint8_t comm_id;
static volatile uint8_t calls;
static uint8_t pilot, streak, gates, shield_ticks;
static volatile uint8_t power;
// Zero-based cells in the five-column portrait sheet.
static const uint8_t faces[]={2,0,1,3,4,7,11,10,5,6,8,9,12,13};
static const char * const names[]={"PIXEL","JARVIS","8B","ULTRON","MOCHI","ROCK","PAX","DUET",
    "FRIDAY","DIRECT","BOB","KITTY","GPT","DOT"};
volatile uint8_t hull;
volatile uint8_t bond_events;
enum { PIXEL,JARVIS,EIGHT,ULTRON,MOCHI,ROCK,PAX,DUET,FRIDAY,DIRECTOR,BOB,KITTY,GPT,DOT };

#define LINE(p,n) ((uint8_t)(2+6*(p)+(n)+((p)>=FRIDAY ? 2 : 0)))
static uint8_t crew[3], parked, spin, revived, guard, heal, burst, cheer, grace;
static uint16_t cooldown, hit_delay;
static uint8_t glyph(char c) {
    if(c>='A' && c<='Z') return c-'A'+171;
    if(c>='0' && c<='9') return c-'0'+161;
    if(c=='+') return 206;
    if(c=='(') return 207;
    if(c==')') return 208;
    if(c=='!') return 197;
    if(c==',') return 198;
    if(c=='-') return 199;
    if(c=='\'') return 201;
    if(c=='.') return 202;
    if(c=='?') return 203;
    if(c=='x') return 204;
    return 160;
}
void label(uint8_t x,uint8_t y,const char *s) {
    uint8_t *p=(uint8_t *)0x9800+32*y+x;
    while(*s) *p++=glyph(*s++);
}
static void message(uint8_t id,uint8_t menu) {
    uint8_t buf[20],i;
    const char *s=lines[id];
    memset(buf,160,20);
    i=(20-strlen(s))/2;
    while(*s) buf[i++]=glyph(*s++);
    if(menu) { set_data((uint8_t *)0x99e0,buf,20); return; }
    set_data((uint8_t *)0x9a00,buf,20);
    set_data((uint8_t *)0x9e00,buf,20);
}

// Hardware coordinates, three tiles across, row-major.
void block(uint8_t slot,uint8_t x,uint8_t y,uint8_t tile,uint8_t prop,uint8_t rows) {
    volatile OAM_item_t *o=shadow_OAM+slot;
    do {
        uint8_t n=3;
        do {
            o->x=x; o->y=y; o->tile=tile++; o->prop=prop;
            ++o; x+=8;
        } while(--n);
        x-=24; y+=8;
    } while(--rows);
}

// Sample START alongside steering, but keep driver control calls out of the ISR.
static void sample_start(uint8_t key) {
    if((key & J_START) && !start_held) want_mute ^= 1;
    start_held=key & J_START;
}

static void update_mute(void) {
    uint8_t buf[4],i;
    if(want_mute==music_muted) return;
    music_set_mute(want_mute);
    for(i=0;i<4;i++) buf[i]=music_muted ? glyph("MUTE"[i]) : 160;
    set_data((uint8_t *)0x9810,buf,4);
    if(flying || intermission) set_data((uint8_t *)0x9c10,buf,4);
}

#define NEW_PAIRS {FRIDAY,PAX}, {DIRECTOR,BOB}, {KITTY,GPT}, {DOT,DIRECTOR}, {BOB,KITTY}, {FRIDAY,DUET}
#define BONDED(p) {p,PAX}, {p,DUET}, {p,FRIDAY}, {p,DIRECTOR}, {p,BOB}, {p,KITTY}, {p,GPT}, {p,DOT}
#define NPAIRS 9
static const uint8_t pairs[6][NPAIRS][2]={
    {{MOCHI,ROCK},   {PAX,DUET}, {MOCHI,PAX},   NEW_PAIRS},
    {{EIGHT,PIXEL},  {PAX,DUET}, {DUET,EIGHT},  NEW_PAIRS},
    {{ROCK,JARVIS},  {PAX,DUET}, {DUET,JARVIS}, NEW_PAIRS},
    {{MOCHI,JARVIS}, BONDED(MOCHI)},
    {{ULTRON,PIXEL}, BONDED(ULTRON)},
    {{EIGHT,PIXEL},  {PAX,DUET}, {MOCHI,PAX},   NEW_PAIRS}
};
static uint8_t choice[6];

static void crew_setup(void) {
    const uint8_t *pair=pairs[pilot][(!manual || parked || shortcut) ? 0 : choice[pilot]];
    crew[0]=pilot;
    wing_left=crew[1]=pair[0];
    wing_right=crew[2]=pair[1];
}

static void show_pair(void) {
    const uint8_t *pair=pairs[pilot][choice[pilot]];
    uint8_t buf[20],i=0,j;
    const char *s="WINGS ";
    memset(buf,160,20);
    while(*s) buf[i++]=glyph(*s++);
    for(j=0;j<2;j++) {
        if(j) buf[i++]=glyph('-');
        s=names[pair[j]];
        while(*s) buf[i++]=glyph(*s++);
    }
    set_data((uint8_t *)0x9a00,buf,20);
}

void title_pixels(void) BANKED;
uint8_t title_screen(void) BANKED;
static void select_pilot(void) {
    uint8_t i,key,old=0,idle=0,previous=255;
    LCDC_REG=LCDCF_BG8000|LCDCF_BGON|LCDCF_OBJON;
    load_tiles(1,crew,faces);
    set_sprite_palette(0,6,ship_pal);
    title_pixels();
    old=title_screen();
    start_held=old & J_START;
    if(!old) { attract=1; return; } // PIXEL attract, using the already loaded menu font
    VBK_REG=1;
    memset((void *)0x9800,1,1024);
    VBK_REG=0;
    memset((void *)0x9800,160,1024);
    set_bkg_palette(0,2,world);
    label(4,1,"PILOT SELECT");
    memset((void *)0x9842,255,16);
    for(i=0;i<6;i++) {

        block(i*6,32,40+16*i,206+i*6,i,2);
        label(7,3+2*i,i==ROCK ? "ROCK LOBSTER" : names[i]);
    }
    label(0,17,"LR PICK UD WING A GO");
    DISPLAY_ON;
    enable_interrupts();
    for(;;) {
        vsync();
        key=joypad();
        if((key & J_SELECT) && (key & ~old & J_START)) {
            pilot=PIXEL;
            recording=start_held=1;
            shortcut=1;
            break;
        }
        sample_start(key);
        update_mute();
        if(key) idle=0;
        else if(++idle==180) { attract=1; pilot=0; break; }
        if(key & ~old & J_LEFT) pilot=pilot ? pilot-1 : 5;
        if(key & ~old & J_RIGHT) pilot=pilot==5 ? 0 : pilot+1;
        if((key & J_SELECT) && (key & ~old & J_UP)) {
            level=2; shortcut=1; break;
        }
        if((key & J_SELECT) && (key & ~old & J_DOWN)) {
            level=3; shortcut=1; break;
        }
        if(key & ~old & J_DOWN) choice[pilot]=choice[pilot]==NPAIRS-1 ? 0 : choice[pilot]+1;
        if(key & ~old & J_UP) choice[pilot]=choice[pilot] ? choice[pilot]-1 : NPAIRS-1;
        if((key & (J_SELECT|J_B))==(J_SELECT|J_B)) { shortcut=1; break; }
        if(key & ~old & J_A) { held=J_A; recording=manual=1; parked=key & J_SELECT; break; }
        if(previous!=pilot || (key & ~old & (J_UP|J_DOWN))) show_pair();
        old=key;
        if(previous!=pilot) {
            previous=pilot;
            message(LINE(pilot,6),1);
        }
        for(i=0;i<6;i++)
            set_vram_byte((uint8_t *)0x9861+64*i,i==pilot ? 200 : 160);
    }
    disable_interrupts();
    DISPLAY_OFF;
    IF_REG=0;
    memset((void *)shadow_OAM,0,160);
}

void landscape(uint8_t number) {
    dusk=levels[number-1].dusk;
    memcpy(canvas,sky,sizeof canvas);
    scenery(dusk,canvas,world);
}

void video(uint8_t level,const uint8_t *crew,const uint8_t *faces) BANKED;

// One pending entry per event type. Repeated alerts coalesce while busy.
enum { FOLLOW, POWER, REPLY, FIRST, PAX_CUE, FRAMES, ARRIVE, SIGNATURE, ARM1, ARM2, ARM3, END1, END2, SAVED, REVIVE, RESCUE, CHEER, HIT, HELP, WARNING, COUNT };
static volatile uint8_t queue[COUNT];
static uint8_t speaker, portrait;
static uint8_t warned, duet_ready, frames_ready, director_turn;
static uint8_t wing_line(uint8_t side,uint8_t moment) {
    uint8_t mask=1u<<(moment-1);
    uint8_t who=crew[side];
    if(!(available[who]&mask)) who=crew[3-side];
    if(!(available[who]&mask)) return 0;
    return LINE(who,moment);
}
static uint8_t aboard(uint8_t id) {
    return crew[0]==id || crew[1]==id || crew[2]==id;
}
static void call(uint8_t id) {
    uint8_t who=id==1 ? pilot : line_owner[id];
    // Rotate on playback so coalescing pending calls never skips a take.
    if(who==DIRECTOR && id!=NICE_FRAMES) {
        uint8_t moment=id-LINE(DIRECTOR,1);
        uint8_t mask=1u<<moment;
        if(director_turn&mask) id=DIRECTOR_ALT+moment;
        director_turn^=mask;
    }
    speaker=who==pilot ? 0 : who==crew[1] ? 1 : who==crew[2] ? 2 : 3;
    portrait=speaker==3 ? 232 : 160+18*speaker;
    comm_id=id;
    calls=120;
}
static void launch(void) {
    call(LINE(pilot,1));
    if(aboard(PAX) && aboard(MOCHI)) queue[FOLLOW]=FOLLOW_ME;
    warned=0;
    director_turn=0;
    frames_ready=aboard(DIRECTOR) && aboard(PIXEL);
    duet_ready=aboard(DUET) && aboard(JARVIS);
}
static void radio(void) {
    uint8_t i;
    if(calls && --calls) return;
    comm_id=0;
    // Rotate routine traffic so sustained damage cannot silence warnings.
    static uint8_t next;
    for(i=0;i<HIT;i++) if(queue[i]) break;
    if(i==HIT) {
        uint8_t n=3;
        do {
            i=HIT+next;
            if(++next==3) next=0;
            if(queue[i]) break;
        } while(--n);
    }
    if(queue[i]) {
        call(queue[i]);
        queue[i]=0;
        if(i==CHEER && frames_ready) {
            queue[FRAMES]=NICE_FRAMES;
            frames_ready=0;
        }
        if(i==POWER) queue[REPLY]=LINE(EIGHT,5);
        if(i==HIT) hit_delay=480;
    }
}

static uint8_t wx,wy;
static uint8_t approach(uint8_t a,uint8_t b) {
    if(a>b+5) return a-6;
    if(b>a+5) return a+6;
    return b;
}
// Effects lead OAM so the hearts and wall remain visible over both ships.
static void effects(void) {
    uint8_t i,x=px+8,y=py+32;
    volatile OAM_item_t *o=shadow_OAM;
    if(comm_id) block(30,76,20,portrait+((speaker!=3 && (vbl_count&8))?9:0),
                      speaker==3 ? 13 : 11+speaker,3);
    else for(i=30;i<39;i++) shadow_OAM[i].y=0;
    if(shield_timer) {
        uint8_t tile=242;
        for(i=0;i<16;i++) {
            if(i==5 || i==6 || i==9 || i==10) continue;
            o->x=x+8*(i&3); o->y=y+8*(i>>2);
            o->tile=tile++; o->prop=6;
            ++o;
        }
        return;
    }
    if(guard>10 && (guard&4)) {
        block(0,px+12,py+31,246,15,2);
        o+=6;
    } else if(heal) {
        // Three staggered flights, each lasting 32 ticks plus a short hold.
        for(i=0;i<3;i++) {
            uint8_t t=heal+4*i;
            int16_t dx=(int16_t)wx-px-12,dy=(int16_t)wy-py-40;
            t=t>40 ? 32 : t<8 ? 0 : t-8;
            o->x=px+20+((dx*t)>>5);
            o->y=py+44+((dy*t)>>5)-(t<16?t:32-t)-(t ? i*3 : 0);
            o->tile=245; o->prop=15; ++o;
        }
    } else if(burst) {
        uint8_t r=(40-burst)>>1;
        for(i=0;i<6;i++) {
            o->x=px+20+((i&1)?r:-r);
            o->y=py+44+(i<2 ? -r-8 : i<4 ? 0 : 8+(r>>2));
            o->tile=245; o->prop=15; ++o;
        }
    }
    while(o<shadow_OAM+12) (o++)->y=0;
}

static void steer(void) {
    uint8_t key=joypad(), last=px, tile=212, x,y,bob;
    if(!flying || attract) {
        sample_start(key);
    } else {
        // Defer a solo START through four more VBlanks (two renders).
        if((key & J_START) && !start_held) start_wait=5;
        start_held=key & J_START;
        if(start_wait) {
            if(start_held && (key & J_SELECT)) {
                pause_request=1;
                start_wait=0;
            } else if(!start_held || !--start_wait) {
                start_wait=0;
                want_mute^=1;
            }
        }
    }
    // A held chord must not take over an automatic flight after a card.
    if(!attract && !shortcut) key &= ~J_SELECT;
    key &= ~J_START;
    if(shortcut) {
        if(!key) shortcut=0;
        key=0;
    }
    if(key) manual=1;
    if((key & J_A) && !held && !parked) fire=1;
    held=key & J_A;
    if(parked) { px=12; py=72; }
    else if(!manual) {
        if(px<aim_x) ++px;
        else if(px>aim_x) --px;
        if(py<aim_y) ++py;
        else if(py>aim_y) --py;
    } else {
        if((key & J_LEFT) && px>12) --px;
        if((key & J_RIGHT) && px<116) ++px;
        if((key & J_UP) && py>35) --py;
        if((key & J_DOWN) && py<72) ++py;
    }
    if(px<last) tile=206;
    if(px>last) tile=218;
    block(12,px+12,py+40,spin ? ((spin&4)?206:218) : tile,0,2);
    bob=(vbl_count>>3)&7;
    if(bob>3) bob=7-bob;
    x=(px>>1)+44; y=(py>>1)+64;
    if(guard) {
        wx=approach(wx,guard>10 ? px+12 : x-28);
        wy=approach(wy,guard>10 ? py+23 : y-11+bob);
        if(wy>y-8-bob) wy=y-8-bob;
    } else { wx=x-28; wy=y-11+bob; }
    block(18,wx,wy,tile+18,1,2);
    block(24,x+28,y+11-bob,tile+8,10,2);
    effects();
}

static void timers(void) {
    if(shield_timer && !--shield_ticks) {
        shield_ticks=60;
        --shield_timer;
    }
    if(stage==2 && fight_time) --fight_time;
    if(cooldown) --cooldown;
    if(grace) --grace;
    if(hit_delay) --hit_delay;
    if(spin && !--spin) hull=3;
    if(guard) --guard;
    if(burst) --burst;
    if(heal && !--heal) ++hull;
}

void miss(void) {
    // Two members of a formation can pass within four frames of each
    // other. Finish any rescue before accepting another collision.
    if(spin || grace) return;
    grace=42;
    if(shield_timer) { shield_timer=0; flash=0; return; }
    if(pilot==MOCHI && !cooldown) {
        guard=42;
        cooldown=1200;
        ++bond_events;
        queue[RESCUE]=LINE(ULTRON,5);
        return;
    }
    flash=0x84;
    if(!hit_delay) queue[HIT]=LINE(pilot,4);
    if(pilot==ULTRON && hull==1 && !revived) {
        revived=1;
        hull=3;
        burst=40;
        ++bond_events;
        queue[REVIVE]=2;
        return;
    }
    if(!--hull) { spin=24; return; }
    if(pilot==ULTRON && !cooldown) {
        heal=40;
        cooldown=1200;
        ++bond_events;
        queue[RESCUE]=LINE(MOCHI,5);
    } else if(hull==1) queue[HELP]=wing_line(2,5);
}

static void score(void) {
    uint8_t i=crossing-1;
    uint8_t x=targets[i], y=targets[i+1];
    uint8_t dx=x>px ? x-px : px-x;
    uint8_t dy=y>py ? y-py : py-y;
    crossing=0;
    if(gates<5 && ++gates==5) {
        queue[POWER]=1;
        power=1;
    }
    if(dx+dy<=23 && ((power==2 && i==6) || (dx<=16 && dy<=16))) {
        if(flight_rings<65535u) ++flight_rings;
        rings_hit=(uint8_t)flight_rings;
        // Only carry on hits. Keep the per-VBlank HUD cost constant.
        if(flight_rings<=999 && ++ones==171) {
            ones=161;
            if(++tens==171) { tens=161; ++hundreds; }
        }
        flash=9;
        if(power==2 && i==6) {
            shield_timer=10;
            shield_ticks=60;
        }
        if(++streak==10) {
            queue[CHEER]=wing_line(1+cheer,3);
            cheer^=1;
            streak=0;
        }
    } else {
        streak=0;
        miss();
    }
    i=(i+2)&7;
    x=targets[i]; y=targets[i+1];
    dx=x>px ? x-px : px-x;
    dy=y>py ? y-py : py-y;
    queue[WARNING]=(dx>32 || dy>24) ? LINE(pilot,2) : 0;
}

#define HUD(n,v) do { ((volatile uint8_t *)0x9800)[n]=((volatile uint8_t *)0x9c00)[n]=(v); } while(0)
static void instruments(void) {
    uint8_t n,t=161;
    palette_color_t color=dusk==2 ? RGB(1,2,7) : dusk ? RGB(6,2,10) : world[0];
    if(flash) {
        if(flash&128) {
            color=RGB(8,3,10);
            if(--flash==128) flash=0;
        } else {
            color=RGB(4,15,17);
            --flash;
        }
    }
    BCPS_REG=128;
    BCPD_REG=(uint8_t)color;
    BCPD_REG=color>>8;
    // Rotate one curtain colour per update within the VBlank budget.
    if(dusk==2 && !(ticks&7)) {
        static uint8_t column,light;
        static const palette_color_t tint[]={
            RGB(3,20,13),RGB(2,17,17),RGB(3,12,17),
            RGB(11,8,20),RGB(14,10,23),RGB(4,16,19)
        };
        color=tint[light];
        BCPS_REG=128+18+8*column;
        BCPD_REG=color;
        BCPD_REG=color>>8;
        if(++light==6) light=0;
        if(++column==6) {
            column=0;
            if(++light==6) light=0;
        }
    }
    HUD(49,hundreds); HUD(50,tens); HUD(51,ones);
    n=fps;
    while(n>=10) { ++t; n-=10; }
    HUD(65,hull ? 205 : 199); HUD(66,hull>=2 ? 205 : 199); HUD(67,hull==3 ? 205 : 199);
    HUD(37,t); HUD(38,161+n);
}

static void blank(void) {
    if(!flying) { music_tick(); return; }
    // Only stop with a submitted frame. The producer is then waiting
    // on pending and cannot change the world or start another song.
    if(paused || (pause_request && pending)) {
        uint8_t start=joypad() & J_START;
        if(!paused) {
            pause_request=0;
            pause_label(1,back);
            paused=1;
        } else if(start && !start_held) {
            pause_label(0,back);
            paused=0;
        }
        start_held=start;
        return;
    }
    ++vbl_count;
    timers();

    // Each half costs 80 * 64 fast clocks. Only the hidden bank changes.
    if(pending && LY_REG>=144 && LY_REG<=147) {
        VBK_REG=back;
        HDMA1_REG=pending==2 ? 0xc8 : 0xcd;
        HDMA2_REG=0;
        HDMA3_REG=pending==2 ? 0 : 5;
        HDMA4_REG=0;
        HDMA5_REG=79;
        VBK_REG=0;
        if(!--pending) {
            LCDC_REG=back ? 0x9b : 0x93;
            // Publish the count and colour with the completed map.
            if(!!serpent_links != !!drawn_links) {
                BCPS_REG=0x86u;
                BCPD_REG=drawn_links ? 0xe8 : 0xff;
                BCPD_REG=drawn_links ? 0x7f : 0x73;
            }
            serpent_links=drawn_links;
            back^=1;
            frame_vbl=(uint8_t)vbl_count-frame_start;
            frame_start=(uint8_t)vbl_count;
            if(frame_vbl>worst_vbl[stage]) worst_vbl[stage]=frame_vbl;
            ++frames_drawn;
            if(crossing) score();
            ++phase;
        }
    }
    radio();
    if(++ticks==60) {
        ticks=0;
        fps=frames_drawn-baseline;
        baseline=frames_drawn;
    }
    if(LY_REG>=144 && LY_REG<=151) instruments();
    steer();
    music_tick();
}

// DE enters with the stream pointer (SDCC calling convention).
// Per edge: HL = plane 1 address, B = rotating mask, C = count,
// D/E = signed x/y steps. A tile row is exactly one page.
static void trace(const uint8_t *stream) __naked {
    stream;
    __asm
        ld h,d
        ld l,e
00701$:
        ld a,(hl+)
        cp #255
        ret z
        ld d,a
        ld a,(hl+)
        ld e,a
        ld a,(hl+)
        ld b,a
        ld a,(hl+)
        ld c,a
        push de
        ld a,(hl+)
        ld d,a
        ld a,(hl+)
        ld e,a
        push hl
        ldhl sp,#2
        ld a,(hl+)
        ld h,(hl)
        ld l,a
00702$:
        ld a,(hl)
        or b
        ld (hl),a
        dec c
        jr z,00709$
        ld a,d
        or a
        jr z,00705$
        bit 7,d
        jr nz,00704$
        rrc b
        jr nc,00705$
        ld a,l
        add #16
        ld l,a
        jr 00705$
00704$:
        rlc b
        jr nc,00705$
        ld a,l
        sub #16
        ld l,a
00705$:
        ld a,e
        or a
        jr z,00702$
        bit 7,e
        jr nz,00707$
        ld a,l
        and #15
        cp #15
        jr z,00706$
        inc l
        inc l
        jr 00702$
00706$:
        inc h
        ld a,l
        sub #14
        ld l,a
        jr 00702$
00707$:
        ld a,l
        and #15
        cp #1
        jr z,00708$
        dec l
        dec l
        jr 00702$
00708$:
        dec h
        ld a,l
        add #14
        ld l,a
        jr 00702$
00709$:
        pop hl
        pop de
        jr 00701$
    __endasm;
}

#include "line.h"
// DE walks ROM, C counts layers. Each page run shares one high byte.
// OR preserves the grid, stars, connectors and any projectile underneath.
void stamp(const uint8_t *stream,uint16_t layers) __naked {
    stream; layers;
    __asm
00601$:
        ld a,(de)
        inc de
        or a
        jr z,00603$
        ld b,a
        ld a,(de)
        inc de
        ld h,a
00602$:
        ld a,(de)
        inc de
        ld l,a
        ld a,(de)
        inc de
        or (hl)
        ld (hl),a
        dec b
        jr nz,00602$
        jr 00601$
00603$:
        dec c
        jr nz,00601$
        ret
    __endasm;
}
#include "combat.h"

// Wires touch only odd bytes. Clear those in 80 groups of 16,
// preserving the entire low plane except the five scrolling grid rows.
static void clear_wires(void) __naked {
    __asm
        ld hl,#0xc801
        ld b,#80
        xor a
00901$:
        ld (hl+),a
        inc l
        ld (hl+),a
        inc l
        ld (hl+),a
        inc l
        ld (hl+),a
        inc l
        ld (hl+),a
        inc l
        ld (hl+),a
        inc l
        ld (hl+),a
        inc l
        ld (hl+),a
        inc l
        ld (hl+),a
        inc l
        ld (hl+),a
        inc l
        ld (hl+),a
        inc l
        ld (hl+),a
        inc l
        ld (hl+),a
        inc l
        ld (hl+),a
        inc l
        ld (hl+),a
        inc l
        ld (hl+),a
        inc l
        dec b
        jr nz,00901$
        ret
    __endasm;
}

// DE is a low-plane row offset. Stride by one tile across 16 columns.
// Canvas starts on a page boundary and row offsets end in 0..14.
static void restore_row(uint16_t offset) __naked {
    offset;
    __asm
        ld hl,#_sky
        add hl,de
        ld a,d
        add #0xc8
        ld d,a
        ld bc,#16
00501$:
        ld a,(hl)
        ld (de),a
        add hl,bc
        ld a,e
        add #16
        ld e,a
        jr nc,00501$
        ret
    __endasm;
}

static void paint_row(uint16_t offset) __naked {
    offset;
    __asm
        ld hl,#0xc800
        add hl,de
00502$:
        ld (hl),#255
        ld a,l
        add #16
        ld l,a
        jr nc,00502$
        ret
    __endasm;
}

static void draw(uint8_t t) {
    static uint8_t grid;
    uint8_t i;
    const uint16_t *bar=bars+grid*5;
    if(dusk==2 && (drawn_links || priority_count[back])) erase_links();
    clear_wires();
    if(!dusk) for(i=0;i<STAR_COUNT;i++) canvas[stars[i]]=sky[stars[i]];
    for(i=0;i<5;i++) {
        uint16_t n=*bar++;
#ifdef __SDCC
        restore_row(n);
#else
        for(uint8_t j=0;j<16;j++,n+=16) canvas[n]=sky[n];
#endif
    }
    if(++grid==12) grid=0;
    bar=bars+grid*5;
    for(i=0;i<5;i++) {
#ifdef __SDCC
        paint_row(*bar++);
#else
        uint8_t *p=canvas+*bar++;
        for(uint8_t j=0;j<16;j++,p+=16) *p=255;
#endif
    }
    lasers();
    if(!stage) course(t);
    else if(stage<=2) boss(t);
    else aftermath();
    beams();
    debris();
}

static void resume_course(void) {
    level=intermission;
    intermission=0;
    call(LINE(pilot,1));
    steer();
    music_play(MUSIC_LAUNCH);
}

// GBDK polls LY for line 145. A long VBlank handler can hide that
// window every frame. Mask it before polling and discard the VBlank
// latched during shutdown so it cannot run against the new screen.
void stop_display(void) {
    disable_interrupts();
    DISPLAY_OFF;
    IF_REG=0; // VBlank is the only enabled source.
}

static void title_card(void) {
    uint8_t i,result=CARD_NORMAL;
    stop_display();
    flying=pause_request=0;
    if(start_wait) { start_wait=0; want_mute^=1; update_mute(); }
    LCDC_REG=LCDCF_BG8000|LCDCF_BGON;
    if(recording) result=scores_update(pilot,flight_rings);
    if(!homebound) landscape(intermission);
    message(0,0);
    if(result==CARD_NAME) {
        start_held=joypad() & J_START;
    } else {
        if(homebound) stage_text(0,"LANTERN WHEEL",result);
        else stage_text(intermission,levels[intermission-1].name,result);
        DISPLAY_ON;
        enable_interrupts();
        for(i=0;i<120;i++) {
            vsync();
            sample_start(joypad());
            update_mute();
        }
        stop_display();
    }
    if(homebound) {
        intermission=0;
        show_ending(crew,flight_rings);
        return;
    }
    memcpy((void *)0x9800,(void *)0x9c00,1024);
    back=1;
    frame_start=(uint8_t)vbl_count;
    resume_course();
    flying=1;
    LCDC_REG=0x93;
    enable_interrupts();
}

// Preserve lifetime counters, mute and pair preferences across title visits.
static void reset_flight(void) {
    attract=homebound=recording=manual=shortcut=parked=held=pilot=0;
    level=back=1;
    rings_hit=flight_rings=0;
    hundreds=tens=ones=161;
    shield_timer=shield_ticks=streak=gates=power=0;
    spin=revived=guard=heal=burst=cheer=grace=flash=0;
    cooldown=hit_delay=0;
    comm_id=calls=fire=trigger=reload=bolt.z=0;
    memset((void *)queue,0,sizeof queue);
    memset(sparks,0,sizeof sparks);
    px=aim_x=64; py=aim_y=55;
    ticks=fps=0;
    baseline=frames_drawn;
    frame_start=(uint8_t)vbl_count;
}

void main(void) {
    uint8_t shown=0;
    cpu_fast();
    SWITCH_ROM_MBC5(1);
    DISPLAY_OFF;
    disable_interrupts();
    music_init();
    add_VBL(blank);
title:
    select_pilot();
    crew_setup();
    video(level,crew,faces);
    hull=3;
    launch();
    phase=0;
    if(shortcut && !recording && level==1) arrive();
    steer();
    set_interrupts(VBL_IFLAG);
    DISPLAY_ON;
    enable_interrupts();
    music_play(MUSIC_LAUNCH);
    flying=1;
    for(;;) {
        if(intermission) {
            title_card();
            shown=0;
            if(homebound) { reset_flight(); goto title; }
        }
        if(shown!=comm_id) {
            shown=comm_id;
            message(shown,0);
            if(shown) set_sprite_palette(5,1,face_pal+4*faces[speaker==3 ? EIGHT : crew[2]]); }
        draw(phase);
        pending=2;
        while(pending) { vsync(); if(!paused) update_mute(); }
    }
}
