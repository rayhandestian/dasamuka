; ===========================================================================
; Everything that is not the fight
; ===========================================================================

MOUNT   equ $98a2               ; row 5, column 2

TitleScene:
        call ClearMap
        call SetTitleMap
        ld hl, MapMount
        ld de, MOUNT
        ld b, 11
        ld c, 16
        call DrawMap
        call FaceColours
        ld c, 0
        call AllFaces
        ld hl, MapLogo
        ld de, $9822
        ld b, 2
        ld c, 16
        call DrawMap
        xor a
        ld [wType], a
        ld [wStep], a
        ld a, [wLast]           ; three, once he has been beaten: on to the word
        cp 3
        ccf
        ld a, 0
        adc a, 0
        ld [wCursor], a
        ld hl, TextTitle
        call TypePage
        call Frame
        ld a, 70
        ld [wStepT], a
        ld hl, SongTitle
        call Song
        call FadeIn
.loop:
        ld hl, wStepT           ; now and then one of them looks at you
        dec [hl]
        jr nz, .calm
        ld a, [wStep]
        and a
        jr z, .wake
        dec a
        ld b, 0
        call DrawFace
        xor a
        ld [wStep], a
        call Random
        and 63
        add a, 50
        ld [wStepT], a
        jr .calm
.wake:
        call Random
        and 15
        cp 10
        jr c, .any
        sub a, 7
.any:
        ld c, a
        inc a
        ld [wStep], a
        ld a, c
        ld b, 1
        call DrawFace
        ld a, 34
        ld [wStepT], a
.calm:
        call StartOam
        ld b, 65
        ld c, 0
        ld a, [wCursor]
        and a
        jr z, .left
        ld c, 111
.left:
        ldh a, [hFrame]
        and 16
        jr z, .steady
        inc c
.steady:
        ld d, T_ARROW
        ld e, 0
        call Sprite
        call EndOam
        call Glow
        call Frame
        ldh a, [hNew]
        and %11110100
        jr z, .stay
        ld a, [wCursor]
        xor 1
        ld [wCursor], a
        ld hl, SfxBlip
        call Sfx
.stay:
        ldh a, [hNew]
        and %1001
        jr z, .loop
        ld hl, SfxCatch
        call Sfx
        call FadeOut
        ld a, [wCursor]
        ret

SetTitleMap:
        ld a, low(MOUNT)
        ld [wMapPtr], a
        ld a, high(MOUNT)
        ld [wMapPtr + 1], a
        ret

; The hero standing on the trunk, in sprites 4 to 12.
StandHero:
        ld a, 16
        ld [wOamAt], a
        ld b, GROUND - 24
        ld c, 14
        ld d, O_STAND
        ld e, 0
        jp Sprite3

; A page with a wipe before it; carry if the reader wants out.
Leaf:
        push hl
        call WipePage
        pop hl
        jp Page

IntroScene:
        call ClearMap
        call FadeIn
        ld hl, TextIntro1
        call Page
        jr c, .skip
        ld hl, TextIntro2
        call Leaf
        jr c, .skip
        call StandHero
        ld hl, TextIntro3
        call Leaf
        jr c, .skip
        ld hl, TextIntro4
        call Leaf
.skip:
        jp FadeOut

FirstEnding:
        call ClearMap
        ld hl, SongUnder
        call Song
        call FadeIn
        ld hl, TextEnd1
        call Page
        ld hl, TextEnd2
        call Leaf
        ld hl, TextEnd3
        call Leaf
        call WipePage           ; this face's letter
        ld a, LETTER_HERE
        ld de, $9988
        call DrawLetter
        ld hl, TextEnd4
        call Page
        ld de, $99ce            ; and how it went
        call WipePage
        xor a
        ld [wType], a
        ld hl, TextEnd5
        call TypePage
        call Frame
        ld de, $998b
        ld a, [wMins]
        call Digits
        ld a, T_COLON
        call QueueByte
        inc de
        ld a, [wSecs]
        call Digits
        ld de, $99cb
        ld a, [wFalls]
        call Digits
        call Frame
        ld hl, TextNone
        call Page
        call FadeOut
        jp Silence

Digits:                         ; a as two digits at de
        ld b, T_DIGIT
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
        add a, T_DIGIT
        call QueueByte
        inc de
        ret

