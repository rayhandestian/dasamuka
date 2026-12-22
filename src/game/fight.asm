; ===========================================================================
; The fight
; ===========================================================================

GROUND  equ 128                 ; where feet stand

; a slot in Slots: map offset (2), tile shut, tile open, centre x, centre y,
; sprite tile, sprite attributes

SlotAt:                         ; a = slot; hl = its entry
        ld l, a
        ld h, 0
        add hl, hl
        add hl, hl
        add hl, hl
        push de
        ld de, Slots
        add hl, de
        pop de
        ret

; Draw face a in state b: 0 shut, 1 open, 2 or 3 gone. Keeps bc.
DrawFace:
        push bc
        call SlotAt
        ld a, [wMapPtr]
        add a, [hl]
        ld e, a
        inc hl
        ld a, [wMapPtr + 1]
        adc a, [hl]
        ld d, a
        inc hl
        ld a, b
        cp 2
        jr nc, .gone
        add a, l
        ld l, a
        jr nc, .same
        inc h
.same:
        ld a, [hl]
        jr .tile
.gone:
        ld a, T_GONE
.tile:
        ld hl, hTmp
        ld [hl+], a
        inc a
        ld [hl+], a
        inc a
        ld [hl+], a
        inc a
        ld [hl], a
        ld hl, hTmp
        ld c, 2
        push de
        call Queue
        pop de
        ld a, 32
        add a, e
        ld e, a
        jr nc, .low
        inc d
.low:
        ld hl, hTmp3
        ld c, 2
        call Queue
        pop bc
        ret

; Give the ten faces their own colours. One face to a frame.
FaceColours:
        ld b, 0
.next:
        push bc
        ld a, b
        call SlotAt
        ld a, [wMapPtr]
        add a, [hl]
        ld e, a
        inc hl
        ld a, [wMapPtr + 1]
        adc a, [hl]
        ld d, a
        push de
        ld hl, .ones
        ld c, 2 | $80
        call Queue
        pop de
        ld hl, 32
        add hl, de
        ld d, h
        ld e, l
        ld hl, .ones
        ld c, 2 | $80
        call Queue
        call Frame
        pop bc
        inc b
        ld a, b
        cp 10
        jr nz, .next
        ret
.ones:
        db 1, 1

; Set all ten to state c and draw them.
AllFaces:
        ld b, 0
.next:
        push bc
        ld hl, wFace
        ld a, b
        add a, l
        ld l, a
        ld [hl], c
        ld a, b
        ld b, c
        call DrawFace
        call Frame
        pop bc
        inc b
        ld a, b
        cp 10
        jr nz, .next
        ret

FightScene:
        call ClearMap
        ld hl, $9802
        ld a, l
        ld [wMapPtr], a
        ld a, h
        ld [wMapPtr + 1], a
        ld d, h
        ld e, l
        ld hl, MapHair
        ld b, 10
        ld c, 16
        call DrawMap
        call FaceColours
        ld c, 0
        call AllFaces
        ld hl, wHeads
        ld bc, 192 + 32
        call Clear
        ld hl, wBossT
        ld bc, wOver - wBossT + 1
        call Clear
        ld c, 0                 ; the faces again, for wFace was just cleared
        ld a, 10
        ld [wLeft], a
        ld a, 90
        ld [wOpenT], a
        ld a, 5
        ld [wHearts], a
        ld a, 40
        ld [wHx + 1], a
        ld a, GROUND
        ld [wHy + 1], a
        call DrawHearts
        call DrawClock
        ld hl, SongFight
        call Song
        call FadeIn
.loop:
        call FightFrame
        ldh a, [hNew]
        bit kSTART, a
        call nz, Pause
        ld a, [wOver]
        and a
        jr z, .loop
        dec a
        jr nz, .won
        call Lost
        jr .loop
.won:
        call Silence2           ; but let the last catch be heard
        ld a, 60
        call Frames
        call FadeOut
        jp LogRow

Pause:                          ; the lamp goes down, the orchestra plays on
        ld hl, SfxBlip
        call Sfx
        ld a, 2
        call SetLevel
.wait:
        call Frame
        ldh a, [hNew]
        bit kSTART, a
        jr z, .wait
        ld a, 3
        jp SetLevel

FightFrame:
        call StartOam
        ld a, [wFreeze]
        and a
        jr z, .move
        dec a
        ld [wFreeze], a
        ldh a, [hNew]           ; a leap asked for now is not forgotten
        and %01000011
        jr z, .draw
        ld a, 7
        ld [wHbuf], a
        jr .draw
.move:
        call Sway
        call UpdateFaces
        call UpdateHero
        call UpdateHeads
        call UpdateShots
        call Clock
