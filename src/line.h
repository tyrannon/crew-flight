// Packed endpoints in DE and BC. Callers keep both inside the viewport.
// Normalize to increasing Y. For each major-axis step, accumulate the
// minor distance in E and take the extra step on underflow.
static uint8_t major, leftward;
#define line(x,y,u,v) segment(((uint16_t)(uint8_t)(x)<<8)|(uint8_t)(y),((uint16_t)(uint8_t)(u)<<8)|(uint8_t)(v))
void segment(uint16_t from,uint16_t to) __naked {
    from; to;
    __asm
        ld a,c
        sub e
        jr nc,00801$
        ld h,b
        ld l,c
        ld b,d
        ld c,e
        ld d,h
        ld e,l
        ld a,c
        sub e
00801$:
        ld c,a
        xor a
        ld (#_leftward),a
        ld a,b
        sub d
        jr nc,00802$
        ld (#_leftward),a
        cpl
        inc a
00802$:
        ld b,a
        push bc
        ld a,e
        rrca
        rrca
        rrca
        and #15
        add #0xc8
        ld h,a
        ld a,d
        and #0xf8
        ld l,a
        ld a,e
        and #7
        or l
        add a
        inc a
        ld l,a
        ld a,d
        and #7
        ld b,#128
        jr z,00804$
00803$:
        rrc b
        dec a
        jr nz,00803$
00804$:
        pop de
        ; Pick one of four loops once. C counts inclusive pixels.
        ld a,d
        cp e
        jr c,00810$
        ld (#_major),a
        ld c,a
        inc c
        ld d,e
        srl a
        ld e,a
        ld a,(#_leftward)
        or a
        jr nz,00830$
00820$:
        ld a,(hl)
        or b
        ld (hl),a
        dec c
        ret z
        rrc b
        jr nc,00821$
        ld a,l
        add #16
        ld l,a
00821$:
        ld a,e
        sub d
        ld e,a
        jr nc,00820$
        ld a,(#_major)
        add e
        ld e,a
        inc l
        inc l
        ld a,l
        and #15
        cp #1
        jr nz,00822$
        inc h
        ld a,l
        sub #16
        ld l,a
00822$:
        jr 00820$
00830$:
        ld a,(hl)
        or b
        ld (hl),a
        dec c
        ret z
        rlc b
        jr nc,00831$
        ld a,l
        sub #16
        ld l,a
00831$:
        ld a,e
        sub d
        ld e,a
        jr nc,00830$
        ld a,(#_major)
        add e
        ld e,a
        inc l
        inc l
        ld a,l
        and #15
        cp #1
        jr nz,00832$
        inc h
        ld a,l
        sub #16
        ld l,a
00832$:
        jr 00830$
00810$:
        ld a,e
        ld (#_major),a
        ld c,a
        inc c
        srl a
        ld e,a
        ld a,(#_leftward)
        or a
        jr nz,00850$
00840$:
        ld a,(hl)
        or b
        ld (hl),a
        dec c
        ret z
        inc l
        inc l
        ld a,l
        and #15
        cp #1
        jr nz,00842$
        inc h
        ld a,l
        sub #16
        ld l,a
00842$:
        ld a,e
        sub d
        ld e,a
        jr nc,00840$
        ld a,(#_major)
        add e
        ld e,a
        rrc b
        jr nc,00841$
        ld a,l
        add #16
        ld l,a
00841$:
        jr 00840$
00850$:
        ld a,(hl)
        or b
        ld (hl),a
        dec c
        ret z
        inc l
        inc l
        ld a,l
        and #15
        cp #1
        jr nz,00852$
        inc h
        ld a,l
        sub #16
        ld l,a
00852$:
        ld a,e
        sub d
        ld e,a
        jr nc,00850$
        ld a,(#_major)
        add e
        ld e,a
        rlc b
        jr nc,00851$
        ld a,l
        sub #16
        ld l,a
00851$:
        jr 00850$
    __endasm;
}
