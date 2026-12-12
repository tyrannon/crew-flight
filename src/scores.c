#pragma bank 5
#ifndef HOST_SCORES
#include <gb/gb.h>
#include <gb/cgb.h>
#define SRAM ((volatile uint8_t *)0xa000)
#endif
#include <string.h>
#include "scores.h"

volatile uint8_t score_saves;
typedef struct {
    char name[12];
    uint8_t lo,hi;
} Entry;
typedef struct {
    char magic[4];
    uint8_t version;
    Entry rows[5];
    uint8_t sum1,sum2;
} Save;
static const Save defaults={
    {'C','R','E','W'},1,
    {{"KAIYA",120,0},{"JARVIS",80,0},{"MOCHI",50,0},{"8B",30,0},{"BOB",10,0}},0,0
};
static Save table;
static uint8_t rank_now; // 5 until this launch qualifies
static const char pilots[][13]={"PIXEL","JARVIS","8B","ULTRON","MOCHI","ROCK LOBSTER"};

static uint16_t points(uint8_t i) {
    return table.rows[i].lo | ((uint16_t)table.rows[i].hi<<8);
}

static uint16_t checksum(void) {
    uint8_t a=0,b=0,i;
    const uint8_t *p=(const uint8_t *)&table;
    for(i=0;i<sizeof(Save)-2;i++) {
        a+=*p++;
        b+=a;
    }
    return a | ((uint16_t)b<<8);
}

static void save_table(void) {
    uint8_t i;
    uint16_t sum=checksum();
    table.sum1=sum;
    table.sum2=sum>>8;
    ENABLE_RAM_MBC5;
    for(i=0;i<sizeof(Save);i++) SRAM[i]=((uint8_t *)&table)[i];
    DISABLE_RAM_MBC5;
    ++score_saves;
}

void scores_load(void) BANKED {
    uint8_t i;
    uint16_t last=999;
    rank_now=5;
    SWITCH_RAM_MBC5(0);
    ENABLE_RAM_MBC5;
    for(i=0;i<sizeof(Save);i++) ((uint8_t *)&table)[i]=SRAM[i];
    DISABLE_RAM_MBC5;
    for(i=0;i<4;i++) if(table.magic[i]!=defaults.magic[i]) break;
    if(i==4 && table.version==defaults.version && checksum()==(table.sum1 | ((uint16_t)table.sum2<<8))) {
        for(i=0;i<5;i++) {
            if(!table.rows[i].name[0] || points(i)>last) break;
            last=points(i);
        }
        if(i==5) return;
    }
    memcpy(&table,&defaults,sizeof(Save));
    save_table();
}

static const palette_color_t colours[]={
    RGB(2,3,9),0,0,RGB(22,31,31),
    RGB(2,3,9),0,0,RGB(31,23,6),
    RGB(2,3,9),0,0,RGB(6,29,31)
};
volatile uint8_t on_name_entry;
volatile uint8_t name_cursor;
void stop_display(void);

static void show_points(uint8_t x,uint8_t y,uint16_t n) {
    char num[4];
    num[0]=num[1]='0';
    while(n>=100) { ++num[0]; n-=100; }
    while(n>=10) { ++num[1]; n-=10; }
    if(num[0]=='0') {
        num[0]=' ';
        if(num[1]=='0') num[1]=' ';
    }
    num[2]='0'+n; num[3]=0;
    label(x,y,num);
}

static void show_row(uint8_t i,uint8_t y) {
    char name[13];
    name[0]='1'+i; name[1]=0;
    label(1,y,name);
    memcpy(name,table.rows[i].name,12);
    name[12]=0;
    label(3,y,name);
    show_points(16,y,points(i));
}

void scores_show(void) BANKED {
    uint8_t i;
    set_bkg_palette(0,3,colours);
    VBK_REG=1;
    memset((void *)0x9800,0,576);
    memset((uint8_t *)0x9800+32*2,2,20);
    memset((uint8_t *)0x9800+32*5,1,20);
    VBK_REG=0;
    memset((void *)0x9800,160,576);
    label(5,2,"TOP PILOTS");
    for(i=0;i<5;i++) show_row(i,5+2*i);
    label(4,16,"PRESS START");
}

static const char alphabet[]="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 ";
static char slots[5];

static uint8_t name_length(void) {
    uint8_t n=5;
    while(n && slots[n-1]==' ') --n;
    return n;
}