.draw:
        call UpdatePuffs
        call DrawHero
        call DrawHeads
        call DrawShots
        call DrawPuffs
        call EndOam
        call Glow
        jp Frame

; ---------------------------------------------------------------------------
; Him
; ---------------------------------------------------------------------------

Sway:
        ld a, [wLeft]
        ld hl, SwaySpeed - 1
        add a, l
        ld l, a
        jr nc, .same
        inc h
.same:
        ld c, [hl]
        ld hl, wBossT
        ld a, [hl]
        add a, c
        ld [hl+], a
        ld a, [hl]
        adc a, 0
        ld [hl], a
        ld b, a
        and 63
        ld e, a
        ld d, 0
        ld hl, SwayX
        add hl, de
        ld a, [hl]
        ld [wBossX], a
        cpl
        inc a
        ldh [hScrollX], a
        ld a, b
        add a, a
        add a, b
        and 63
        ld e, a
        ld hl, SwayY
        add hl, de
        ld b, [hl]
        ldh a, [hFrame]         ; with one head left he comes down to your level
        rra
        jr c, .level
        ld a, [wSinkTo]
        ld hl, wSink
        cp [hl]
        jr z, .level
        jr c, .up
        inc [hl]
        jr .level
.up:
        dec [hl]
.level:
        ld a, [wSink]
        add a, b
        add a, 5
        ld [wBossY], a
        cpl
        inc a
        ldh [hScrollY], a
        ret

SwaySpeed:                      ; by faces left, one to ten
        db 190, 170, 150, 132, 120, 108, 96, 86, 76, 66
OpenEvery:
        db 34, 44, 50, 56, 62, 68, 74, 80, 88, 96

FacePos:                        ; a = slot; b = centre y, c = centre x
        push hl
        call SlotAt
        inc hl
        inc hl
        inc hl
        inc hl
        ld a, [wBossX]
        add a, [hl]
        ld c, a
        inc hl
        ld a, [wBossY]
        add a, [hl]
        ld b, a
        pop hl
        ret

UpdateFaces:
        ld hl, wOpenT           ; time to open another?
        dec [hl]
        jr nz, .timers
        ld a, [wLeft]
        ld de, OpenEvery - 1
        add a, e
        ld e, a
        jr nc, .same
        inc d
.same:
        ld a, [de]
        ld [hl], a
        call Random
        and 15
        cp 10
        jr c, .try
        sub a, 10
.try:
        ld c, a
        ld b, 10
.search:
        ld hl, wFace
        ld a, c
        add a, l
        ld l, a
        ld a, [hl]
        and a
        jr z, .open
        inc c
        ld a, c
        cp 10
        jr nz, .wrap
        ld c, 0
.wrap:
        dec b
        jr nz, .search
        jr .timers
.open:
        ld [hl], 1
        ld a, 10
        add a, l
        ld l, a
        ld [hl], 144
        ld a, c
        ld b, 1
        call DrawFace
        ld hl, SfxWake
        call SoftSfx

.timers:
        ld c, 0
.each:
        ld hl, wFace
        ld a, c
        add a, l
        ld l, a
        ld a, [hl]
        dec a
        jr nz, .next
        ld a, 10
        add a, l
        ld l, a
        dec [hl]
        jr z, .shut
        ld a, [hl]
        cp 62
        jr nz, .next
        push bc
        ld a, c
        call Spit
        pop bc
        jr .next
.shut:
        ld hl, wFace
        ld a, c
        add a, l
        ld l, a
        ld [hl], 0
        ld a, c
        ld b, 0
        call DrawFace
.next:
        inc c
        ld a, c
        cp 10
        jr nz, .each
        ret

; Face a lets fly. What, depends on the row it sits in.
Spit:
        ldh [hSlot], a
        call FacePos
        ld a, b
        add a, 6
        ld b, a
        ld hl, SfxSpit
        push bc
        call SoftSfx
        pop bc
        ldh a, [hSlot]
        cp 6
        jr nc, .fire
        cp 4
        jr z, .fan
        cp 3
        jr nc, .rock
        cp 1
        jr nc, .wisp
        ld de, $ff60            ; the top one: a rain of five
        call .drop
        ld de, $ffb0
        call .drop
        ld de, 0
        call .drop
        ld de, $0050
        call .drop
        ld de, $00a0
        jr .drop
.fan:
        ld de, $ff80
        call .drop
        ld de, 0
        call .drop
        ld de, $0080
.drop:                          ; fire at (c, b) with sideways speed de
        push bc
        ld a, 1
        call NewShot
        jr c, .full
        ld [hl], e              ; vx
        inc hl
        ld [hl], d
        inc hl
        inc hl
        inc hl
        ld [hl], $40            ; vy
        inc hl
        ld [hl], 1