; Letter a (0-19) at map address de: three tiles by two.
DrawLetter:
        ld b, a                 ; times six
        add a, a
        add a, b
        add a, a
        add a, T_LETTERS
        ld hl, wLetter
        ld b, 6
.fill:
        ld [hl+], a
        inc a
        dec b
        jr nz, .fill
        push de
        ld hl, wLetter
        ld c, 3
        call Queue
        pop de
        ld hl, 32
        add hl, de
        ld d, h
        ld e, l
        ld hl, wLetter + 3
        ld c, 3
        jp Queue

; ---------------------------------------------------------------------------
; The word
; ---------------------------------------------------------------------------

CellAt:                         ; a = 0-19: de = map address of its cell
        ld b, 0
.rows:
        cp 5
        jr c, .got
        sub a, 5
        inc b
        jr .rows
.got:
        add a, a
        add a, a
        inc a
        ld e, a
        ld d, $98
        ld hl, $80              ; row 4
        ld a, b
        and a
        jr z, .top
.down:
        push de
        ld de, 96
        add hl, de
        pop de
        dec a
        jr nz, .down
.top:
        add hl, de
        ld d, h
        ld e, l
        ret

NameAt:                         ; a = 0-19: hl = three characters
        ld l, a
        ld h, 0
        ld d, h
        ld e, l
        add hl, hl
        add hl, de
        ld de, Names
        add hl, de
        ret

SlotCell:                       ; a = 0-9: de = map address of that place in the word
        ld de, $9821
        cp 5
        jr c, .first
        sub a, 5
        ld e, $41
.first:
        add a, a
        add a, a
        add a, e
        ld e, a
        ret

WordScene:
        call ClearMap
        ld a, 4                 ; twenty columns of letters, centred
        ldh [hScrollX], a
        ld hl, TilesLast        ; two letter tiles that the last scene borrows
        ld de, COUSIN_AT
        ld c, 32
        call Queue
        call Frame
        ld a, 0
.cells:
        push af
        call CellAt
        pop af
        push af
        push de
        call DrawLetter
        pop de
        pop af
        push af
        ld hl, 64
        add hl, de
        push hl
        call NameAt
        pop de
        ld c, 3
        call Queue
        call Frame
        pop af
        inc a
        cp 20
        jr nz, .cells
        xor a
        ld [wSaid], a
        ld [wCursor], a
        ld [wWordN], a
        ld hl, LineSay
        call Headline
        call Frame
        call ShowWord
        call FadeIn
.loop:
        call Glow
        call .cursor
        call Frame
        ldh a, [hNew]
        ld b, a
        and a
        jr z, .loop
        ld hl, wSaid            ; whatever he answered, the question is the same
        ld a, [hl]
        and a
        jr z, .quiet
        ld [hl], 0
        push bc
        ld hl, LineSay
        call Headline
        call Frame
        pop bc
.quiet:
        bit kA, b
        jp nz, .add
        bit kSTART, b
        jp nz, .start
        bit kB, b               ; one letter back, or out
        jp nz, .back
        ld a, [wCursor]
        bit kRIGHT, b
        jr z, .notright
        inc a
        cp 20
        jr nz, .notright
        xor a
.notright:
        bit kLEFT, b
        jr z, .notleft
        dec a
        cp $ff
        jr nz, .notleft
        ld a, 19
.notleft:
        bit kDOWN, b
        jr z, .notdown
        add a, 5
        cp 20
        jr c, .notdown
        sub a, 20
.notdown:
        bit kUP, b
        jr z, .notup
        sub a, 5
        jr nc, .notup
        add a, 20
.notup:
        ld [wCursor], a
        ld hl, SfxBlip
        call Sfx
        jr .loop
.back:
        ld a, [wWordN]
        and a
        jr z, .leave
        dec a
        ld [wWordN], a
        call ShowWord
        jr .loop
.leave:
        call FadeOut
        xor a
        ret
.add:
        ld a, [wWordN]
        cp 10                   ; full, and wrong: begin again
        jr c, .room
        xor a
        ld [wWordN], a
.room:
        ld hl, wWord
        add a, l
        ld l, a
        ld a, [wCursor]
        ld [hl], a
        ld hl, SfxTok
        call Sfx
        ld hl, wWordN
        inc [hl]
        call ShowWord
        ld a, [wWordN]
        cp 10
        jp nz, .loop
