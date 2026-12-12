// World coordinates are lanes at ship depth. Halfway to the horizon
// (64,31), a displacement of two lane pixels projects to one pixel.
typedef struct { uint8_t x,y,z; } Shot;
typedef struct { uint8_t x,y,age; } Spark;
static Shot shots[2], bolt;
static Spark sparks[3];
static uint8_t reload, slot, wave, dead, arms[2];
uint8_t broken;
#include "deep_api.h"
#ifndef __SDCC
#include "deep.c"
#endif
void darkened(void) {
    ++broken;
    if(!(broken&1)) queue[ARM1+(broken>>1)-1]=wing_line(broken==4 ? 2 : 1,3);
}
static uint8_t boss_x[3],boss_y[3], blink, struck, ending;
static uint8_t shot_x,shot_y;
static uint8_t close_to(uint8_t a,uint8_t b,uint8_t r) {
    return (uint8_t)(a-b+r)<=2*r;
}
static void diamond(uint8_t x,uint8_t y,uint8_t r) {
    line(x-r,y,x,y-r); line(x,y-r,x+r,y);
    line(x+r,y,x,y+r); line(x,y+r,x-r,y);
}
void explode(uint8_t x,uint8_t y) {
    uint8_t i=0;
    while(i<2 && sparks[i].age) ++i;
    sparks[i].x=x; sparks[i].y=y; sparks[i].age=1;
}
static void debris(void) {
    uint8_t i;
    for(i=0;i<3;i++) {
        Spark *p=sparks+i;
        uint8_t x=p->x,y=p->y,r=p->age;
        if(!r) continue;
        if(x>r+3) line(x-r,y,x-r-3,y);
        if(x+r<125) line(x+r,y,x+r+3,y);
        if(y>r+3) line(x,y-r,x,y-r-3);
        if(y+r<77) line(x,y+r,x,y+r+3);
        if(stage==3) {
            line(x-r,y-r,x-r-4,y-r-4);
            line(x+r,y-r,x+r+4,y-r-4);
            line(x-r,y+r,x-r-4,y+r+4);
            line(x+r,y+r,x+r+4,y+r+4);
            if(r<16) diamond(x,y,r*2);
        }
        if(++p->age>(stage==3 ? 28 : 7)) p->age=0;
    }
}
static void lasers(void) {
    uint8_t i;
    if(reload) --reload;
    if((fire || (!manual && trigger)) && !reload && stage<3) {
        for(i=0;i<2;i++) if(!shots[i].z) {
            shots[i].x=px; shots[i].y=py; shots[i].z=1;
            reload=6;
            break;
        }
    }
    fire=0;
    for(i=0;i<2;i++) {
        Shot *s=shots+i;
        if(!s->z) continue;
        if(++s->z>11) s->z=0;
    }
}
// A depth step spans four approach ticks. Test the swept interval,
// including the target's own forward motion.
uint8_t impact(uint8_t x,uint8_t y,uint8_t age,uint8_t radius) {
    uint8_t i;
    for(i=0;i<2;i++) {
        Shot *s=shots+i;
        if(s->z && close_to(age+4*(s->z-1),37,2) &&
           close_to(s->x,x,radius) && close_to(s->y,y,radius)) {
            s->z=0;
            return 1;
        }
    }
    return 0;
}
static void beams(void) {
    uint8_t i;
    for(i=0;i<2;i++) {
        Shot *s=shots+i;
        uint8_t z=s->z ? s->z-1 : 0;
        if(z) {
            int8_t dx=(int8_t)(64-s->x),dy=(int8_t)(31-s->y);
            uint8_t x=s->x+((dx*(int16_t)z)>>4);
            uint8_t y=s->y+((dy*(int16_t)z)>>4);
            uint8_t w=8-(z>>1);
            line(s->x-9,s->y,x-w,y);
            line(s->x+9,s->y,x+w,y);
        }
    }
}
static void drone(uint8_t x,uint8_t y,uint8_t age,uint8_t kind) {
    const uint8_t *q=poses+16*depth[age]+(age&12);
    uint8_t r=q[0],a=q[1],b=q[2],k=x+q[3];
    if(kind) {
        line(x-a,y-b,x+a,y+b); line(x+b,y-a,x-b,y+a);
        line(x+a,y+b,x+a-2,y+b+2); line(x-a,y-b,x-a+2,y-b-2);
        line(x+b,y-a,x+b+2,y-a+2); line(x-b,y+a,x-b-2,y+a-2);
        diamond(x,y,2);
    } else {
        diamond(x,y,r);
        line(x,y-r,k,y); line(k,y,x,y+r);
        line(x-r,y,x+r,y);
    }
}
static void formation(uint8_t t) {
    // Increasing age is decreasing depth. Walk the fixed queue back to
    // front for drawing, so the last surviving entry also owns the aim.
    uint8_t n=wave%3, count=n==2 ? 3 : 1;
    if(dusk && n==0) { n=2; count=2; }
    trigger=0;
    if(!warned) {
        warned=1;
        queue[FIRST]=LINE(pilot,2);
        if(aboard(FRIDAY) && aboard(PAX)) queue[PAX_CUE]=CALL_IT;
    }
    do {
        uint8_t i=--count,age=t-2*i,x,y,u,v;
        if(age>35 || (dead & (1<<i))) continue;
        x=12; y=70;
        if(n==1) { x=64+sine[age&31]; y=54; }
        if(n==2 && i<2) {
            x=i ? 99-2*age : 29+2*age;
            y=i ? 60 : 48;
        }
        if(impact(x,y,age,12)) {
            dead|=1<<i;
            ++drones_shot;
        }
        u=64+(((int16_t)(x-64)*(age+29))>>6);
        v=31+(((int16_t)(y-31)*(age+29))>>6);
        if(dead & (1<<i)) { explode(u,v); continue; }
        drone(u,v,age,(i+n)&1);
        aim_x=x; aim_y=y; trigger=1;
        if(age==35 && close_to(px,x,14) && close_to(py,y,11)) {
            if(!hit_delay) queue[HIT]=LINE(pilot,4);
            miss();
        }
    } while(count);
}
static void arrive(void) {
    stage=1; phase=0;
    if(!shortcut) music_play(MUSIC_ARRIVAL);
    boss_kind=level==3 ? 2 : 1;
    boss_hp=level==3 ? 16 : 10; arms[0]=arms[1]=3; broken=0;
    shots[0].z=shots[1].z=bolt.z=trigger=blink=0;
    queue[WARNING]=0;
    queue[ARRIVE]=LINE(pilot,2);
    // Preserve ROCK's signature override on the original pairs.
    if((level==3 && aboard(ROCK)) || crew[2]==ROCK || (pilot==ROCK && crew[1]<FRIDAY && crew[2]<FRIDAY))
        queue[SIGNATURE]=LINE(ROCK,6);
    else queue[SIGNATURE]=wing_line(1,6);
}
static uint8_t serpent_wave(void) {
    return level==3 && !(wave&1) && slot%3==1;
}
static void course(uint8_t t) {
    if(t==(serpent_wave() ? 48 : 40)) {
        phase=t=0;
        if(slot%3==1) ++wave;
        else {
            path=(path+2)&7;
            if(power==2) power=0;
        }
        dead=0;
        if(++slot==30) { arrive(); return; }
    }
    if(serpent_wave()) serpent(t);
    else if(slot%3==1) formation(t);
    else {
        // Skip four approach poses, retaining the exact scoring frame.
        if(dusk && (t==5 || t==13 || t==21 || t==29)) phase=++t;
        aim_x=targets[path]; aim_y=targets[path+1]; trigger=0;
        if(path==6 && !t && power==1) power=2;
        trace(edges+starts[(power==2 ? 192 : path*24)+t]);
        if(t==35) crossing=path+1;
    }
}
static void projectile(uint8_t t) {
    if(!(t&63)) {
        shot_x=px; shot_y=py;
        bolt.x=boss_x[2]; bolt.y=boss_y[2]; bolt.z=1;
    }
    if(bolt.z) {
        uint8_t z=bolt.z++;
        uint8_t x=bolt.x+(((int16_t)(shot_x-bolt.x)*z)>>5);
        uint8_t y=bolt.y+(((int16_t)(shot_y-bolt.y)*z)>>5);
        diamond(x,y,2+(z>>3));
        if(z==32) {
            bolt.z=0;
            if(close_to(px,x,12) && close_to(py,y,9)) miss();
        }
    }
}
static void victory(uint8_t x,uint8_t y) {
    music_play(MUSIC_VICTORY);
    stage=3; phase=0; ending=0; trigger=0; ++bosses_beaten;
    shots[0].z=shots[1].z=0;
    explode(x,y);
}
static void boss(uint8_t t) {
    static uint8_t extra;
    uint8_t i,x,y=42,r=10,w,pose;
    if(stage==2 && !fight_time) {
        stage=4; ending=0; trigger=0;
        queue[END1]=wing_line(2,5);
        return;
    }
    if(boss_kind==2) {
        if(stage==1 && t>=32) { fight_time=3600; stage=2; phase=t=0; }
        wheel(t);
        if(!boss_hp) victory(64,42);
        return;
    }
    if(stage==1) extra=0;
    else if(dusk && !(t&7)) ++extra;
    pose=(t+extra)&63;
    x=64+orbit[pose]; w=23+orbit[(pose+16)&63];
    uint8_t target=arms[0] ? 0 : arms[1] ? 1 : 2;
    if(stage==1) {
        // SELECT+B starts here. Give launch half the descent before the sting.
        if(t>=16 && music_song==MUSIC_LAUNCH) music_play(MUSIC_ARRIVAL);
        if(t<32) { r=3+(t>>2); w=6+(t>>1); y=18+(t*3>>2); }
        else { fight_time=3600; stage=2; phase=t=0; }
    }
    boss_x[0]=x-w; boss_x[1]=x+w; boss_x[2]=x;
    boss_y[0]=y+orbit[pose]; boss_y[1]=y-orbit[pose]; boss_y[2]=y;
    trigger=stage==2;
    if(trigger) {
        aim_x=2*boss_x[target]-64; aim_y=2*boss_y[target]-31;
        if(aim_x<12) aim_x=12;
        if(aim_x>116) aim_x=116;
        if(bolt.z>16 && bolt.z<32) aim_y=shot_y>54 ? 35 : 72;
        projectile(t);
        for(i=target==2 ? 2 : 0;i<3;i++) {
            if(i==2 && target!=2) break;
            if(i<2 && !arms[i]) continue;
            if(impact(2*boss_x[i]-64,2*boss_y[i]-31,3,13)) {
                --boss_hp; blink=4; struck=i;
                if(i<2 && !--arms[i]) {
                    explode(boss_x[i],boss_y[i]);
                    queue[ARM1+broken]=wing_line(1+broken,3);
                    ++broken;
                }
                if(!boss_hp) {
                    victory(x,y);
                    return;
                }
            }
        }
    }
    if(blink) --blink;
#ifdef __SDCC
    if(stage==2) {
        const uint16_t *part=offsets+3*pose;
        // The ISR and music live in fixed ROM. Restore world tables before return.
        SWITCH_ROM_MBC5(3);
        for(i=0;i<2;i++) if(arms[i]) {
            line(x,y,boss_x[i],boss_y[i]);
            if(!blink || struck!=i) stamp(stamps+part[i],arms[i]);
        }
        if(!blink || struck!=2) {
            stamp(stamps+part[2],broken==2 ? 1 : 2);
            if(broken==2) diamond(x,y,4+(t&3));
        }
        SWITCH_ROM_MBC5(1);
        return;
    }
#endif
    for(i=0;i<2;i++) if(arms[i]) {
        uint8_t u=boss_x[i],v=boss_y[i],a=stage==1 ? (r>>1) : 7;
        line(x,y,u,v);
        if(blink && struck==i) continue;
        diamond(u,v,a);
        line(u-a,v,u+a,v);
        if(arms[i]>1) line(u,v-a,u,v+a);
        if(arms[i]==3) diamond(u,v,a>>1);
    }
    if(blink && struck==2) return;
    line(x-r,y,x-(r>>1),y-r); line(x-(r>>1),y-r,x+(r>>1),y-r);
    line(x+(r>>1),y-r,x+r,y); line(x+r,y,x+(r>>1),y+r);
    line(x+(r>>1),y+r,x-(r>>1),y+r); line(x-(r>>1),y+r,x-r,y);
    if(broken==2) diamond(x,y,4+(t&3));
    else { line(x-(r>>1),y-r,x+(r>>1),y+r); line(x-(r>>1),y+r,x+(r>>1),y-r); }
}
static void aftermath(void) {
    if(!ending) {
        if(stage==3 && phase<29) return;
        if(stage==3) {
            queue[END1]=LINE(pilot,6);
            queue[END2]=wing_line(2,3);
            if(duet_ready) {
                queue[SAVED]=FILE_SAVED;
                duet_ready=0;
            }
        }
        ending=1;
    }
    if(queue[END1] || queue[END2] || queue[SAVED] || calls) return;
    homebound=(stage==3 && boss_kind==2 && level==3);
    stage=slot=wave=dead=boss_hp=0;
    phase=255; // next completed flip advances to zero
    path=6;
    // Publish the new level when flight resumes after the card.
    intermission=level==sizeof levels/sizeof levels[0] ? 1 : level+1;
}