.full:
        pop bc
        ret
.fire:                          ; one, aimed
        call Aim
        jr .drop
.rock:
        call Aim
        push bc
        ld a, 2
        call NewShot
        jr c, .full
        ld [hl], e
        inc hl
        ld [hl], d
        inc hl
        inc hl
        inc hl
        ld [hl], $80
        inc hl
        ld [hl], $fe
        jr .full
.wisp:
        push bc
        ld a, 3
        call NewShot
        jr c, .full
        xor a
        ld [hl+], a
        ld [hl+], a
        inc hl
        inc hl
        ld [hl], $60
        inc hl
        ld [hl], a
        jr .full

Aim:                            ; de = (hero x - c) * 3: gets there in some 80 frames
        ld a, [wHx + 1]
        sub a, c
        ld e, a
        ld d, 0
        jr nc, .right
        dec d
.right:
        ld h, d
        ld l, e
        add hl, hl
        add hl, de
        ld d, h
        ld e, l
        ret

; New shot of type a at (c, b); hl = its vx; carry if there is no room.
NewShot:
        push de
        ld e, a
        ld hl, wShots
        ld d, 8
.look:
        ld a, [hl]
        and a
        jr z, .here
        ld a, l
        add a, 16
        ld l, a
        dec d
        jr nz, .look
        pop de
        scf
        ret
.here:
        ld a, e
        ld [hl+], a
        ld [hl], 220
        inc hl
        ld [hl], 0
        inc hl
        ld [hl], c
        inc hl
        push hl
        inc hl
        inc hl
        ld [hl], 0
        inc hl
        ld [hl], b
        pop hl
        pop de
        and a
        ret

; ---------------------------------------------------------------------------
; Hanoman
; ---------------------------------------------------------------------------

Approach:                       ; move signed a towards signed b by c
        cp b
        ret z
        xor $80
        ld d, a
        ld a, b
        xor $80
        ld e, a
        ld a, d
        cp e
        jr c, .up
        sub a, c
        jr c, .there
        cp e
        jr c, .there
        xor $80
        ret
.up:
        add a, c
        jr c, .there
        cp e
        jr nc, .there
        xor $80
        ret
.there:
        ld a, b
        ret

UpdateHero:
        ld hl, wHhurt
        ld a, [hl]
        and a
        jr z, .well
        dec [hl]
.well:
        ld hl, wHhold
        ld a, [hl]
        and a
        jr z, .free
        dec [hl]
.free:
        ; left and right
        ldh a, [hKeys]
        ld b, 0
        bit kRIGHT, a
        jr z, .notright
        ld b, 52
        xor a
        ld [wHdir], a
        jr .steer
.notright:
        bit kLEFT, a
        jr z, .steer
        ld b, -52
        ld a, $20
        ld [wHdir], a
.steer:
        ld c, 6
        ld a, [wHair]
        and a
        jr z, .grip
        ld c, 4
.grip:
        ld a, [wHvx]
        call Approach
        ld [wHvx], a
        ld e, a                 ; 1/32 pixel to 1/256
        ld d, 0
        bit 7, a
        jr z, .plus
        dec d
.plus:
        sla e
        rl d
        sla e
        rl d
        sla e
        rl d
        ld hl, wHx
        ld a, [hl]
        add a, e
        ld [hl+], a
        ld a, [hl]
        adc a, d
        cp 12
        jr nc, .notwall
        ld a, 12
.notwall:
        cp 149
        jr c, .inside
        ld a, 148
.inside:
        ld [hl], a

        ; leap: remembered for a few frames, so that landing on time is easy
        ldh a, [hNew]
        and %01000011
        jr z, .noleap
        ld a, 7
        ld [wHbuf], a
.noleap:
        ld hl, wHbuf
        ld a, [hl]
        and a
        jr z, .fly
        dec [hl]
        ld a, [wHair]
        and a
        jr nz, .fly
        ld [hl], a
        inc a
        ld [wHair], a
        ld a, $80
        ld [wHvy], a
        ld a, $fb
        ld [wHvy + 1], a
        ld hl, SfxLeap
        call Sfx
.fly:
        ld a, [wHair]
        and a
        jp z, .ground
        ld de, $0028            ; falling
        ld a, [wHvy + 1]
        bit 7, a
        jr z, .pull
        ld e, $1e               ; rising
        ldh a, [hKeys]
        and %01000011
        jr nz, .pull
        ld e, $58               ; button let go
.pull:
        ld hl, wHvy
        ld a, [hl]
        add a, e
        ld [hl+], a
        ld a, [hl]
        adc a, d
        ld [hl], a
        bit 7, a
        jr nz, .rise
        cp 3
        jr c, .rise
        ld a, 3                 ; no faster than this
        ld [hl-], a
        ld [hl], 0