.full:
        ld hl, wWord            ; ten letters: are they the ones?
        ld de, TheWord
        ld b, 10
.check:
        ld a, [de]
        cp [hl]
        jr nz, .wrong
        inc de
        inc hl
        dec b
        jr nz, .check
        ld hl, SfxWord
        call Sfx
        call Silence2
        ld a, 90
        call Frames
        call FadeOut
        ld a, 1
        ret
.start:                         ; say it now
        ld a, [wWordN]
        cp 10
        jr z, .full
        ld hl, LineTen
        jr .refuse
.wrong:
        ld hl, LineWrong
.refuse:
        call Headline
        ld a, 1
        ld [wSaid], a
        ld hl, SfxNo
        call Sfx
        ld a, 24
        ldh [hShake], a
        ld a, 40
        call Frames
        jp .loop

.cursor:                        ; four corners round the letter
        call StartOam
        ld a, [wCursor]
        ld b, 28
.row:
        cp 5
        jr c, .col
        sub a, 5
        push af
        ld a, b
        add a, 24
        ld b, a
        pop af
        jr .row
.col:
        swap a                  ; times 32
        add a, a
        dec a
        ld c, a
        ldh a, [hFrame]
        and 16
        jr z, .wide
        inc b
        inc c
.wide:
        ld d, O_CORNER
        ld e, 0
        call Sprite
        ld a, c
        add a, 26
        ld c, a
        ld e, $20
        call Sprite
        ld a, b
        add a, 16
        ld b, a
        ld e, $60
        call Sprite
        ld a, c
        sub a, 26
        ld c, a
        ld e, $40
        call Sprite
        jp EndOam

Headline:                       ; hl = twenty letters for the first row
        ld de, $9800
        ld c, 20
        jp Queue

ShowWord:                       ; the letters so far, and dashes
        ld c, 0
.next:
        push bc
        ld a, [wWordN]
        ld b, a
        ld a, c
        cp b
        ld hl, .dashes
        jr nc, .empty
        ld hl, wWord
        add a, l
        ld l, a
        ld a, [hl]
        call NameAt
.empty:
        push hl
        ld a, c
        call SlotCell
        pop hl
        ld c, 3
        call Queue
        pop bc
        inc c
        ld a, c
        cp 10
        jr nz, .next
        jp Frame
.dashes:
        db "-- "

Silence2:                       ; stop the tune but not the effect
        xor a
        ld [wSong + 1], a
        ret

; ---------------------------------------------------------------------------
; The mountain
; ---------------------------------------------------------------------------

LastEnding:
        call ClearMap
        ld a, 88                ; the mountain waits just above the picture
        ldh [hScrollY], a
        ld hl, TilesCousin
        ld de, COUSIN_AT
        ld c, 32
        call Queue
        call Frame
        ld a, 2
        ld [wMapPtr], a
        ld a, $98
        ld [wMapPtr + 1], a
        ld hl, MapMount
        ld de, $9802
        ld b, 11
        ld c, 16
        call DrawMap
        call FaceColours
        ld hl, .row0            ; a strip of ground in front of the trunk
        ld de, $9c00
        ld c, 20
        call Queue
        ld hl, .row1
        ld de, $9c20
        ld c, 20
        call Queue
        call Frame
        ld hl, .row2
        ld de, $9c40
        ld c, 20
        call Queue
        ld hl, Blank
        ld de, $9c20
        ld c, 20 | $80
        call Queue
        ld a, 120
        ldh [hWinY], a
        call Frame
        xor a
        ld [wBossX], a
        ld a, 40
        ld [wBossY], a
        ld hl, SongUnder
        call Song
        call .heads
        ld a, 1
        ld [wShow], a
        call FadeIn
        ld a, 40
        call .hold
        ld hl, TextSpoken
        ld a, 1
        ld [wType], a
        call TypePage
        ld a, 40
        call .hold

        ld c, 0                 ; from both sides, monkeys
.march:
        push bc
        ld a, c
        ld d, $9c
        ld e, a
        and 1
        add a, T_COUSIN
        call QueueByte
        ld a, 19
        sub a, c
        ld e, a
        and 1
        add a, T_COUSIN
        call QueueByte
        ld hl, SfxTok
        call Sfx
        ld a, 9
        call .hold
        pop bc
        inc c
        ld a, c
        cp 10
        jr nz, .march
        ld a, 30
        call .hold
        ld hl, Blank            ; the words are done
        ld de, $9980
        ld c, 32
        call Queue
        ld hl, Blank
        ld de, $99a0
        ld c, 32
        call Queue
        call Silence
        ld b, 5                 ; something stirs
