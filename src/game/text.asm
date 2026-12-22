; ===========================================================================
; Words. Row, column, "characters", $ff; $fe ends a page.
; ===========================================================================

TextTitle:
        db 3, 1, "ONE FILE, 10 FACES", $ff
        db 8, 1, "PLAY", $ff
        db 8, 15, "WORD", $ff
        db $fe

TextIntro1:
        db 2, 1, "ALENGKA HAS A KING", $ff
        db 4, 1, "WITH TEN FACES.", $ff
        db 7, 1, "HE TOOK SINTA.", $ff
        db 9, 1, "SHE IS NOT HIS", $ff
        db 11, 1, "TO TAKE.", $ff
        db $fe
TextIntro2:
        db 2, 1, "RAMA HAS KILLED", $ff
        db 4, 1, "HIM SEVEN TIMES", $ff
        db 6, 1, "TODAY.", $ff
        db 9, 1, "HE CANNOT DIE", $ff
        db 11, 1, "WHILE HE TOUCHES", $ff
        db 13, 1, "THE EARTH.", $ff
        db $fe
TextIntro3:
        db 3, 1, "YOU ARE HANOMAN,", $ff
        db 5, 1, "THE WHITE MONKEY.", $ff
        db 8, 1, "YOU CAN JUMP.", $ff
        db 10, 1, "HOLD A, GO HIGHER.", $ff
        db $fe
TextIntro4:
        db 2, 1, "HIT A FACE WHEN", $ff
        db 4, 1, "ITS EYES ARE OPEN.", $ff
        db 7, 1, "CATCH THE HEAD", $ff
        db 9, 1, "BEFORE IT LANDS.", $ff
        db $fe

TextLost:
        db 11, 3, "HE LAUGHS WITH", $ff
        db 12, 1, "EVERY MOUTH HE HAS", $ff
        db $fe

TextEnd1:
        db 3, 1, "NINE HEADS IN YOUR", $ff
        db 5, 1, "ARMS.", $ff
        db 8, 1, "THE TENTH IS", $ff
        db 10, 1, "LAUGHING.", $ff
        db $fe
TextEnd2:
        db 2, 1, "HE CANNOT DIE", $ff
        db 4, 1, "WHILE HE TOUCHES", $ff
        db 6, 1, "THE EARTH.", $ff
        db 9, 1, "SO DROP SOME", $ff
        db 11, 1, "EARTH ON HIM.", $ff
        db $fe
TextEnd3:
        db 2, 1, "A WORD CAN MOVE", $ff
        db 4, 1, "THE MOUNTAIN.", $ff
        db 7, 1, "TEN LETTERS, ONE", $ff
        db 9, 1, "TO EVERY FACE OF", $ff
        db 11, 1, "THIS FILE.", $ff
        db $fe
TextEnd4:
        db 3, 1, "I AM ITS THIRD", $ff
        db 5, 1, "FACE, AND THIS IS", $ff
        db 7, 1, "THE THIRD LETTER:", $ff
        db 14, 8, "LA", $ff
        db $fe
TextEnd5:
        db 2, 1, "RENAME THE FILE,", $ff
        db 4, 1, "AND ASK THE NINE", $ff
        db 6, 1, "OTHERS FOR THEIRS:", $ff
        db 8, 1, "PNG HTML PDF EPUB", $ff
        db 10, 1, "ISO SH JAR ZIP PY", $ff
        db 12, 4, "TIME", $ff
        db 14, 4, "FALLS", $ff
TextNone:
        db $fe

LineSay:                        ; twenty letters each
        db "    SAY THE WORD    "
LineTen:
        db " IT HAS TEN LETTERS "
LineWrong:
        db "  NOTHING HAPPENS.  "
TextSpoken:                     ; the map is 88 pixels further down here
        db 12, 3, "SABALA WANARA", $ff
        db 13, 5, "PADHA JAYA", $ff
        db $fe

TextLast0:                      ; what the word means
        db 2, 1, "SABALA WANARA", $ff
        db 4, 1, "PADHA JAYA:", $ff
        db 7, 1, "THE WHOLE HOST OF", $ff
        db 9, 1, "MONKEYS, ALL OF", $ff
        db 11, 1, "THEM VICTORIOUS.", $ff
        db $fe
TextLast1:
        db 3, 1, "HE IS NOT DEAD.", $ff
        db 6, 1, "HE IS UNDER THERE,", $ff
        db 8, 1, "ALL TEN OF HIM.", $ff
        db $fe
TextLast2:
        db 1, 1, "UP ON MOUNT", $ff
        db 3, 1, "UNGARAN THERE ARE", $ff
        db 5, 1, "HOT SPRINGS.", $ff
        db 8, 1, "THEY MUTTER ALL", $ff
        db 10, 1, "DAY. GO AND", $ff
        db 12, 1, "LISTEN.", $ff
        db $fe
TextLast3:
        db 3, 1, "THE MONKEYS WENT", $ff
        db 5, 1, "HOME. SOMEBODY", $ff
        db 7, 1, "HAS PUT OUT THE", $ff
        db 9, 1, "LAMP.", $ff
        db $fe
TextLast4:
        db 3, 4, "TANCEP KAYON", $ff
        db 7, 1, "WORDS, PICTURES,", $ff
        db 9, 1, "NOTES AND BYTES:", $ff
        db 11, 1, "CLAUDE, 2026", $ff
        db $fe