.rise:
        ld hl, wHvy
        ld a, [hl+]
        ld e, a
        ld d, [hl]
        ld hl, wHy
        ld a, [hl]
        add a, e
        ld [hl+], a
        ld a, [hl]
        adc a, d
        ld [hl], a
        cp 26
        jr nc, .below
        ld [hl], 26             ; the top of the screen
        xor a
        ld [wHvy], a
        ld [wHvy + 1], a
.below:
        cp GROUND
        jr c, .ground
        ld [hl], GROUND
        xor a
        ld [wHair], a
        ld [wHvy], a
        ld [wHvy + 1], a
.ground:
        ld hl, wHrun
        inc [hl]

        ; what has he run into?
        ld c, 0
.face:
        ld hl, wFace
        ld a, c
        add a, l
        ld l, a
        ld a, [hl]
        cp 2
        jr nc, .nextface
        push bc
        push af
        ld a, c
        call FacePos
        ld a, [wHx + 1]
        sub a, c
        jr nc, .dx
        cpl
        inc a
.dx:
        cp 13
        jr nc, .miss
        ld a, [wHy + 1]
        sub a, 12
        sub a, b
        ld d, a                 ; d < 0: he is above it
        jr nc, .dy
        cpl
        inc a
.dy:
        cp 17
        jr nc, .miss
        pop af
        pop bc
        and a
        jr z, .shut
        ld a, c
        push bc
        call Sever
        pop bc
        jr .nextface
.miss:
        pop af
        pop bc
        jr .nextface
.shut:
        ld a, [wHair]
        and a
        jr z, .nextface
        ld a, [wHvy + 1]
        bit 7, a
        jr nz, .bump
        bit 7, d                ; coming down on top of a sleeping head: bounce
        jr z, .nextface
        ld a, $40
        ld [wHvy], a
        ld a, $fd
        ld [wHvy + 1], a
        jr .tok
.bump:
        ld a, $40
        ld [wHvy], a
        xor a
        ld [wHvy + 1], a
.tok:
        push bc
        ld hl, SfxTok
        call Sfx
        pop bc
.nextface:
        inc c
        ld a, c
        cp 10
        jr nz, .face
        ret

; Off comes face a.
Sever:
        ldh [hSlot], a
        ld hl, wHeads
        ld d, 4
.look:
        ld a, [hl]
        and a
        jr z, .here
        ld a, l
        add a, 16
        ld l, a
        dec d
        jr nz, .look
        ret                     ; four in the air already: this one stays on
.here:
        push hl
        ld hl, wFace
        ldh a, [hSlot]
        add a, l
        ld l, a
        ld [hl], 2
        ldh a, [hSlot]
        ld b, 2
        call DrawFace
        ldh a, [hSlot]
        call FacePos
        pop hl
        ld a, 1
        ld [hl+], a
        xor a
        ld [hl+], a
        ld [hl+], a
        ld a, c
        ld [hl+], a
        call Random             ; sideways, away from him
        and $3f
        add a, $50
        ld e, a
        ld d, 0
        ld a, [wHx + 1]
        cp c
        jr c, .right
        ld a, e
        cpl
        inc a
        ld e, a
        dec d
.right:
        ld a, e
        ld [hl+], a
        ld a, d
        ld [hl+], a
        xor a
        ld [hl+], a
        ld a, b
        ld [hl+], a
        xor a                   ; up first
        ld [hl+], a
        ld a, $fe
        ld [hl+], a
        ldh a, [hSlot]
        ld [hl], a
        call Burst
        ld a, 5
        ld [wFreeze], a
        ld a, 10
        ldh [hShake], a
        ld a, $c0               ; and he keeps some of his height
        ld [wHvy], a
        ld a, $fe
        ld [wHvy + 1], a
        ld a, 1
        ld [wHair], a
        ld b, $c2
        ld c, $52
        ld d, 16
        call Noise
        ld hl, SfxSever
        jp Sfx

Hurt:
        ld a, [wOver]           ; won is won
        and a
        ret nz
        ld a, [wHhurt]
        and a
        ret nz
        ld a, 90
        ld [wHhurt], a
        ld hl, wHearts
        dec [hl]
        jr nz, .alive
        ld a, 1
        ld [wOver], a
.alive:
        xor a
        ld [wHvy], a
        ld a, $fe
        ld [wHvy + 1], a
        ld a, 1
        ld [wHair], a
        ld a, 6
        ld [wFreeze], a
        ld a, 8
        ldh [hShake], a
        ld hl, SfxHurt
        call Sfx
        jp DrawHearts

; ---------------------------------------------------------------------------
; Heads in the air
; ---------------------------------------------------------------------------

