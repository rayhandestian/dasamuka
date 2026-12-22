; ===========================================================================
; Sound. Channel 1 is the saron, channel 2 the bonang, channel 3 the gongs,
; channel 4 the drum. Effects borrow channel 1 and 4 for a moment.
; ===========================================================================

SoundInit:
        ld a, $80
        ldh [rNR52], a
        ld a, $77
        ldh [rNR50], a
        ld a, %11011110         ; saron a little left, bonang a little right
        ldh [rNR51], a
        xor a
        ldh [rNR30], a
        ld hl, GongWave
        ld de, $ff30
        ld bc, 16
        call Copy
        ld a, $80
        ldh [rNR30], a
        ret

; Play the song at hl from the beginning.
Song:
        di
        ld a, [hl+]
        ld [wSongSpeed], a
        ld a, 1
        ld [wSongT], a
        ld a, l
        ld [wSong], a
        ld [wSongTop], a
        ld a, h
        ld [wSong + 1], a
        ld [wSongTop + 1], a
        ei
        ret

Silence:
        di
        xor a
        ld [wSong + 1], a
        ld [wGongVol], a
        ldh [rNR12], a
        ldh [rNR22], a
        ldh [rNR32], a
        ldh [rNR42], a
        ei
        ret

; Start the effect at hl, unless there is one already.
SoftSfx:
        ld a, [wSfxT]
        and a
        ret nz
; Start the effect at hl.
Sfx:
        di
        ld a, l
        ld [wSfx], a
        ld a, h
        ld [wSfx + 1], a
        ld a, 1
        ld [wSfxT], a
        ei
        ret

; Noise: b = envelope, c = pitch, d = frames for which the drum stays out of it.
Noise:
        ld a, d
        ld [wNoiseT], a
        xor a
        ldh [rNR41], a
        ld a, b
        ldh [rNR42], a
        ld a, c
        ldh [rNR43], a
        ld a, $80
        ldh [rNR44], a
        ret

SoundTick:
        ld a, [wSfxT]           ; effect on channel 1
        and a
        jr z, .gong
        dec a
        ld [wSfxT], a
        jr nz, .gong
        ld a, [wSfx]
        ld l, a
        ld a, [wSfx + 1]
        ld h, a
        ld a, [hl+]
        ld [wSfxT], a
        and a
        jr z, .gong
        ld a, [hl+]
        ldh [rNR10], a
        ld a, [hl+]
        ldh [rNR11], a
        ld a, [hl+]
        ldh [rNR12], a
        ld a, [hl+]
        ldh [rNR13], a
        ld a, [hl+]
        ldh [rNR14], a
        ld a, %11011111         ; an effect comes from the middle
        ldh [rNR51], a
        ld a, l
        ld [wSfx], a
        ld a, h
        ld [wSfx + 1], a

.gong:                          ; the wave channel has no envelope: fade it by hand
        ld a, [wNoiseT]
        and a
        jr z, .fade
        dec a
        ld [wNoiseT], a
.fade:
        ld a, [wGongVol]
        and a
        jr z, .song
        ld a, [wGongT]
        dec a
        ld [wGongT], a
        jr nz, .song
        ld a, [wGongVol]        ; counts 1, 2, 3 for full, half, quarter
        inc a
        cp 4
        jr c, .quieter
        xor a
        ld [wGongVol], a
        ldh [rNR32], a
        jr .song
.quieter:
        ld [wGongVol], a
        swap a
        add a, a
        ldh [rNR32], a
        ld a, [wGongSlow]
        ld [wGongT], a

.song:
        ld a, [wSong + 1]
        and a
        ret z
        ld hl, wSongT
        dec [hl]
        ret nz
        ld a, [wSongSpeed]
        ld [hl], a
        ld a, [wSong]
        ld l, a
        ld a, [wSong + 1]
        ld h, a
        ld a, [hl]
        cp $ff
        jr nz, .row
        ld a, [wSongTop]
        ld l, a
        ld a, [wSongTop + 1]
        ld h, a
