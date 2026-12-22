; ===========================================================================
; DASAMUKA for the Game Boy. 32 KB, no mapper, better in colour.
;
; Everything below $0a00 belongs to the other faces of the file, apart from
; the three jumps that the console needs: $40, $48 and $100.
; ===========================================================================

rP1     equ $ff00
rNR10   equ $ff10
rNR11   equ $ff11
rNR12   equ $ff12
rNR13   equ $ff13
rNR14   equ $ff14
rNR21   equ $ff16
rNR22   equ $ff17
rNR23   equ $ff18
rNR24   equ $ff19
rNR30   equ $ff1a
rNR31   equ $ff1b
rNR32   equ $ff1c
rNR33   equ $ff1d
rNR34   equ $ff1e
rNR41   equ $ff20
rNR42   equ $ff21
rNR43   equ $ff22
rNR44   equ $ff23
rNR50   equ $ff24
rNR51   equ $ff25
rNR52   equ $ff26
rLCDC   equ $ff40
rSTAT   equ $ff41
rSCY    equ $ff42
rSCX    equ $ff43
rLY     equ $ff44
rLYC    equ $ff45
rDMA    equ $ff46
rBGP    equ $ff47
rOBP0   equ $ff48
rOBP1   equ $ff49
rWY     equ $ff4a
rWX     equ $ff4b
rVBK    equ $ff4f
rBCPS   equ $ff68
rBCPD   equ $ff69
rOCPS   equ $ff6a
rOCPD   equ $ff6b
rIF     equ $ff0f
rIE     equ $ffff

kA      equ 0
kB      equ 1
kSELECT equ 2
kSTART  equ 3
kRIGHT  equ 4
kLEFT   equ 5
kUP     equ 6
kDOWN   equ 7

; --- high memory
        ram $ff80
        var hDMA, 10
        var hKeys
        var hNew
        var hReady              ; set by the program when a frame is complete
        var hTick               ; set by the interrupt when it has been shown
        var hFrame
        var hColour             ; 1 on a Game Boy Color
        var hRandL
        var hRandH
        var hScrollX
        var hScrollY
        var hWinY
        var hGradL              ; lamplight table for this frame
        var hGradH
        var hGradP              ; where the raster interrupt has got to
        var hGradQ              ; and in which page
        var hLevel              ; brightness: 0 dark to 3 full
        var hFlicker
        var hPalette            ; 1: palettes need writing
        var hTmp
        var hTmp2
        var hTmp3
        var hTmp4
        var hSlot
        var hShake
        var hQueue              ; bytes waiting in the video queue

; --- work memory
        ram $c000
        var wOam, 160
        ram $c100
        var wHeads, 64          ; 4 * 16
        var wShots, 128         ; 8 * 16
        ram $c1c0
        var wPuffs, 32          ; 8 * 4: timer, x, y, tile
        ram $c200
        var wQueue, 256         ; video queue: high, low, count, bytes...
        ram $c300
        var wOamAt
        var wBossT, 2           ; where he is in his sway, 8.8
        var wBossX              ; his offset, signed
        var wBossY
        var wFace, 10           ; 0 shut, 1 open, 2 away, 3 taken
        var wFaceT, 10
        var wLeft               ; faces not yet taken
        var wLast               ; how often the last one got away
        var wSink               ; how far he has come down
        var wSinkTo
        var wOpenT
        var wHearts
        var wFalls
        var wFrames             ; clock
        var wSecs
        var wMins
        var wHx, 2
        var wHvx, 2
        var wHy, 2
        var wHvy, 2
        var wHdir               ; 0 right, $20 left
        var wHair               ; 1 in the air
        var wHrun
        var wHhold
        var wHhurt              ; frames of invulnerability
        var wHbuf               ; a leap asked for a moment ago
        var wFreeze             ; frames for which everything stops
        var wOver               ; the fight is over: 1 lost, 2 won
        var wWord, 10           ; the word as entered
        var wWordN
        var wCursor
        var wSong, 2            ; music: position
        var wSongTop, 2
        var wSongT
        var wSongSpeed
        var wGongVol
        var wGongT
        var wGongSlow
        var wSfx, 2             ; sound effect on channel 1: position
        var wSfxT
        var wNoiseT
        var wLine               ; text cursor
        var wType               ; typing speed
        var wMapPtr, 2
        var wSaid               ; the word screen has answered something
        var wStep
        var wStepT, 2
        var wLetter, 20
        ram $c7ff
        var wShow               ; how far the last scene has got: a page around the game may look here