Move:                           ; hl -> position, speed (8.8); hl moves past both
        ld d, h
        ld e, l
        inc hl
        inc hl
        ld a, [de]
        add a, [hl]
        ld [de], a
        inc de
        inc hl
        ld a, [de]
        adc a, [hl]
        ld [de], a
        inc hl
        ret

UpdateHeads:
        ld hl, wHeads
        ld b, 4
.next:
        push bc
        push hl
        ld a, [hl+]
        dec a
        jr z, .fall
        dec a
        jp z, .home
.done:
        pop hl
        pop bc
        ld a, l
        add a, 16
        ld l, a
        dec b
        jr nz, .next
        ret
.fall:
        inc [hl]                ; age
        inc hl
        push hl
        call Move
        ld a, 6                 ; gravity: add to vy
        add a, l
        ld l, a
        dec hl
        dec hl
        dec hl
        dec hl                  ; hl -> vy
        ld a, [hl]
        add a, 13
        ld [hl+], a
        ld a, [hl]
        adc a, 0
        ld [hl], a
        cp 1                    ; no faster than 1.25
        jr nz, .slow
        dec hl
        ld a, [hl]
        cp $50
        jr c, .slow
        ld [hl], $50
.slow:
        pop hl
        push hl
        ld a, 4
        add a, l
        ld l, a
        call Move
        pop hl                  ; hl -> x
        inc hl
        ld a, [hl]
        cp 9
        jr c, .wall
        cp 152
        jr c, .open
.wall:
        cp 80                   ; push it back into the picture and turn it round
        ld a, 9
        jr c, .left
        ld a, 151
.left:
        ld [hl+], a
        ld a, [hl]
        cpl
        add a, 1
        ld [hl+], a
        ld a, [hl]
        cpl
        adc a, 0
        ld [hl-], a
        dec hl
.open:
        ld c, [hl]              ; c = x
        ld a, 4
        add a, l
        ld l, a
        ld b, [hl]              ; b = y
        ld a, [wHx + 1]         ; caught?
        sub a, c
        jr nc, .dx
        cpl
        inc a
.dx:
        cp 15
        jr nc, .not
        ld a, [wHy + 1]
        sub a, 12
        sub a, b
        jr nc, .dy
        cpl
        inc a
.dy:
        cp 18
        jr nc, .not
        pop hl
        push hl
        inc hl
        ld a, [hl]              ; not in the instant it came off
        cp 14
        jr c, .not
        dec hl
        call Catch
        jp .done
.not:
        ld a, b
        cp GROUND - 8
        jp c, .done
        cp 200                  ; over the top of the picture: it will be back
        jp nc, .done
        pop hl                  ; it has touched the earth
        push hl
        ld [hl], 2
        call Dust
        ld a, 14
        ldh [hShake], a
        ld b, $f3
        ld c, $64
        ld d, 24
        call Noise
        ld hl, SfxLost
        call Sfx
        jp .done
.home:                          ; back to where it belongs
        pop hl
        push hl
        ld a, 10
        add a, l
        ld l, a
        ld a, [hl]
        ldh [hSlot], a
        call FacePos
        ld a, l
        sub a, 7
        ld l, a                 ; hl -> x
        ld a, [hl]
        call .step
        ld [hl], a
        ld d, a
        ld a, 4
        add a, l
        ld l, a
        ld e, c
        ld c, b
        ld a, [hl]
        call .step
        ld [hl], a
        cp b
        jp nz, .done
        ld a, d
        cp e
        jp nz, .done
        pop hl
        push hl
        ld [hl], 0
        ldh a, [hSlot]
        ld hl, wFace
        add a, l
        ld l, a
        ld [hl], 0
        ldh a, [hSlot]
        ld b, 0
        call DrawFace
        jp .done
.step:                          ; a towards c by up to three
        cp c
        ret z
        jr c, .more
        sub a, 3
        jr c, .at
        cp c
        ret nc
.at:
        ld a, c
        ret
.more:
        add a, 3
        cp c
        ret c
        ld a, c
        ret

Catch:                          ; hl -> head
        ld a, 24
        ld [wHhold], a
        ld a, 8
        ld [wFreeze], a
        push hl
        ld a, 3
        add a, l
        ld l, a
        ld c, [hl]
        ld a, 4
        add a, l
        ld l, a
        ld b, [hl]
        call Burst
        pop hl
        ld a, [wLeft]
        dec a
        jr z, .last
        ld [wLeft], a
        ld [hl], 0
        ld a, 10
        add a, l
        ld l, a
        ld a, [hl]
        ld hl, wFace
        add a, l
        ld l, a
        ld [hl], 3
        ld a, [wLeft]
        dec a
        jr nz, .tune
        ld hl, SongLast         ; one left
        call Song
        ld hl, wFace            ; which?
        ld c, 0