static uint8_t edit(uint8_t press) {
    uint8_t i=name_cursor,n=name_length();
    if((press & J_START) || ((press & J_A) && i==4))
        return !n || n>=3;
    if(press & J_B) {
        if(n>3) {
            char last=slots[n-1];
            slots[n-1]=' ';
            // Trimming a gap must not take the name below three slots.
            if(name_length()<3) slots[n-1]=last;
            else name_cursor=name_length()-1;
        }
    } else if(press & (J_UP|J_DOWN)) {
        uint8_t j=0;
        while(alphabet[j]!=slots[i]) ++j;
        if(press & J_UP) j=j==36 ? 0 : j+1;
        else j=j ? j-1 : 36;
        slots[i]=alphabet[j];
    } else if((press & (J_RIGHT|J_A)) && i<4) ++name_cursor;
    else if((press & J_LEFT) && i) --name_cursor;
    return 0;
}

static void paint_slots(void) {
    uint8_t tiles[18],i;
    memset(tiles,160,sizeof tiles);
    for(i=0;i<5;i++) {
        char c=slots[i];
        if(c!=' ') tiles[2*i]=c>='A' ? 171+c-'A' : 161+c-'0';
        tiles[9+2*i]=i==name_cursor ? 205 : 199;
    }
    set_bkg_tiles(5,8,9,2,tiles);
}

static void enter_name(uint8_t pilot_id,uint16_t rings,char *name) {
    uint8_t old,key,press,n;
    // Palette 1 is the flight HUD. Scenery reloads the other palettes.
    set_bkg_palette(2,2,colours+4);
    VBK_REG=1;
    memset((void *)0x9800,1,576);
    memset((uint8_t *)0x9800+32*2,2,20);
    memset((uint8_t *)0x9800+32*9,3,20);
    VBK_REG=0;
    memset((void *)0x9800,160,576);
    label(4,2,"NEW RECORD!");
    label(5,4,"RINGS");
    show_points(11,4,rings);
    label(5,6,"ENTER NAME");
    label(2,12,"LR MOVE  UD EDIT");
    label(2,14,"B DELETE  A NEXT");
    label(4,16,"START SAVE");
    memcpy(slots,"KAIYA",5);
    name_cursor=0;
    paint_slots();
    old=joypad();
    on_name_entry=1;
    DISPLAY_ON;
    enable_interrupts();
    for(;;) {
        vsync();
        key=joypad();
        press=key & ~old;
        old=key;
        if(!press) continue;
        if(edit(press)) break;
        paint_slots();
    }
    stop_display();
    on_name_entry=0;
    n=name_length();
    if(!n) memcpy(name,pilots[pilot_id],12);
    else {
        memset(name,0,12);
        memcpy(name,slots,n);
    }
}

// Called between stages with the LCD off and flight updates suspended.
uint8_t scores_update(uint8_t pilot_id,uint16_t rings) BANKED {
    uint8_t i=rank_now,first=i==5;
    char name[12];
    if(rings>999) rings=999;
    if(first) {
        if(rings<=points(4)) return CARD_NORMAL;
        enter_name(pilot_id,rings,name);
    } else {
        if(rings<=points(i)) return CARD_NORMAL;
        memcpy(name,table.rows[i].name,12);
    }
    while(i && rings>points(i-1)) {
        if(i<5) table.rows[i]=table.rows[i-1];
        --i;
    }
    memcpy(table.rows[i].name,name,12);
    table.rows[i].lo=rings;
    table.rows[i].hi=rings>>8;
    rank_now=i;
    save_table();
    if(!first) return i ? CARD_NORMAL : CARD_HIGH;

    memset((uint8_t *)0x9800+32*6,160,32*12);
    show_row(i,9);
    DISPLAY_ON;
    enable_interrupts();
    for(i=0;i<60;i++) vsync();
    stop_display();
    // Restore the HUD attributes. landscape() rebuilds both playfields.
    VBK_REG=1;
    memcpy((void *)0x9800,(void *)0x9c00,576);
    VBK_REG=0;
    return CARD_NAME;
}

void stage_text(uint8_t number,const char *name,uint8_t record) BANKED {
    if(number) {
        label(6,9,"STAGE ");
        ((uint8_t *)0x9800)[9*32+12]=161+number;
    } else {
        set_bkg_palette(0,3,colours);
        VBK_REG=1;
        memset((void *)0x9800,0,576);
        VBK_REG=0;
        memset((void *)0x9800,160,576);
        label(2,9,"FLIGHT COMPLETE!");
    }
    label((20-strlen(name))/2,11,name);
    if(record==CARD_HIGH) label(4,13,"NEW RECORD!");
}
