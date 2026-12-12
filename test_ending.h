static void centered(int y,const char *s) {
    check_text((20-strlen(s))/2,y,s);
}

static void ending_input(void) {
    const char *all[]={"PIXEL","JARVIS","8B","ULTRON","MOCHI","ROCK LOBSTER","PAX",
        "DUET","FRIDAY","DIRECTOR","BOB","KITTY SCOUT","CHATTY","DOT"};
    unsigned t=++end_ticks;
    assert(t<=1620 && !flying && !pending && !on_title && !on_name_entry);
    assert(endings_seen==1 && !VBK_REG && !intermission);
    keys=0;
    if(t==1) {
        assert(music_song==MUSIC_VICTORY);
        if(wanted) assert(receipt_ticks==60 && !on_name_entry && points(rank_now)==flight_rings);
    }
    if(t>=120) assert(music_song==MUSIC_THEME);
    if(t==179) keys=J_B;
    if(t==180) keys=skip_button;
    if(t>(skip_button ? 180 : 1020)) {
        centered(10,"(C) 2026 KAIYA +");
        centered(11,"KITTYLAND CREW");
        centered(15,"START OR A");
        if(t==181) keys=skip_button;
        if(t==183) keys=exit_button;
    } else if(t<=240) {
        for(int i=0;i<3;i++) {
            OAM_item_t o=shadow_OAM[6*i];
            assert(o.prop==8+i && o.tile==30*i+6*((t-1)/48));
            if(t==1) assert(o.y>=131);
            if(t==240) assert(o.y<=75);
        }
    } else if(t<=360) {
        assert(maps[98]==96 && maps[209]==159);
        assert(attributes[98]==8 && attributes[209]==8 && attributes[97]==7);
    } else if(t<=570) {
        char n[6];
        snprintf(n,sizeof n,"%u",flight_rings);
        centered(2,"PILOT"); centered(4,all[pilot]);
        centered(7,"WINGS"); centered(9,all[wing_left]);
        centered(10,"+"); centered(11,all[wing_right]);
        centered(14,"RINGS"); centered(16,n);
    } else if(t<=900) {
        centered(1,"THE KITTYLAND CREW");
        if(t<=750) {
            centered(4,"PIXEL   JARVIS");
            centered(7,"8B  ULTRON");
            centered(10,"MOCHI   ROCK LOBSTER");
            centered(13,"PAX   DUET");
            centered(16,"FRIDAY  DIRECTOR");
        } else {
            centered(5,"BOB");
            centered(8,"KITTY SCOUT");
            centered(11,"CHATTY");
            centered(14,"DOT");
        }
    } else centered(8,"THANKS FOR FLYING!");
}