.find:
        ld a, [hl+]
        cp 3
        jr nz, .found
        inc c
        jr .find
.found:
        ld a, c
        call SlotAt
        ld a, 5
        add a, l
        ld l, a
        jr nc, .page
        inc h
.page:
        ld a, 66                ; bring its centre down to there
        sub a, [hl]
        ld [wSinkTo], a
        ld a, 30
        ld [wOpenT], a
.tune:
        ld a, [wHearts]         ; a head is worth a heart
        cp 5
        jr nc, .whole
        inc a
        ld [wHearts], a
        call DrawHearts
.whole:
        ld hl, SfxCatch
        jp Sfx
.last:                          ; the tenth will not be held
        ld [hl], 2
        ld a, 20
        ldh [hShake], a
        ld hl, wLast
        inc [hl]
        ld a, [hl]
        cp 3
        jr c, .again
        ld a, 2
        ld [wOver], a
.again:
        ld b, $f2
        ld c, $43
        ld d, 20
        call Noise
        ld hl, SfxCatch
        jp Sfx

; ---------------------------------------------------------------------------
; Fire, stones, wisps
; ---------------------------------------------------------------------------

UpdateShots:
        ld hl, wShots
        ld b, 8
.next:
        push bc
        push hl
        ld a, [hl+]
        and a
        jr z, .done
        dec [hl]                ; age
        jr z, .free
        inc hl
        cp 4
        jp z, .touch4
        push af
        push hl
        call Move               ; x
        call Move               ; y
        pop hl
        pop af
        cp 2
        jr z, .rock
        cp 3
        jr z, .wisp
.edges:
        inc hl                  ; hl -> x
        ld a, [hl]
        cp 158
        jr nc, .free
        ld c, a
        ld a, 4
        add a, l
        ld l, a
        ld a, [hl]              ; y
        cp 124
        jr nc, .land
        ld b, a
        jr .touch
.done:
        pop hl
        pop bc
        ld a, l
        add a, 16
        ld l, a
        dec b
        jr nz, .next
        ret
.free:
        pop hl
        push hl
        ld [hl], 0
        jr .done
.land:
        ld [hl], 124
        pop hl
        push hl
        ld a, [hl]
        dec a
        jr nz, .shatter
        ld [hl], 4              ; fire burns on for a while
        inc hl
        ld [hl], 46
        jr .done
.shatter:
        ld [hl], 0
        call Dust
        jr .done
.rock:
        push hl
        ld a, 6
        add a, l
        ld l, a
        ld a, [hl]
        add a, 15
        ld [hl+], a
        ld a, [hl]
        adc a, 0
        ld [hl], a
        pop hl
        jr .edges
.wisp:                          ; drifts after him, and hovers at knee height
        push hl
        inc hl
        ld a, [wHx + 1]
        cp [hl]
        inc hl
        ld de, 3
        jr nc, .chase
        ld de, -3
.chase:
        ld a, [hl]
        add a, e
        ld [hl+], a
        ld a, [hl]
        adc a, d
        ld [hl-], a
        cp 1                    ; within a pixel a frame
        jr nz, .notfast
        ld [hl], 0
.notfast:
        cp $fe
        jr nz, .notback
        ld [hl], $ff
        inc hl
        ld [hl], $fe
        dec hl
.notback:
        inc hl
        inc hl
        inc hl
        ld a, [hl]
        cp 112
        jr c, .above
        ld [hl], 112
.above:
        pop hl
        jr .edges
.touch4:
        inc hl
        ld c, [hl]
        ld a, 4
        add a, l
        ld l, a
        ld b, [hl]
.touch:                         ; b = y, c = x
        ld a, [wHx + 1]
        sub a, c
        jr nc, .dx
        cpl
        inc a
.dx:
        cp 8
        jr nc, .done
        ld a, [wHy + 1]
        sub a, b
        jp c, .done             ; under his feet
        cp 21
        jp nc, .done            ; over his head
        ld a, [wHhurt]
        and a
        jp nz, .done
        pop hl
        push hl
        ld a, [hl]
        cp 4
        jr z, .burn
        ld [hl], 0
.burn:
        call Hurt
        jp .done

; ---------------------------------------------------------------------------
; Puffs and sparks: timer, x, y, kind
; ---------------------------------------------------------------------------

NewPuff:                        ; at (c, b), kind e
        ld hl, wPuffs
        ld d, 8
.look:
        ld a, [hl]
        and a
        jr z, .here
        ld a, l
        add a, 4
        ld l, a
        dec d
        jr nz, .look
        ret
