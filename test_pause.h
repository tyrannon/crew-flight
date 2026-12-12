static void input_tick(uint8_t input) {
    keys=input;
    LY_REG=144;
    blank();
    if(!paused && flying) update_mute();
}

static void check_pause(void) {
    const uint8_t chord=J_START|J_SELECT;
    music_init();
    music_play(MUSIC_THEME);
    crew_setup();
    hull=3;
    flying=1;
    for(level=1;level<=3;level++) for(int order=0;order<2;order++) {
        stage=order ? 2 : 0;
        boss_kind=level==3 ? 2 : 1;
        fight_time=300;
        boss_hp=7;
        flight_rings=23;
        calls=90;
        shield_ticks=45;
        shield_timer=3;
        cooldown=80;
        music_set_mute(want_mute=order);
        back=order;
        input_tick(0);
        for(int i=0;i<4;i++) input_tick(order ? J_START : J_SELECT);
        input_tick(chord);
        assert(pause_request && !manual && !paused && music_muted==order);
        pending=2;
        uint8_t old[2048],attr[2048];
        memset(maps,66,sizeof maps);
        memset(attributes,128+8*!back,sizeof attributes);
        memcpy(old,maps,sizeof maps);
        memcpy(attr,attributes,sizeof attributes);
        input_tick(chord);
        assert(paused && !NR51_REG && !VBK_REG);
        int row=(!back)*1024+32*16, off=row+7;   /* PIXEL 12-11: PAUSED on the comm line, row blanked, attributes untouched */
        for(int i=0;i<6;i++) assert(maps[off+i]==glyph("PAUSED"[i]));
        for(int i=0;i<20;i++) if(i<7 || i>12) assert(maps[row+i]==160);
        assert(!memcmp(attr,attributes,sizeof attributes));
        uint16_t frames=frames_drawn,vbl=vbl_count,time=fight_time,music=music_ticks;
        uint8_t x=px,y=py,t=phase,left=remaining;
        const uint8_t *pos=cursor;
        OAM_item_t sprites[40];
        memcpy(sprites,shadow_OAM,sizeof sprites);
        for(int i=0;i<180;i++) {
            input_tick(i<10 ? chord : J_RIGHT|J_UP|J_A);
            assert(paused && pending==2 && frames_drawn==frames && vbl_count==vbl);
            assert(px==x && py==y && phase==t && fight_time==time && boss_hp==7);
            assert(!memcmp(sprites,shadow_OAM,sizeof sprites));
            assert(flight_rings==23 && calls==84 && shield_ticks==39 && cooldown==74);
            assert(cursor==pos && remaining==left && music_ticks==music && !NR51_REG);
            assert(music_muted==order && want_mute==order);
        }
        input_tick(order ? chord : J_START);
        assert(!paused && !!NR51_REG==!order && !memcmp(old,maps,sizeof maps));
        assert(!memcmp(attr,attributes,sizeof attributes) && !VBK_REG);
        input_tick(J_START);
        input_tick(0);
        assert(!pending && frames_drawn==frames+1 && vbl_count==vbl+2);
        assert(music_ticks==music+2 && calls==82 && fight_time==time-2*order);
        assert(music_muted==order && want_mute==order && !manual);
    }
    for(int i=0;i<8;i++) input_tick(J_START);
    assert(!music_muted && !paused);
    input_tick(0);
    input_tick(J_START);
    input_tick(0);
    assert(music_muted && !paused);
    attract=1;
    input_tick(chord);
    assert(!paused && !pause_request && !music_muted && manual);
    flying=attract=0;
    input_tick(0);
    input_tick(chord);
    assert(!paused && !pause_request);
    puts("Pause, both chord orders, three-second freeze, resume, mute and demo OK");
}
