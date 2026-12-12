"""Run after build.sh. Compile the game's logic with video and input stubs."""
from pathlib import Path
import subprocess, os
assert Path('build/flight.gbc').read_bytes()[0x147:0x14a]==bytes([0x1b,2,2])
s=Path('src/flight.c').read_text()
def part(start,end):
    return s[s.index(start):s.index(end,s.index(start))]
host='''
#include <assert.h>
#include <stdint.h>
#include <string.h>
#include <stdio.h>
#include <stdlib.h>
#include "world.h"
#include "art.h"
typedef uint16_t palette_color_t;
#define RGB(a,b,c) 0
#define BANKED
#define J_A 1
#define J_LEFT 2
#define J_RIGHT 4
#define J_UP 8
#define J_DOWN 16
#define J_SELECT 32
#define J_B 64
#define J_START 128
#define __critical
uint8_t AUD3WAVE[16],NR10_REG,NR11_REG,NR12_REG,NR13_REG,NR14_REG,
    NR21_REG,NR22_REG,NR23_REG,NR24_REG,NR30_REG,NR32_REG,NR33_REG,NR34_REG,
    NR42_REG,NR43_REG,NR44_REG,NR50_REG,NR51_REG,NR52_REG;
uint8_t marker[2][20];
#define set_data(addr,buf,len) memcpy(marker[(uintptr_t)(addr)==0x9c10],buf,len)
typedef struct {uint8_t y,x,tile,prop;} OAM_item_t;
OAM_item_t shadow_OAM[40];
uint8_t keys;
#define joypad() keys
#define clear_wires() ((void)0)
#define trace(p) ((void)(p))
#define line(x,y,u,v) do {assert((unsigned)(x)<128 && (unsigned)(u)<128 && (unsigned)(y)<80 && (unsigned)(v)<80);} while(0)
'''
host+=Path('src/music.c').read_text().replace('#include <gb/gb.h>', '')
host+=part('static uint8_t glyph','void label')
host+=part('volatile uint16_t frames_drawn','static uint8_t glyph').replace('__at (0xc800)','')
host+=part('void block','static void select_pilot')
host+='void choose(void){ uint8_t key=keys,old=0,previous=255;do{'+part('        if(key & ~old','        old=key;')+'}while(0);}\n'

host+=part('// One pending','#define HUD')
host+='''
uint8_t LCDC_REG=0x93, IF_REG, LY_REG, VBK_REG, BCPS_REG, BCPD_REG;
uint8_t HDMA1_REG, HDMA2_REG, HDMA3_REG, HDMA4_REG, HDMA5_REG;
uint8_t maps[2048], interrupts=1;
unsigned card_ticks,screen_chords;
#define LCDCF_BG8000 0x10
#define LCDCF_BGON 1
#define DISPLAY_ON (LCDC_REG |= 0x80)
#define DISPLAY_OFF display_off()
#define disable_interrupts() (interrupts=0)
#define enable_interrupts() do {assert(!IF_REG && (LCDC_REG&128)); interrupts=1;} while(0)
#define scenery(w,p,n) assert(!interrupts && !(LCDC_REG&128) && !flying)
'''
def mapped(code):
    return code.replace('(uint8_t *)0x9800','maps').replace('(void *)0x9800','maps').replace('(void *)0x9c00','(maps+1024)')