.here:
        ld a, 16
        ld [hl+], a
        ld a, c
        ld [hl+], a
        ld a, b
        ld [hl+], a
        ld [hl], e
        ret

Burst:                          ; four sparks round (c, b)
        ld e, 1
        ld a, b
        sub a, 10
        ld b, a
        call NewPuff
        ld a, b
        add a, 18
        ld b, a
        call NewPuff
        ld a, b
        sub a, 9
        ld b, a
        ld a, c
        sub a, 10
        ld c, a
        call NewPuff
        ld a, c
        add a, 20
        ld c, a
        jr NewPuff

Dust:                           ; hl -> head or shot
        ld a, 3
        add a, l
        ld l, a
        ld c, [hl]
        ld b, 124
        ld e, 0
        ld a, c
        sub a, 6
        ld c, a
        call NewPuff
        ld a, c
        add a, 12
        ld c, a
        jr NewPuff

UpdatePuffs:
        ld hl, wPuffs
        ld b, 8
.next:
        ld a, [hl]
        and a
        jr z, .skip
        dec [hl]
.skip:
        ld a, l
        add a, 4
        ld l, a
        dec b
        jr nz, .next
        ret

; ---------------------------------------------------------------------------
; Drawing
; ---------------------------------------------------------------------------

DrawHero:
        ld a, [wHhurt]          ; blinks while he cannot be hurt again
        and 4
        jr z, .show
        ld a, [wFreeze]
        and a
        ret z
.show:
        ld a, [wHhurt]
        cp 74
        ld d, O_HURT
        jr nc, .pick
        ld a, [wHhold]
        and a
        ld d, O_HOLD
        jr nz, .pick
        ld a, [wHair]
        and a
        jr z, .walk
        ld a, [wHvy + 1]
        bit 7, a
        ld d, O_LEAP
        jr nz, .pick
        ld d, O_FALL
        jr .pick
.walk:
        ld d, O_STAND
        ld a, [wHvx]
        and a
        jr z, .pick
        ld d, O_RUN1
        ld a, [wHrun]
        bit 3, a
        jr z, .pick
        ld d, O_RUN2
.pick:
        ld a, [wHy + 1]
        sub a, 24
        ld b, a
        ld a, [wHx + 1]
        sub a, 12
        ld c, a
        ld a, [wHdir]
        ld e, a

Sprite3:                        ; 24 by 24: tiles d to d+8
        bit 5, e
        jr nz, .flip
        ld h, 3
.row:
        ld l, 3
.col:
        push hl
        call Sprite
        pop hl
        inc d
        ld a, c
        add a, 8
        ld c, a
        dec l
        jr nz, .col
        ld a, c
        sub a, 24
        ld c, a
        ld a, b
        add a, 8
        ld b, a
        dec h
        jr nz, .row
        ret
.flip:
        ld a, c
        add a, 16
        ld c, a
        ld h, 3
.frow:
        ld l, 3
.fcol:
        push hl
        call Sprite
        pop hl
        inc d
        ld a, c
        sub a, 8
        ld c, a
        dec l
        jr nz, .fcol
        ld a, c
        add a, 24
        ld c, a
        ld a, b
        add a, 8
        ld b, a
        dec h
        jr nz, .frow
        ret

DrawHeads:
        ld hl, wHeads
        ld a, 4
.next:
        push af
        push hl
        ld a, [hl+]
        and a
        jr z, .none
        ld d, a
        ld a, [hl+]             ; age
        ld e, a
        inc hl
        ld a, [hl]
        sub a, 8
        ld c, a
        ld a, 4
        add a, l
        ld l, a
        ld a, [hl+]
        sub a, 8
        ld b, a
        inc hl
        inc hl
        dec d
        jr nz, .ghost
        ld a, [hl]              ; slot
        push de
        call SlotAt
        pop de
        ld a, 6
        add a, l
        ld l, a
        jr nc, .same
        inc h
.same:
        ld a, [hl+]
        ld d, a
        ld a, e                 ; it tumbles
        ld e, [hl]
        bit 4, a
        jr z, .draw
        ld a, e
        xor $20
        ld e, a
        jr .draw
.ghost:
        ld d, O_GHOST
        ld e, 0
.draw:
        call Sprite2
.none:
        pop hl
        ld a, l
        add a, 16
        ld l, a
        pop af
        dec a
        jr nz, .next
        ret

DrawShots:
        ld hl, wShots
        ld a, 8
.next:
        push af
        push hl
        ld a, [hl+]
        and a
        jr z, .none
        dec a
        add a, a                ; two frames each
        ld d, a
        ld a, [hl+]
        and 4
        jr z, .first
        inc d