.row:
        ld a, [hl+]
        ld b, a
        ld a, [hl+]
        ld c, a
        ld a, [hl+]
        ld d, a
        ld a, l
        ld [wSong], a
        ld a, h
        ld [wSong + 1], a

        ld a, b                 ; saron
        and $1f
        jr z, .bonang
        ld e, a
        ld a, [wSfxT]
        and a
        jr nz, .bonang
        ld a, %11011110         ; and the saron from the left again
        ldh [rNR51], a
        ld a, e
        call Pitch
        xor a
        ldh [rNR10], a
        ld a, $80
        ldh [rNR11], a
        ld a, $a3
        ldh [rNR12], a
        ld a, l
        ldh [rNR13], a
        ld a, h
        or $80
        ldh [rNR14], a
.bonang:
        ld a, c
        and a
        jr z, .low
        call Pitch
        ld a, $40
        ldh [rNR21], a
        ld a, $72
        ldh [rNR22], a
        ld a, l
        ldh [rNR23], a
        ld a, h
        or $80
        ldh [rNR24], a
.low:
        ld a, d
        and a
        jr z, .drum
        cp 31
        jr z, .big
        ld hl, GongNotes - 2
        add a, a
        ld e, a
        ld d, 0
        add hl, de
        ld a, [hl+]
        ld h, [hl]
        ld l, a
        ld a, 9
        jr .strike
.big:
        ld hl, GONG_PITCH
        ld a, 42
.strike:
        ld [wGongSlow], a
        ld [wGongT], a
        ld a, 1
        ld [wGongVol], a
        xor a
        ldh [rNR30], a
        ld a, $80
        ldh [rNR30], a
        ld a, $20
        ldh [rNR32], a
        ld a, l
        ldh [rNR33], a
        ld a, h
        or $80
        ldh [rNR34], a
.drum:
        ld a, b
        and $60
        ret z
        ld e, a
        ld a, [wNoiseT]
        and a
        ret nz
        ld a, e
        swap a
        rrca
        and 3
        dec a
        add a, a
        ld e, a
        ld d, 0
        ld hl, Drums
        add hl, de
        ld a, [hl+]
        ldh [rNR42], a
        ld a, [hl]
        ldh [rNR43], a
        ld a, $80
        ldh [rNR44], a
        ret

Pitch:                          ; note a to register hl; keeps bc and d
        push de
        ld hl, Notes - 2
        add a, a
        ld e, a
        ld d, 0
        add hl, de
        ld a, [hl+]
        ld h, [hl]
        ld l, a
        pop de
        ret

Drums:
        db $a2, $64,  $71, $33,  $31, $12

; frames, then the five registers of channel 1
SfxLeap:
        db 12, $15, $80, $73, $80, $85, 0
SfxTok:
        db 5, $00, $00, $61, $00, $84, 0
SfxSever:
        db 4, $00, $c0, $f1, $80, $87,  14, $1c, $80, $e2, $00, $87, 0
SfxCatch:
        db 4, $00, $80, $c1, low(NOTE_A), high(NOTE_A) | $80
        db 4, $00, $80, $c1, low(NOTE_B), high(NOTE_B) | $80
        db 4, $00, $80, $c1, low(NOTE_C), high(NOTE_C) | $80
        db 16, $00, $80, $c3, low(NOTE_D), high(NOTE_D) | $80, 0
SfxLost:
        db 30, $3b, $40, $c4, $00, $86, 0
SfxHurt:
        db 6, $00, $40, $f1, $00, $83,  18, $2a, $40, $f3, $80, $82, 0
SfxWake:
        db 10, $24, $00, $52, $00, $83, 0
SfxSpit:
        db 8, $1a, $40, $82, $80, $86, 0
SfxBlip:
        db 3, $00, $80, $81, low(NOTE_C), high(NOTE_C) | $80, 0
SfxNo:
        db 8, $00, $40, $91, $80, $82,  14, $00, $40, $92, $00, $82, 0
SfxWord:
        db 9, $00, $80, $c3, low(NOTE_B), high(NOTE_B) | $80
        db 9, $00, $80, $c3, low(NOTE_C), high(NOTE_C) | $80
        db 9, $00, $80, $c3, low(NOTE_A), high(NOTE_A) | $80
        db 40, $00, $80, $c5, low(NOTE_D), high(NOTE_D) | $80, 0