; --- interrupt vectors and entry
        org $40
        jp VBlank
        org $48
        jp Raster
        org $100
        nop
        jp Start

        org $a00

; ---------------------------------------------------------------------------
Start:
        di
        ld sp, $e000
        ld b, 0
        cp $11
        jr nz, .grey
        ld b, 1
.grey:
        push bc
.wait:
        ldh a, [rLY]
        cp 144
        jr c, .wait
        xor a
        ldh [rLCDC], a          ; screen off, once
        ld hl, $c000
        ld bc, $1f00
        call Clear
        ld hl, $ff80
        ld bc, $7f
        call Clear
        ld hl, $8000
        ld bc, $2000
        call Clear
        pop bc
        ld a, b
        ldh [hColour], a
        and a
        jr z, .single
        ld a, 1
        ldh [rVBK], a
        ld hl, $8000
        ld bc, $2000
        call Clear
        xor a
        ldh [rVBK], a
.single:
        ld hl, TilesObj
        ld de, $8000
        ld bc, OBJ_BYTES
        call Copy
        ld hl, TilesBg
        ld de, $9000
        ld bc, $0800
        call Copy
        ld hl, TilesBg + $800
        ld de, $8800
        ld bc, BG_BYTES - $800
        call Copy
        ld hl, DmaCode
        ld de, hDMA
        ld bc, 10
        call Copy
        ld a, $5a
        ldh [hRandL], a
        ld a, $c3
        ldh [hRandH], a
        call SoundInit
        call LogWindow
        xor a
        ldh [rSCX], a
        ldh [rSCY], a
        ldh [rIF], a
        ld a, 128
        ldh [hWinY], a
        ldh [rWY], a
        ld a, 7
        ldh [rWX], a
        ld a, 2
        ldh [hPalette], a
        ldh a, [hColour]
        and a
        ld a, 1
        jr z, .noraster
        ld a, $40
        ldh [rSTAT], a
        ld a, 3
.noraster:
        ldh [rIE], a
        ld b, 0                 ; no light yet
        call UseLamp
        ld a, %11100011         ; on, window map $9c00, window, tiles $8800, map $9800, sprites
        ldh [rLCDC], a
        ei
Title:
        call TitleScene         ; a = 0 play, 1 word
        and a
        jr nz, .word
        call IntroScene
        call FightScene
        call FirstEnding
        jr Title
.word:
        call WordScene          ; a = 1 if it was the right one
        and a
        call nz, LastEnding
        jr Title

; ---------------------------------------------------------------------------
; Small things
; ---------------------------------------------------------------------------

Clear:                          ; hl, bc bytes to zero
        xor a
        ld [hl+], a
        dec bc
        ld a, b
        or c
        jr nz, Clear
        ret

Copy:                           ; hl to de, bc bytes
        ld a, [hl+]
        ld [de], a
        inc de
        dec bc
        ld a, b
        or c
        jr nz, Copy
        ret

DmaCode:
        ld a, $c0
        ldh [rDMA], a
        ld a, 40
.wait:
        dec a
        jr nz, .wait
        ret

Random:                         ; a = random; keeps everything else
        push hl
        ldh a, [hRandL]
        ld l, a
        ldh a, [hRandH]
        ld h, a
        srl h
        rr l
        jr nc, .even
        ld a, h
        xor $b4
        ld h, a
.even:
        ld a, l
        ldh [hRandL], a
        ld a, h
        ldh [hRandH], a
        xor l
        pop hl
        ret

ReadKeys:
        ld a, $20
        ldh [rP1], a
        ldh a, [rP1]
        ldh a, [rP1]
        cpl
        and $0f
        swap a
        ld b, a
        ld a, $10
        ldh [rP1], a
        ldh a, [rP1]
        ldh a, [rP1]
        ldh a, [rP1]
        ldh a, [rP1]
        cpl
        and $0f
        or b
        ld b, a
        ld a, $30
        ldh [rP1], a
        ldh a, [hKeys]
        cpl
        and b
        ldh [hNew], a
        ld a, b
        ldh [hKeys], a
        ret

; Wait until the frame just prepared is on the screen.
Frame:
        ld a, 1
        ldh [hReady], a
.wait:
        ldh a, [hTick]
        and a
        jr nz, .shown
        halt
        nop
        jr .wait