.first:
        inc hl
        ld a, [hl]
        sub a, 4
        ld c, a
        ld a, 4
        add a, l
        ld l, a
        ld a, [hl]
        sub a, 4
        ld b, a
        ld a, d
        add a, O_FIRE
        ld d, a
        ld e, $12
        call Sprite
.none:
        pop hl
        ld a, l
        add a, 16
        ld l, a
        pop af
        dec a
        jr nz, .next
        ret

DrawPuffs:
        ld hl, wPuffs
        ld a, 8
.next:
        push af
        push hl
        ld a, [hl+]
        and a
        jr z, .none
        ld d, a
        ld a, [hl+]
        sub a, 4
        ld c, a
        ld a, [hl+]
        sub a, 4
        ld b, a
        ld a, [hl]
        and a
        jr nz, .spark
        ld a, d
        ld d, O_PUFF
        cp 8
        jr nc, .draw
        inc d
        jr .draw
.spark:
        ld d, O_SPARK
.draw:
        ld e, 3
        call Sprite
.none:
        pop hl
        ld a, l
        add a, 4
        ld l, a
        pop af
        dec a
        jr nz, .next
        ret

; ---------------------------------------------------------------------------
; Hearts and clock, on the trunk
; ---------------------------------------------------------------------------

DrawHearts:
        ld a, [wHearts]
        ld b, a
        ld c, 5
        ld de, $9c21
.next:
        ld a, b
        and a
        ld a, T_HEART + 1
        jr z, .gone
        dec b
        ld a, T_HEART
.gone:
        push bc
        call QueueByte
        pop bc
        inc de
        dec c
        jr nz, .next
        ret

Clock:
        ld hl, wFrames
        inc [hl]
        ld a, [hl]
        cp 60
        ret nz
        ld [hl], 0
        ld hl, wSecs
        inc [hl]
        ld a, [hl]
        cp 60
        jr nz, DrawClock
        ld [hl], 0
        ld hl, wMins
        ld a, [hl]
        cp 99
        jr nz, .minute
        ld a, 59                ; 99:59 and no further
        ld [wSecs], a
        jr DrawClock
.minute:
        inc [hl]
DrawClock:
        ld de, $9c2e
        ld a, [wMins]
        call .two
        ld a, T_INK + 10
        call QueueByte
        inc de
        ld a, [wSecs]
.two:
        ld b, T_INK
.tens:
        cp 10
        jr c, .ones
        sub a, 10
        inc b
        jr .tens
.ones:
        push af
        ld a, b
        call QueueByte
        inc de
        pop af
        add a, T_INK
        call QueueByte
        inc de
        ret

; ---------------------------------------------------------------------------
; Out of hearts
; ---------------------------------------------------------------------------

Lost:
        ld a, [wFalls]
        inc a
        cp 100
        jr z, .many
        ld [wFalls], a
.many:
        ld b, 40                ; let him fall
.fall:
        push bc
        call StartOam
        call DrawHero
        call DrawHeads
        call DrawPuffs
        call UpdatePuffs
        call EndOam
        call Frame
        pop bc
        dec b
        jr nz, .fall
        ld c, 0                 ; heads in the air go home, eyes shut
.home:
        push bc
        ld hl, wFace
        ld a, c
        add a, l
        ld l, a
        ld a, [hl]
        cp 3
        jr z, .taken
        ld [hl], 0
        ld a, c
        ld b, 1                 ; laughing, for now
        call DrawFace
        call Frame
.taken:
        pop bc
        inc c
        ld a, c
        cp 10
        jr nz, .home
        ld hl, wHeads
        ld bc, 192 + 32
        call Clear
        xor a
        ld [wBossT + 1], a
        ld [wSink], a           ; up again, or his words are behind the trunk
        call Sway
        call StartOam
        call EndOam
        ld hl, SfxLost
        call Sfx
        ld hl, TextLost
        call Page
        ld de, $9960            ; wipe the words
        ld b, 3
.wipe:
        push bc
        push de
        ld hl, Blank
        ld c, 20
        call Queue
        call Frame
        pop de
        ld a, e
        add a, 32
        ld e, a
        pop bc
        dec b
        jr nz, .wipe
        ld c, 0
.close:
        push bc
        ld hl, wFace
        ld a, c
        add a, l
        ld l, a
        ld a, [hl]
        and a
        jr nz, .skip
        ld a, c
        ld b, 0
        call DrawFace
        call Frame
.skip:
        pop bc
        inc c
        ld a, c
        cp 10
        jr nz, .close
        xor a
        ld [wOver], a
        ld [wHair], a
        ld [wHvx], a
        ld [wHbuf], a
        ld a, 5
        ld [wHearts], a
        ld a, 60
        ld [wHhurt], a
        ld [wOpenT], a
        ld a, GROUND
        ld [wHy + 1], a
        jp DrawHearts
