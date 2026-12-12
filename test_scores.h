// Included by the host harness with a byte-addressed mock cartridge.
static void check_scores(void) {
    assert(sizeof(Save)==77 && sizeof(Entry)==14);
    memset(ram,255,sizeof ram);
    scores_load();
    assert(score_saves==1 && !enabled && !memcmp(ram,"CREW\1",5));
    const char *names_expected[]={"KAIYA","JARVIS","MOCHI","8B","BOB"};
    int totals[]={120,80,50,30,10};
    for(int i=0;i<5;i++) {
        assert(!strcmp((char *)ram+5+i*14,names_expected[i]));
        assert(ram[17+14*i]==totals[i] && !ram[18+14*i]);
    }
    unsigned a=0,b=0;
    for(int i=0;i<75;i++){a+=ram[i]; b+=a;}
    assert(ram[75]==(uint8_t)a && ram[76]==(uint8_t)b);
    uint8_t fresh[77];
    memcpy(fresh,ram,77);
    for(int i=0;i<77;i++) {
        ram[i]^=1;
        scores_load();
        assert(score_saves==i+2 && !enabled && !memcmp(fresh,ram,77));
    }
    memcpy(slots,"KAIYA",5);
    name_cursor=1;
    assert(!edit(J_DOWN) && slots[1]==' ');
    assert(!edit(J_DOWN) && slots[1]=='9');
    assert(!edit(J_UP) && slots[1]==' ');
    assert(!edit(J_UP) && slots[1]=='A');
    slots[1]='Z';
    assert(!edit(J_UP) && slots[1]=='0');
    assert(!edit(J_DOWN) && slots[1]=='Z');
    assert(!edit(J_LEFT) && !name_cursor);
    memcpy(slots,"KAIYA",5);
    name_cursor=4;
    assert(edit(J_A));
    assert(!edit(J_B) && name_cursor==3 && name_length()==4);
    assert(!edit(J_B) && name_cursor==2 && name_length()==3);
    assert(!edit(J_B) && !memcmp(slots,"KAI  ",5) && edit(J_START));
    slots[2]=' ';
    assert(!edit(J_START));
    intermission=1;
    interrupts=0; LCDC_REG=0x11;
    blank_name=1; wanted="PIXEL";
    scores_update(PIXEL,10);
    assert(rank_now==5 && score_saves==78);
    scores_update(PIXEL,20);
    assert(rank_now==4 && points(4)==20 && score_saves==79);
    scores_update(PIXEL,20);
    assert(score_saves==79);
    scores_update(PIXEL,80);
    assert(rank_now==2 && points(1)==80 && points(3)==50 && points(4)==30);
    assert(scores_update(PIXEL,121)==CARD_HIGH);
    stage_text(1,"NIGHT COURSE",CARD_HIGH);
    assert(!memcmp(table.rows[0].name,"PIXEL",5) && points(1)==120 && points(2)==80);
    assert(maps[13*32+4]==glyph('N'));
    scores_update(PIXEL,1001);
    assert(rank_now==0 && points(0)==999 && ram[17]==231 && ram[18]==3);
    memset(&table,0,sizeof table);
    scores_load();
    assert(rank_now==5 && points(0)==999 && score_saves==82 && !enabled);
    entry_ticks=receipt_ticks=0;
    wanted="ROCK LOBSTER";
    scores_update(ROCK,300);
    scores_show();
    for(int i=0;i<12;i++) assert(maps[7*32+3+i]==glyph("ROCK LOBSTER"[i]));
    assert(points(1)==300 && points(2)==120 && points(4)==50);
    scores_load();
    blank_name=0; wanted="KAI";
    keys=entry_ticks=receipt_ticks=0;
    assert(scores_update(PIXEL,400)==CARD_NAME);
    assert(!memcmp(ram+19,(char[12]){"KAI"},12) && receipt_ticks==60);
    crew_setup();
    px=targets[0]; py=targets[1];
    for(int i=1;i<=1024;i++) {
        crossing=1; score(); instruments();
        int n=i>999 ? 999 : i;
        assert(flight_rings==i && maps[49]==161+n/100 && maps[50]==161+n/10%10 && maps[51]==161+n%10);
    }
    puts("SRAM repair, reboot, ranking, full names, 16-bit count and HUD cap OK");
}