.shown:
        xor a
        ldh [hTick], a
        ld hl, hFrame
        inc [hl]
        call Random
        jp ReadKeys

Frames:                         ; wait a frames
        push af
        call Frame
        pop af
        dec a
        jr nz, Frames
        ret

; ---------------------------------------------------------------------------
; Interrupts
; ---------------------------------------------------------------------------

VBlank:
        push af
        push bc
        push de
        push hl
        ldh a, [hReady]
        and a
        jr z, .late
        call hDMA
        ldh a, [hShake]
        and a
        jr z, .still
        dec a
        ldh [hShake], a
        and 2
        dec a
        add a, a
.still:
        ld b, a
        ldh a, [hScrollY]
        add a, b
        ldh [rSCY], a
        ldh a, [hScrollX]
        ldh [rSCX], a
        ldh a, [hWinY]
        ldh [rWY], a
        ldh a, [hPalette]
        and a
        jr z, .queue
        dec a
        ldh [hPalette], a
        call WritePalettes
        jr .shown
.queue:
        call Flush
.shown:
        xor a
        ldh [hReady], a
        inc a
        ldh [hTick], a
.late:
        ldh a, [hColour]
        and a
        jr z, .music
        ldh a, [hGradL]         ; first band of lamplight
        ldh [hGradP], a
        ldh a, [hGradH]
        ldh [hGradQ], a
        call Band
        ld a, 3
        ldh [rLYC], a
.music:
        ei                      ; the raster may interrupt what follows
        call SoundTick
        pop hl
        pop de
        pop bc
        pop af
        reti

; Four lines at a time, change the colour of the light behind the puppets.
Raster:
        push af
        push hl
.hblank:
        ldh a, [rSTAT]
        and 3
        jr nz, .hblank
        call Band
        ldh a, [rLYC]
        add a, 4
        cp 127
        jr c, .more
        xor a
.more:
        ldh [rLYC], a
        pop hl
        pop af
        reti

Band:
        ldh a, [hGradQ]
        ld h, a
        ldh a, [hGradP]
        ld l, a
        ld a, $80
        ldh [rBCPS], a
        ld a, [hl+]
        ldh [rBCPD], a
        ld a, [hl-]
        ldh [rBCPD], a
        ld a, $88
        ldh [rBCPS], a
        ld a, [hl+]
        ldh [rBCPD], a
        ld a, [hl+]
        ldh [rBCPD], a
        ld a, l
        ldh [hGradP], a
        ret

; ---------------------------------------------------------------------------
; Video queue. The program fills it, the interrupt empties it.
; ---------------------------------------------------------------------------

Flush:
        ldh a, [hQueue]
        and a
        ret z
        ld hl, wQueue
        ld b, a
.entry:
        ld a, [hl+]
        ld d, a
        ld a, [hl+]
        ld e, a
        ld a, [hl+]
        ld c, a
        bit 7, c                ; bit 7 of the count: colour attributes
        jr z, .copy
        res 7, c
        ld a, 1
        ldh [rVBK], a
.copy:
        ld a, [hl+]
        ld [de], a
        inc de
        dec c
        jr nz, .copy
        xor a
        ldh [rVBK], a
        ld a, l
        cp b
        jr c, .entry
        xor a
        ldh [hQueue], a
        ret

; Put c bytes from hl at video address de on the queue. Keeps nothing.
Queue:
        bit 7, c                ; colours are for those who have them
        jr z, .take
        ldh a, [hColour]
        and a
        ret z
.take:
        push hl
        ldh a, [hQueue]
        ld l, a
        ld h, high(wQueue)
        ld a, d
        ld [hl+], a
        ld a, e
        ld [hl+], a
        ld a, c
        ld [hl+], a
        and $7f
        ld c, a
        pop de
.copy:
        ld a, [de]
        inc de
        ld [hl+], a
        dec c
        jr nz, .copy
        ld a, l
        ldh [hQueue], a
        ret

; One byte, a, at de.
QueueByte:
        push hl
        push af
        ldh a, [hQueue]
        ld l, a
        ld h, high(wQueue)
        ld a, d
        ld [hl+], a
        ld a, e
        ld [hl+], a
        ld a, 1
        ld [hl+], a
        pop af
        ld [hl+], a
        ld a, l
        ldh [hQueue], a
        pop hl
        ret