host+=mapped(part('void label','// Hardware coordinates'))
host+=part('void landscape','void video')
host+=part('#define HUD','// DE enters').replace('(volatile uint8_t *)0x9800','maps').replace('(volatile uint8_t *)0x9c00','(maps+1024)')
host+='''
static void display_off(void) {
    assert((LCDC_REG&128) && !pending);
    // Worst case: the ISR owns every line from 144 through 153.
    // With interrupts enabled the polling loop never sees line 145.
    LY_REG=144;
    IF_REG=1;
    if(interrupts) {
        IF_REG=0;
        blank();
        LY_REG=0; // ISR returned after VBlank, polling would retry forever.
    } else LY_REG=145;
    assert(LY_REG==145);
    LCDC_REG &= 127;
    LY_REG=0;
}
#include "scores.h"
extern volatile uint8_t on_title,on_scores;
static unsigned confirm_at=65, hook, expect_record;
static unsigned entry_ticks,receipt_ticks,edit_last,blank_name;
static const char *wanted;
static void check_text(int x,int y,const char *text) {
    while(*text) assert(maps[32*y+x++]==glyph(*text++));
}
static void entry_input(void) {
    assert(wanted && entry_ticks<150 && name_cursor<5);
    check_text(4,2,"NEW RECORD!");
    check_text(5,6,"ENTER NAME");
    if(!entry_ticks) {
        assert(!name_cursor);
        for(int j=0;j<5;j++) assert(maps[8*32+5+2*j]==glyph("KAIYA"[j]));
        if(hook) check_text(11,4," 20");
    }
    assert(maps[9*32+5+2*name_cursor]==205);
    keys=0;
    if(entry_ticks%2) {
        int tile=maps[8*32+5+2*name_cursor];
        if(blank_name) keys=tile!=160 ? J_DOWN : name_cursor==4 ? J_A : J_RIGHT;
        else if(!strcmp(wanted,"KAI") && entry_ticks<=5) keys=J_B;
        else if(edit_last && name_cursor<4) keys=J_RIGHT;
        else if(edit_last && tile==glyph('A')) keys=J_UP;
        else keys=J_START;
    }
    ++entry_ticks;
}
static unsigned title_ticks, menu_ticks, confirm, blink_count;
extern volatile uint8_t on_ending,endings_seen;
static unsigned end_ticks,skip_button,exit_button;
static void ending_input(void);
static void vsync(void) {
    assert(interrupts && (LCDC_REG&128));
    LY_REG=144;
    if(on_ending) {
        ending_input();
    } else if(on_title) {
        assert(!on_ending);
        assert(music_song==MUSIC_THEME && !!NR51_REG==!music_muted && title_ticks<540);
        assert(on_scores==(title_ticks>=300));
        if(on_scores) {
            assert(maps[2*32+5]==glyph('T'));
            for(int i=0;i<5;i++) assert(maps[5*32+3+i]==glyph("KAIYA"[i]));
            for(int i=0;i<3;i++) assert(maps[5*32+16+i]==glyph("120"[i]));
        }
        keys=++title_ticks==confirm_at ? confirm : 0;
        if(endings_seen && title_ticks<4) keys=exit_button;
    } else if(on_name_entry) {
        assert(!flying && !pending && intermission);
        entry_input();
    } else if(wanted && entry_ticks && !flying && receipt_ticks<60) {
        if(hook) {
            check_text(1,9,"5");
            check_text(3,9,wanted);
            check_text(16,9," 20");
        }
        ++receipt_ticks;
    } else if(!flying && !intermission) {
        assert(music_song==MUSIC_OFF && !music_muted && !want_mute);
        assert(++menu_ticks<=4);
        keys=menu_ticks<3 ? confirm : menu_ticks==3 ? 0 : hook ? J_SELECT|J_START : J_A;
    } else if(!flying) {
        assert(!pending && LCDC_REG==0x91 && intermission);
        if(expect_record) for(int i=0;i<11;i++)
            assert(maps[13*32+4+i]==glyph("NEW RECORD!"[i]));
        ++card_ticks;
        if(screen_chords) keys=(card_ticks==5 || card_ticks==10) ? J_START|J_SELECT : 0;
    }
    if(screen_chords && !flying && (keys & J_START)) keys|=J_SELECT;
    blank();
    if(!flying) assert(!paused && !pause_request);
    LY_REG=0;
}
'''
host+='#include "../src/combat.h"\n'+mapped(part('static void draw','void main(void)'))
host+='''
#define LCDCF_OBJON 2
#define set_bkg_data(...) ((void)0)
#define set_bkg_palette(...) ((void)0)
#define set_sprite_palette(...) ((void)0)
#define load_tiles(...) ((void)0)
#define set_vram_byte(addr,v) ((void)0)
void title_pixels(void) {}
static void set_bkg_tiles(int x,int y,int w,int h,const uint8_t *src) {
    if(on_ending) {
        assert(!interrupts && !(LCDC_REG&128) && !VBK_REG && x+w<=20 && y+h<=18);
        for(int i=0;i<h;i++) memcpy(maps+(y+i)*32+x,src+i*w,w);
    } else if(h==2) {
        assert(x==5 && y==8 && w==9);
        memcpy(maps+8*32+5,src,9);
        memcpy(maps+9*32+5,src+9,9);
    } else if(h==1) {
        assert(x==4 && y==15 && w==12 && title_ticks==30*++blink_count);
        int lit=0;
        for(int i=0;i<w;i++) lit|=src[i];
        assert(!!lit==!(blink_count%2));
    }
}
'''
host+='''
#define HOST_SCORES
static uint8_t ram[8192],enabled;
#define SRAM (assert(enabled),ram)
#define SWITCH_RAM_MBC5(n) assert((n)==0)
#define ENABLE_RAM_MBC5 do { assert(!enabled); enabled=1; } while(0)
#define DISABLE_RAM_MBC5 do { assert(enabled); enabled=0; } while(0)
'''
host+=mapped(Path('src/scores.c').read_text())
host+='#define set_sprite_data(...) ((void)0)\nstatic uint8_t attributes[2048];\n'
video=Path('src/video.c').read_text()
host+=mapped(video[video.index('void pause_label'):]).replace('row=maps','row=(VBK_REG ? attributes : maps)')
home=Path('src/ending.c').read_text().split('#include "scores.h"')[1]
host+=mapped(home).replace('#define HOME_MAP (maps)', '#define HOME_MAP (VBK_REG ? attributes : maps)')
host+='#include "../test_ending.h"\n' 
host+='#include "../test_scores.h"\n'
host+=Path('src/title.c').read_text().split('#include "music.h"')[1]
host+=mapped(part('static void select_pilot','void landscape')).replace('(void *)0x9842','maps+66')
host+='''
static void next_call(void) {
    for(int tick=0;tick<120;tick++) {
        radio();
        if(comm_id) assert(lines[comm_id][0]);
    }
}
static uint8_t expected(int side,int moment) {
    int who=crew[side];
    if(!*lines[LINE(who,moment)]) who=crew[3-side];
    return *lines[LINE(who,moment)] ? LINE(who,moment) : 0;
}
static void check_wire(int x,int y) {
    assert(x>=0 && x<128 && y+32>=40 && y+32<=112);
    int offset=(y/8)*256+(x/8)*16+2*(y%8);
    int bit=128>>(x%8);
    assert((canvas[offset]&bit) && (canvas[offset+1]&bit));
    assert(maps[back*1024+(4+y/8)*32+2+x/8]==(128+8*back));
}
static void check_approach(void) {
    memcpy(canvas,sky,sizeof canvas);
    px=12;py=72;
    for(int t=0;t<50;t++) {
        erase_links();
        for(int j=1024;j<2560;j+=2) {
            assert(canvas[j]==sky[j]);
            canvas[j+1]=0;
        }
        if(t<48) serpent(t);
        int visible=0;
        for(int i=0;i<5;i++) {
            int age=t-3*i;
            if(age<0 || age>=36) continue;
            ++visible;
            int r=3+age/9,x=trail[age].u,y=trail[age].v;
            for(int dx=-r;dx<=r;dx++) {
                check_wire(x+dx,y+r-abs(dx));
                check_wire(x+dx,y-r+abs(dx));
                if(!i) { check_wire(x+dx,y); check_wire(x,y+dx); }
            }
        }
        assert(drawn_links==visible);
        back^=1;
    }
    assert(!priority_count[0] && !priority_count[1]);
    assert(!drones_shot && !serpents_broken);
    puts("All 48 serpent frames, both planes, priority and cleanup OK");
}
#include "../test_pause.h"
int main(int argc,char **argv){
    int mode=atoi(argv[1]), rate=atoi(argv[2]), i, j, wins=0, retreat=0, spins=0, damage=0, shield=0, dronehits=0, bolts=0;
    uint8_t history[256]={0}, prev=0;
    screen_chords=argc>4;
    if(mode==15) { check_pause(); return 0; }
    if(mode==14) {
        music_init();
        scores_load();
        pilot=ULTRON; manual=recording=flying=1; choice[pilot]=4;
        crew_setup();
        assert(wing_left==MOCHI && wing_right==DIRECTOR);
        level=3; boss_kind=2; flight_rings=321;
        stage=3; ending=1; aftermath();
        wanted="KAIYA";
        title_card();
        assert(homebound && !on_ending && endings_seen==1 && end_ticks==1620);
        assert(entry_ticks==2 && receipt_ticks==60 && !card_ticks);
        assert(score_saves==2 && points(0)==321 && !strcmp(table.rows[0].name,wanted));
        puts("Final name entry, custom crew, roll and idle ending OK");
        return 0;
    }
    if(mode==13) { check_scores(); return 0; }
    if(mode==11) {
        level=3;crew_setup();hull=3;
        check_approach();
        erase_links(); serpent(0);
        shots[0]=(Shot){trail[17].x,trail[17].y,6};
        erase_links(); serpent(20);
        assert(drawn_links==4 && severed==2 && drones_shot==1 && !serpents_broken);
        assert(sparks[0].x==trail[17].u && sparks[0].y==trail[17].v);
        shots[0]=(Shot){trail[21].x,trail[21].y,5};
        erase_links(); serpent(21);
        assert(drawn_links==3 && severed==3 && serpents_broken==1 && drones_shot==2);
        for(i=22;i<=33;i++) {
            erase_links(); serpent(i);
            assert(drawn_links+drones_shot==5);
            assert(drones_shot==2+(i>=27)+(i>=30)+(i>=33));
        }
        assert(severed==31);
        erase_links(); serpent(0);px=trail[35].x;py=trail[35].y;
        erase_links(); serpent(35);assert(hull==2);
        assert(!on_rim(64,52) && !on_rim(100,52));
        assert(on_rim(42,52) && on_rim(80,67) && !on_rim(85,72));
        grace=0;source_x=40;source_y=42;
        px=64;py=52;pulse=32;shock();assert(hull==2 && !pulse);
        px=42;pulse=32;shock();assert(hull==1 && !pulse);
        arrive();wheel(1);stage=2;
        shots[0]=(Shot){64,53,9};wheel(1);
        assert(boss_hp==16 && broken==0);
        for(i=0;i<12;i++) {
            rotation=hold=0;
            const struct Lamp *p=panel(8*(i/2));
            shots[0]=(Shot){2*p->x-64,2*p->y-31,9};
            wheel(i);
            assert(boss_hp==15-i && broken==(i+1)/2 && lit[i/2]==1-i%2);
        }
        assert(queue[ARM1]==LINE(MOCHI,3) && queue[ARM2]==LINE(ROCK,3) && queue[ARM3]==LINE(MOCHI,3));
        fight_time=100;
        for(i=0;i<4;i++){
            shots[0]=(Shot){64,53,9};boss(i);
            assert(boss_hp==3-i);
        }
        assert(stage==3 && bosses_beaten==1);
        puts("serpent and wheel checks passed");
        return 0;
    }
    if(mode==5) {
        const uint8_t defaults[][2]={{4,5},{2,0},{5,1},{4,1},{3,0},{2,0}};
        const uint8_t portraits[]={11,10,5,6,8,9,12,13};
        assert(!memcmp(faces+PAX,portraits,sizeof portraits));
        int friday_calls=0,director_calls=0;
        assert(!strcmp(lines[FOLLOW_ME],"MOCHI, FOLLOW ME!"));
        assert(!strcmp(lines[FILE_SAVED],"JARVIS, FILE SAVED!"));
        for(pilot=0;pilot<6;pilot++){
            unsigned seen=0;
            for(i=0;i<9;i++){
                assert(choice[pilot]==i);
                keys=J_A; choose(); crew_setup();
                assert(wing_left==crew[1] && wing_right==crew[2]);
                assert(wing_left!=wing_right && wing_left!=pilot && wing_right!=pilot);
                assert(wing_left<=DOT && wing_right<=DOT);
                seen|=(1u<<wing_left)|(1u<<wing_right);
                if(pilot==MOCHI || pilot==ULTRON)
                    assert(aboard(MOCHI) && aboard(ULTRON));
                else if(i==1) assert(wing_left==PAX && wing_right==DUET);
                if(!i) assert(!memcmp(crew+1,defaults[pilot],2));
                if(i==1 || (i==2 && pilot!=ULTRON && pilot!=MOCHI)) assert(aboard(PAX) || aboard(DUET));
                assert(7+strlen(names[wing_left])+strlen(names[wing_right])<=20);
                for(int side=1;side<=2;side++) for(int n=3;n<=6;n++) {
                    uint8_t id=wing_line(side,n);
                    assert(id==expected(side,n));
                    if(id){
                        call(id);
                        assert(*lines[comm_id] && speaker>=1 && speaker<=2);
                        assert(crew[speaker]==line_owner[id] && portrait==160+18*speaker);
                    }
                }
                launch();
                if(aboard(PAX) && aboard(MOCHI)){
                    next_call();
                    assert(comm_id==FOLLOW_ME && crew[speaker]==PAX && !queue[FOLLOW]);
                }else assert(!queue[FOLLOW]);
                stage=3;phase=29;ending=0;aftermath();
                next_call();
                assert(comm_id==LINE(pilot,6));
                next_call();
                assert(comm_id==expected(2,3));
                next_call();
                if(aboard(DUET) && aboard(JARVIS))
                    assert(comm_id==FILE_SAVED && crew[speaker]==DUET);
                else assert(!comm_id);
                ending=0;aftermath();assert(!queue[SAVED]);
                memset((void*)queue,0,sizeof queue);
                launch();
                formation(0);
                assert(!!queue[PAX_CUE]==(aboard(PAX)&&aboard(FRIDAY)));
                if(queue[PAX_CUE]){
                    next_call();assert(comm_id==LINE(pilot,2));
                    next_call();assert(comm_id==CALL_IT && crew[speaker]==FRIDAY);
                    ++friday_calls;
                    formation(0);assert(!queue[PAX_CUE]);
                }
                memset((void*)queue,0,sizeof queue);
                if(aboard(DIRECTOR) && aboard(PIXEL)){
                    ++director_calls;
                    for(int k=0;k<2;k++){
                        streak=9;crossing=1;px=targets[0];py=targets[1];gates=5;score();
                        assert(!queue[FRAMES]);
                        uint8_t want=expected(1+k,3);
                        if(k && want==LINE(DIRECTOR,3) && expected(1,3)==want)
                            want=DIRECTOR_ALT+2;
                        next_call();assert(comm_id==want);
                        next_call();
                        if(!k) assert(comm_id==NICE_FRAMES && crew[speaker]==DIRECTOR);
                        else assert(comm_id!=NICE_FRAMES);
                    }
                }
                memset((void*)queue,0,sizeof queue);
                arrive();
                assert(queue[SIGNATURE]==((wing_right==ROCK || (pilot==ROCK && i<3)) ? LINE(ROCK,6) : expected(1,6)));
                memset((void*)queue,0,sizeof queue);
                manual=0;crew_setup();assert(!memcmp(crew+1,defaults[pilot],2));
                keys=J_SELECT|J_A;choose();crew_setup();assert(!memcmp(crew+1,defaults[pilot],2));
                parked=0;keys=J_SELECT|J_B;choose();crew_setup();assert(!memcmp(crew+1,defaults[pilot],2));
                shortcut=manual=held=0;
                keys=J_DOWN;choose();
            }
            assert(!choice[pilot]);
            for(j=FRIDAY;j<=DOT;j++) assert(seen&(1u<<j));
            assert(seen&(1u<<PAX)); assert(seen&(1u<<DUET));
            keys=J_UP;
            for(j=8;j>=0;j--){choose();assert(choice[pilot]==j);}
        }
        assert(friday_calls && director_calls);
        assert(!strcmp(lines[CALL_IT],"PAX, CALL IT IN!"));
        assert(!strcmp(lines[NICE_FRAMES],"NICE FRAMES, PIXEL"));
        pilot=PIXEL;choice[pilot]=4;manual=1;crew_setup();launch();
        for(int k=0;k<3;k++) for(j=1;j<=6;j++){
            call(LINE(DIRECTOR,j));
            assert(comm_id==(k==1 ? DIRECTOR_ALT+j-1 : LINE(DIRECTOR,j)));
            assert(crew[speaker]==DIRECTOR && *lines[comm_id]);
        }
        puts("pair cycling, defaults, bond and special calls passed");
        return 0;
    }
    music_init();
    assert(music_song==MUSIC_OFF && !NR51_REG);
    hook=mode==12;
    edit_last=rate==3;
    const char *entered=edit_last ? "KAIYB" : "KAIYA";
    if(hook) {
        pilot=ROCK; choice[PIXEL]=1;
        confirm_at=400; confirm=J_START;
        interrupts=0; select_pilot();
        assert(!on_title && !on_scores && recording && pilot==PIXEL && !manual);
        steer();
        assert(!want_mute && !music_muted && !manual);
        keys=0; steer(); mode=7; interrupts=1; LCDC_REG=0x93;
    }
    if(mode==9 || mode==0) {
        if(atoi(argv[3])>=2) confirm_at=400;
        confirm=mode==9 ? (atoi(argv[3])%2 ? J_START : J_A) : 0;
        interrupts=0;
        select_pilot();
        assert(!on_title && !music_muted && !want_mute && music_song==MUSIC_OFF);
        assert(!interrupts && !(LCDC_REG&128));
        if(confirm) {
            assert(title_ticks==confirm_at && menu_ticks==4 && manual && recording && blink_count==(confirm_at==65 ? 2 : 9));
            puts("title confirm and held input OK");
            return 0;
        }
        assert(title_ticks==540 && !recording && !on_scores && !menu_ticks && !manual && pilot==PIXEL && blink_count==9);
        puts("idle title to PIXEL attract OK");
    }
    sample_start(J_START);update_mute();
    assert(music_muted && marker[0][0]==glyph('M'));
    if(hook && !edit_last) {
        sample_start(0); sample_start(J_START); update_mute();
        assert(!music_muted);
    }
    pilot=atoi(argv[3]);
    if(mode==6 || mode==7 || mode==8 || mode==10) {
        int transitions=0, frames=0;
        if(!hook) { keys=J_DOWN; choose(); }
        keys=mode==10 ? J_SELECT|J_DOWN : mode==6 ? J_SELECT|J_UP : mode==7 ? 0 : J_SELECT|J_A;
        choose(); crew_setup(); hull=3; launch();
        dusk=levels[level-1].dusk;
        if(shortcut && !recording && level==1) arrive();
        assert(choice[pilot]==1 && level==(mode==10 ? 3 : mode==6 ? 2 : 1) && !stage);
        assert(wing_left==MOCHI && wing_right==ROCK);
        flying=1;
        for(i=0;i<12000;i++) {
            if(i==5) keys=0;
            draw(phase);
            if(i==15 && (mode==6 || mode==10)) assert(!manual && !shortcut);
            if(!stage && !intermission) ++frames;
            uint16_t before=frames_drawn;
            uint8_t bank=back;
            uint8_t displayed=serpent_links;
            // A slow draw misses the first transfer opportunity.
            if(rate==3) vsync();
            pending=2;
            vsync();
            assert(serpent_links==displayed);
            assert(pending==1 && back==bank && frames_drawn==before);
            vsync();
            assert(serpent_links==drawn_links && serpent_links<=5);
            if(serpent_links) assert(level==3 && !stage && serpent_wave());
            assert(!pending && back!=bank && frames_drawn==before+1);
            assert(LCDC_REG==(bank ? 0x9b : 0x93) && !VBK_REG);
            if(transitions==3) {
                assert(!stage && !intermission && phase==1 && bank==1);
                break;
            }
            if(intermission) {
                assert(!stage && !phase && !slot && !wave);
                assert(intermission==level%3+1);
                assert(frames==(level==3 ? 1160 : dusk ? 1120 : 1200));
                printf("level %d broken %d rings %d wins %d vbl %d\\n",level,serpents_broken,rings_hit,bosses_beaten,vbl_count);
                assert(boss_kind==(level==3 ? 2 : 1));
                if(level==3 && mode!=8) assert(serpents_broken);
                assert(bosses_beaten==(mode==8 ? 0 : transitions+1));
                if(mode!=8) assert(drones_shot && rings_hit==20*(transitions+1));
                uint16_t count=vbl_count;
                card_ticks=0;
                unsigned first=hook && !transitions;
                wanted=first ? entered : NULL;
                uint16_t mt=music_ticks;
                uint8_t mute=music_muted;
                assert(homebound==(level==3 && mode!=8));
                if(homebound && rate==3) {
                    skip_button=mode==10 ? J_START : J_DOWN;
                    exit_button=mode==10 ? J_A : J_START;
                }
                title_card();
                if(hook) {
                    assert(!on_name_entry && receipt_ticks==60 && entry_ticks==(edit_last ? 12 : 2));
                    assert(score_saves==transitions+2 && points(rank_now)==flight_rings);
                    assert(!strcmp(table.rows[rank_now].name,entered) && !enabled);
                    assert(!strcmp((char *)ram+5+rank_now*14,entered));
                    assert(points(4)==(transitions ? 30 : 20));
                    if(first) {
                        assert(ram[73]==20 && music_muted==mute && want_mute==mute);
                        assert(music_ticks==mt+entry_ticks+60);
                        keys=0;
                    }
                } else assert(!score_saves && !entry_ticks && !on_name_entry);
                assert(card_ticks==(first ? 0 : 120) && count==vbl_count && frames_drawn==before+1);
                if(homebound) {
                    assert(!flying && !interrupts && !on_ending && endings_seen==1);
                    assert(end_ticks==(skip_button ? 183 : 1620));
                    assert(!intermission && music_muted==mute && want_mute==mute);
                    ++transitions;
                    break;
                }
                assert(!endings_seen && !on_ending);
                assert(flying && interrupts && !pending && !intermission && !phase);
                assert(back==1 && LCDC_REG==0x93 && frame_start==(uint8_t)count);
                assert(!memcmp(maps,maps+1024,1024));
                assert(level==dusk+1);
                assert(comm_id==LINE(pilot,1) && music_song==MUSIC_LAUNCH);
                ++transitions;
                frames=0;
            }
        }
        assert(transitions==(mode==10 ? 1 : mode==6 ? 2 : 3) && i<12000);
        if(mode==7) assert(level==3 && vbl_count+900<18000);
        if(hook) {
            assert(score_saves==4 && points(2)==60 && !strcmp(table.rows[2].name,entered));
            // Independently exercise a promotion on an ordinary card.
            homebound=0; flying=interrupts=1; LCDC_REG=0x93;
            expect_record=1; card_ticks=0; intermission=2; flight_rings=121;
            title_card();
            assert(card_ticks==120 && score_saves==5 && points(0)==121);
            assert(!memcmp(maps,maps+1024,1024));
            memset(&table,0,sizeof table);
            scores_load();
            assert(score_saves==5 && points(0)==121 && !strcmp(table.rows[0].name,entered));
            puts("SELECT+START persistence and full record card OK");
        }
        if(!hook && homebound) {
            reset_flight();
            assert(!recording && !flight_rings && !manual && level==1 && !pilot);
            confirm=title_ticks=blink_count=0;
            select_pilot();
            assert(title_ticks==540 && !manual && !recording && endings_seen==1);
        }
        printf("stage transitions OK mode %d rate %d\\n",mode,rate);
        return 0;
    }
    keys=mode==1 ? J_SELECT|J_A : mode==2 ? J_SELECT|J_B : mode==3 ? J_A : 0;
    choose(); crew_setup(); hull=3; launch();
    if(shortcut) arrive();
    assert(stage==(mode==2));
    music_play(MUSIC_LAUNCH);flying=1;
    sample_start(J_START);update_mute();
    assert(music_muted && !NR51_REG);
    sample_start(0);sample_start(J_START);update_mute();
    assert(!music_muted && NR51_REG==255 && marker[1][0]==160);
    int arrival=0, victory=0;
    if(mode==4){
        int peak=0,k;
        manual=1;
        for(int effect=0;effect<5;effect++) for(py=35;py<=72;py++)
        for(i=0;i<64;i++){
            uint8_t rows[256]={0};
            vbl_count=i;
            shield_timer=effect==1;
            guard=effect==2 ? 42-(i%42) : 0;
            heal=effect==3 ? 40-(i%40) : 0;
            burst=effect==4 ? 40-(i%40) : 0;
            steer();
            for(j=0;j<40;j++) if(shadow_OAM[j].y){
                assert(j<39);
                for(k=0;k<8;k++){
                    int count=++rows[shadow_OAM[j].y+k];
                    assert(count<=10);
                    if(count>peak) peak=count;
                }
            }
        }
        printf("peak sprites per scanline %d\\n",peak);
        shield_timer=1;miss();assert(!shield_timer && hull==3);
        return 0;
    }
    steer();
    for(i=0;i<12000;i++){
        uint8_t h=hull;
        if(mode==3){
            if(i==4) keys=0;
            if(i==5) keys=J_A;
        }else if(i>3) keys=0;
        if(!mode && (i==8 || i==10)) keys=J_START;
        draw(phase);
        if(i==0 && !mode) assert(!crossing && !flash && !rings_hit);
        if(i==0 && stage==1) assert(queue[SIGNATURE]==LINE((pilot==ROCK||crew[2]==ROCK)?ROCK:crew[1],6));
        if(mode==3){
            if(i<6) assert(!shots[0].z);
            if(i==6){assert(shots[0].z);return 0;}
        }
        if(hull!=h && !stage) dronehits++;
        if(hull!=h && stage==2) bolts++;
        if(stage==3 && !wins) wins=i*rate;
        if(stage==4) retreat=1;
        for(j=0;j<rate;j++){
            ++vbl_count;timers();
            if(j==rate-1){if(crossing) score();++phase;}
            radio();steer();music_tick();update_mute();
            assert(music_ticks==vbl_count+title_ticks);
            if(!mode && i>=8){
                assert(!manual && music_muted==(i<10));
                assert(NR51_REG==(i<10 ? 0 : 255));
                assert(marker[0][0]==(i<10 ? glyph('M') : 160));
                assert(!memcmp(marker[0],marker[1],4));
            }
            if(vbl_count==1) assert(music_song==MUSIC_LAUNCH && NR14_REG && NR24_REG && NR34_REG && NR44_REG);
            if(mode!=2 && vbl_count==145) assert(music_song==MUSIC_THEME);
            if(music_song==MUSIC_ARRIVAL) { if(!arrival) assert(stage==1); ++arrival; }
            if(music_song==MUSIC_VICTORY) { if(!victory) assert(stage==3); ++victory; }
            if(comm_id && prev!=comm_id) history[comm_id]++;
            prev=comm_id;
            assert(hull<=3 && (hull || spin));
            if(shield_timer) shield=1;
            if(spin==24) spins++;
            if(hull!=h) damage++;
        }
        if((wins||retreat) && stage==0) break;
    }
    printf("mode %d pilot %d vbl/frame %d hits %d kills %d winVBL %d retreat %d bond %d spins %d dronehits %d bolts %d\\n",mode,pilot,rate,rings_hit,drones_shot,wins,retreat,bond_events,spins,dronehits,bolts);
    assert(i<12000 && arrival==96 && music_song==MUSIC_THEME);
    assert(victory==(wins ? 96 : 0));
    if(mode==1) {
        assert(parked && !rings_hit && !drones_shot && retreat && damage && spins && dronehits && bolts);
        if(pilot==ULTRON || pilot==MOCHI) assert(bond_events);
        assert(history[LINE(crew[2],5)]);
    }else{
        assert(wins && wins<5400 && bosses_beaten==1);
        assert(history[LINE(pilot,6)] && history[LINE(crew[2],3)]>=2 && history[LINE(crew[1],3)]);
        if(!mode) assert(drones_shot && rings_hit==20 && shield && history[1] && history[LINE(EIGHT,5)]);
    }
}
'''
# Check every call at entry, including during the full stage simulations.
host=host.replace('static void call(uint8_t id) {',
                  'static void call(uint8_t id) { assert(id && id<sizeof lines/sizeof *lines && *lines[id]);')
Path('build/test.c').write_text(host)
os.environ['TMPDIR']=os.path.abspath('build')
subprocess.run(['cc','-std=c99','-O2','-Isrc','build/test.c','src/song_data.c','-o','build/test'],check=True)
for mode,pilot in [(9,1),(9,3),(12,0),(10,0)]:
    subprocess.run(['build/test',str(mode),'3',str(pilot),'chords'],check=True)
subprocess.run(['build/test','15','2','0'],check=True)
subprocess.run(['build/test','11','2','0'],check=True)
subprocess.run(['build/test','14','2','0'],check=True)
subprocess.run(['build/test','13','2','0'],check=True)
for start in ('0','1','2','3'): subprocess.run(['build/test','9','2',start],check=True)
subprocess.run(['build/test','5','2','0'],check=True)
subprocess.run(['build/test','4','2','0'],check=True)
for rate in (2,3):
    for mode,pilots in enumerate([[0],[0,3,4],range(6),[0]]):
        for p in pilots: subprocess.run(['build/test',str(mode),str(rate),str(p)],check=True)
    for mode in (6,7,8,10,12):
        subprocess.run(['build/test',str(mode),str(rate),'0'],check=True)