.stir:
        push bc
        ld a, 16
        ldh [hShake], a
        ld b, $87
        ld c, $74
        ld d, 20
        call Noise
        call .hop
        ld a, 22
        call .hold
        pop bc
        dec b
        jr nz, .stir

        ld de, 0                ; speed
        ld hl, $5800            ; hScrollY in 8.8
.drop:
        push hl
        ld hl, 38
        add hl, de
        ld d, h
        ld e, l
        pop hl
        ld a, l
        sub a, e
        ld l, a
        ld a, h
        sbc a, d
        ld h, a
        cp $a0                  ; past zero and round to -40?
        jr c, .fall
        cp $d9
        jr nc, .fall
        ld h, $d8
        ld a, h
        ldh [hScrollY], a
        jr .land
.fall:
        ldh [hScrollY], a
        push hl
        push de
        call Frame
        pop de
        pop hl
        jr .drop
.land:
        ld a, 2
        ld [wShow], a
        call StartOam
        call EndOam
        ld a, 60
        ldh [hShake], a
        ld b, $f7
        ld c, $77
        ld d, 120
        call Noise
        ld hl, SfxLost
        call Sfx
        ld a, 110
        call Frames
        ld b, 0                 ; ten faces, and their eyes are shut
.shut:
        push bc
        ld a, b
        ld b, 0
        call DrawFace
        ld hl, wShow
        inc [hl]
        ld hl, SfxTok
        call Sfx
        ld a, 12
        call Frames
        pop bc
        inc b
        ld a, b
        cp 10
        jr nz, .shut
        ld a, 100
        call Frames
        ld a, 4                 ; all but one
        ld b, 1
        call DrawFace
        ld hl, wShow
        inc [hl]
        ld a, 40
        call Frames
        ld a, 4
        ld b, 0
        call DrawFace
        ld hl, wShow
        inc [hl]
        ld a, 80
        call Frames
        call FadeOut
        xor a
        ld [wShow], a

        ld hl, .row1            ; put the trunk back
        ld de, $9c00
        ld c, 20
        call Queue
        ld hl, .row2
        ld de, $9c20
        ld c, 20
        call Queue
        call Frame
        ld hl, .twos
        ld de, $9c20
        ld c, 20 | $80
        call Queue
        ld a, 128
        ldh [hWinY], a
        call ClearMap
        ld hl, SongUnder
        call Song
        call FadeIn
        ld hl, TextLast0
        call Page
        ld hl, TextLast1
        call Leaf
        ld hl, TextLast2
        call Leaf
        call StandHero
        ld hl, TextLast3
        call Leaf
        ld hl, TextLast4
        call Leaf
        call FadeOut
        jp Silence

.row0:
        ds 20
.row1:
        ds 20, T_LOG
.row2:
        ds 20, T_LOG + 1
.twos:
        ds 20, 2

.hold:                          ; a frames, with the heads swaying a little
        push af
        ldh a, [hFrame]
        and 31
        jr nz, .still
        ld a, [wBossY]
        xor 1
        ld [wBossY], a
        call .heads
.still:
        call Glow
        call Frame
        pop af
        dec a
        jr nz, .hold
        ret

.heads:                         ; all ten, wide awake, behind the background
        call StartOam
        ld a, 0
.head:
        push af
        call FacePos
        pop af
        push af
        call SlotAt
        ld a, 6
        add a, l
        ld l, a
        jr nc, .same
        inc h
.same:
        ld a, [hl+]
        ld d, a
        ld a, [hl]
        or $80
        ld e, a
        ld a, b
        sub a, 8
        ld b, a
        ld a, c
        sub a, 8
        ld c, a
        call Sprite2
        pop af
        inc a
        cp 10
        jr nz, .head
        jp EndOam

.hop:                           ; the monkeys change feet
        ld hl, wLetter
        ld b, 20
        ldh a, [hFrame]
.foot:
        and 1
        add a, T_COUSIN
        ld [hl+], a
        inc a
        dec b
        jr nz, .foot
        ld hl, wLetter
        ld de, $9c00
        ld c, 20
        jp Queue