; Set the brightness to a (0-3).
SetLevel:
        ldh [hLevel], a
        ld b, a
        ld a, 2
        ldh [hPalette], a
        ld a, 8
        ldh [hFlicker], a
        jr UseLamp

; Lamplight flickers: now and then choose another table. Call once a frame.
Glow:
        ldh a, [hLevel]
        cp 3
        ret nz
        ldh a, [hFlicker]       ; keeps hl and de: text is typed by its light
        dec a
        ldh [hFlicker], a
        ret nz
        ld a, 7
        ldh [hFlicker], a
        call Random
        and 3
        ld b, 3
        jr z, UseLamp
        ld b, 4
        dec a
        jr z, UseLamp
        ld b, 5
UseLamp:                        ; table b, 64 bytes each
        ld a, b
        rrca
        rrca
        and $c0
        ldh [hGradL], a
        ld a, b
        srl a
        srl a
        add a, high(Lamp)
        ldh [hGradH], a
        ret

WritePalettes:                  ; half at a time: a = 1 background, 0 sprites
        ld b, a
        ldh a, [hLevel]
        ld c, a
        ldh a, [hColour]
        and a
        jr nz, .colour
        ld b, 0
        ld hl, Greys
        add hl, bc
        add hl, bc
        add hl, bc
        ld a, [hl+]
        ldh [rBGP], a
        ld a, [hl+]
        ldh [rOBP0], a
        ld a, [hl]
        ldh [rOBP1], a
        ret
.colour:
        ld a, c                 ; 128 bytes to a level, background first
        srl a
        ld h, a
        ld a, 0
        rra
        ld l, a
        ld a, b
        ld bc, Palettes
        add hl, bc
        ld c, low(rBCPS)
        and a
        jr nz, .go
        ld c, low(rOCPS)
        ld de, 64
        add hl, de
.go:
        ld a, $80
        ldh [c], a
        inc c
        ld b, 32
.next:
        ld a, [hl+]
        ldh [c], a
        ld a, [hl+]
        ldh [c], a
        dec b
        jr nz, .next
        ret

FadeIn:
        ld a, 1
.step:
        push af
        call SetLevel
        ld a, 5
        call Frames
        pop af
        inc a
        cp 4
        jr nz, .step
        ret

FadeOut:
        ld a, 2
.step:
        push af
        call SetLevel
        ld a, 5
        call Frames
        pop af
        dec a
        cp $ff
        jr nz, .step
        ret

; ---------------------------------------------------------------------------
; Screens are changed in the dark, a row or two per frame.
; ---------------------------------------------------------------------------

ClearMap:                       ; empty the background map and the sprites
        call ClearOam
        xor a
        ldh [hScrollX], a
        ldh [hScrollY], a
        ld de, $9800
.row:
        push de
        ld hl, Blank
        ld c, 32
        call Queue
        pop de
        push de
        ld hl, Blank
        ld c, 32 | $80
        call Queue
        call Frame
        pop de
        ld hl, 32
        add hl, de
        ld d, h
        ld e, l
        ld a, d
        cp $9c
        jr nz, .row
        ret

ClearOam:
        ld hl, wOam
        ld b, 40
        ld de, 4
        xor a
.next:
        ld [hl], a
        add hl, de
        dec b
        jr nz, .next
        ret

Blank:
        ds 32

; Draw a rectangle of tiles: hl = tiles, de = map address, b = rows, c = columns.
DrawMap:
        push bc
        push de
        push hl
        call Queue
        call Frame
        pop hl
        pop de
        pop bc
        ld a, c
        add a, l
        ld l, a
        jr nc, .same
        inc h
.same:
        ld a, 32
        add a, e
        ld e, a
        jr nc, .low
        inc d
.low:
        dec b
        jr nz, DrawMap
        ret

LogWindow:                      ; the banana trunk; the screen is off
        ld hl, $9c00
        ld b, 32
        ld a, T_LOG
.top:
        ld [hl+], a
        dec b
        jr nz, .top
        ld b, 32
        ld a, T_LOG + 1
.low:
        ld [hl+], a
        dec b
        jr nz, .low
        ldh a, [hColour]
        and a
        ret z
        ld a, 1
        ldh [rVBK], a
        ld hl, $9c20            ; hearts and clock have their own colours
        ld a, 2
        ld b, 20
.attr:
        ld [hl+], a
        dec b
        jr nz, .attr
        xor a
        ldh [rVBK], a
        ret

LogRow:                         ; put the plain trunk back where the clock was
        ld hl, .wood
        ld de, $9c20
        ld c, 20
        jp Queue
.wood:
        ds 20, T_LOG + 1

; ---------------------------------------------------------------------------
; Text. A page is: row, column, "characters", $ff, ... , $fe
; ---------------------------------------------------------------------------

; Type the page at hl, a letter every other frame; A hurries it along.
TypePage:
        ld a, [hl+]
        cp $fe
        ret z
        ld b, a                 ; row
        ld a, [hl+]
        ld c, a                 ; column
        push hl
        ld h, 0
        ld l, b
        add hl, hl
        add hl, hl
        add hl, hl
        add hl, hl
        add hl, hl
        ld b, $98
        add hl, bc
        ld d, h
        ld e, l
        pop hl
.char:
        ld a, [hl+]
        cp $ff
        jr z, TypePage
        call QueueByte
        inc de
        push af
        ld a, [wType]
        and a
        jr nz, .slow
        ldh a, [hQueue]         ; at once: only wait when the queue is filling
        cp 60
        jr c, .next
        jr .wait
.slow:
        call Glow
.wait:
        push de
        push hl
        call Frame
        ld a, [wType]
        and a
        call nz, Frame
        pop hl
        pop de
        ldh a, [hKeys]
        and $0f
        jr z, .next
        xor a
        ld [wType], a
.next:
        pop af
        jr .char

; Type the page at hl and wait for a button; carry if it was START or B.
Page:
        ld a, 1
        ld [wType], a
        call TypePage
.release:
        call Frame
        ldh a, [hKeys]
        and $0f
        jr nz, .release
.wait:
        call Glow
        ; a small arrow, blinking
        ld hl, wOam
        ldh a, [hFrame]
        and $10
        ld a, 118 + 16
        jr z, .on
        xor a
.on:
        ld [hl+], a
        ld a, 148
        ld [hl+], a
        ld a, T_ARROW
        ld [hl+], a
        ld [hl], 0
        call Frame
        ldh a, [hNew]
        and $0f
        jr z, .wait
        ld b, a
        xor a
        ld [wOam], a
        ld a, b
        and %1010
        ret z
        scf
        ret

; Wipe rows 1-15 of the map.
WipePage:
        ld de, $9820
.row:
        push de
        ld hl, Blank
        ld c, 20
        call Queue
        call Frame
        pop de
        ld a, 32
        add a, e
        ld e, a
        jr nc, .same
        inc d
.same:
        ld a, d
        cp $9a
        jr nz, .row
        ret

; ---------------------------------------------------------------------------
; Sprites
; ---------------------------------------------------------------------------

StartOam:
        xor a
        ld [wOamAt], a
        ret

EndOam:                         ; hide what is left
        ld a, [wOamAt]
        ld l, a
        ld h, high(wOam)
.next:
        ld a, l
        cp 160
        ret nc
        ld [hl], 0
        add a, 4
        ld l, a
        jr .next

; One sprite: b = y, c = x (screen, of its top left corner), d = tile, e = attributes.
Sprite:
        ld a, [wOamAt]
        cp 160
        ret nc
        push hl
        ld l, a
        add a, 4
        ld [wOamAt], a
        ld h, high(wOam)
        ld a, b
        add a, 16
        ld [hl+], a
        ld a, c
        add a, 8
        ld [hl+], a
        ld a, d
        ld [hl+], a
        ld [hl], e
        pop hl
        ret

; 16 by 16: tiles d to d+3; bit 5 of e flips.
Sprite2:
        bit 5, e
        jr nz, .flip
        call Sprite
        inc d
        ld a, c
        add a, 8
        ld c, a
        call Sprite
        inc d
        ld a, c
        sub a, 8
        ld c, a
        ld a, b
        add a, 8
        ld b, a
        call Sprite
        inc d
        ld a, c
        add a, 8
        ld c, a
        jp Sprite
.flip:
        ld a, c
        add a, 8
        ld c, a
        call Sprite
        inc d
        ld a, c
        sub a, 8
        ld c, a
        call Sprite
        inc d
        ld a, c
        add a, 8
        ld c, a
        ld a, b
        add a, 8
        ld b, a
        call Sprite
        inc d
        ld a, c
        sub a, 8
        ld c, a
        jp Sprite
