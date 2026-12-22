; ===========================================================================
; The shadow: what a PC shows when it starts from the disc.
;
; 320 by 200 in 256 colours, and not one pixel is written after the picture is
; up: everything that moves is a colour that changes. The first 240 are the
; scene, a little brighter or darker every eighteenth of a second, because it
; is an oil lamp. Ten are ten pairs of eyes. One is the letter on the door.
; ===========================================================================

start:
        cli
        jmp 0:begin
begin:
        xor ax, ax
        mov ds, ax
        mov ss, ax
        mov sp, 0x7c00
        sti
        cld
        mov si, packet          ; not every BIOS loads more than the first two
        mov ah, 0x42            ; kilobytes, whatever it is told; so once more
        int 0x13                ; by hand. dl is still the drive
        mov ax, 0x13
        int 0x10
        call dark

        ; unpack: n < 128 copies n + 1 bytes; otherwise n - 125 bytes from
        ; further back in the picture
        mov ax, 0xa000
        mov es, ax
        xor di, di
        mov ax, picture / 16    ; too long to share a segment with the program
        mov ds, ax
        xor si, si
.next:
        lodsb
        mov cl, al
        xor ch, ch
        test al, 0x80
        jnz .again
        inc cx
        rep movsb
        jmp .more
.again:
        sub cl, 125
        lodsw
        push si
        mov si, di
        sub si, ax
.byte:
        push ds
        push es
        pop ds
        lodsb
        pop ds
        stosb
        loop .byte
        pop si
.more:
        cmp di, 64000
        jb .next
        xor ax, ax
        mov ds, ax

        mov word [lamp], 0
        mov word [clock], 0
        mov word [opened], 0
        mov word [letter], 0
        mov word [seed], 0x5eed

frame:
        hlt                     ; sleep until something happens
        mov al, [0x46c]         ; the clock of the BIOS, 18.2 ticks a second
        cmp al, [tick]
        jne .tick
        jmp .keys
.tick:
        mov [tick], al

        call random             ; the lamp: drifts towards a wandering brightness
        and ax, 15
        add ax, 49
        mov bx, [lamp]
        cmp bx, ax
        je .steady
        jb .brighter
        dec bx
        jmp .steady
.brighter:
        inc bx
.steady:
        mov [lamp], bx

        mov dx, 0x3c8           ; colours 0-239
        xor al, al
        out dx, al
        inc dx
        mov si, palette
        mov cx, 720
.colour:
        lodsb
        mul bl
        shl ax, 1
        shl ax, 1
        mov al, ah
        out dx, al
        loop .colour

        mov bp, [opened]          ; colours 240-249: eyes, one bit each
        mov cx, 10
.eye:
        mov si, shut
        shr bp, 1
        jnc .lid
        mov si, wide
.lid:
        mov ah, 3
.rgb:
        lodsb
        out dx, al
        dec ah
        jnz .rgb
        loop .eye

        mov si, door            ; colour 250: the letter on the door, which
        mov cx, 3               ; darkens as the door does not
        mov bh, 63
        sub bh, [letter]
.sign:
        lodsb
        mul bl
        shl ax, 1
        shl ax, 1
        mov al, ah
        mul bh
        shl ax, 1
        shl ax, 1
        mov al, ah
        out dx, al
        loop .sign

        inc word [clock]
        mov ax, [clock]
        cmp word [opened], 1023
        je .awake
        test al, 7              ; twice a second another pair of eyes opens
        jnz .keys
        cmp ax, 40
        jb .keys
        mov ax, [opened]
        shl ax, 1
        inc ax
        mov [opened], ax
        jmp .keys
.awake:
        cmp word [letter], 63   ; all ten are awake: now it can be read
        je .blink
        add word [letter], 3
        jmp .keys
.blink:
        call random
        and ax, 31
        cmp ax, 9
        ja .keys
        mov cx, ax              ; one of them blinks
        inc cx
        mov ax, 1024
.pick:
        shr ax, 1
        loop .pick
        mov bx, 1023
        sub bx, ax
        mov [opened], bx
        mov word [clock], 1000
        jmp frame

.keys:
        mov ah, 1
        int 0x16
        jz .none
        xor ah, ah
        int 0x16
        cmp al, 27
        je leave
        mov word [opened], 1023   ; any key wakes them all
.none:
        cmp word [letter], 0    ; a blink lasts three ticks
        je .again
        cmp word [clock], 1003
        jb .again
        mov word [opened], 1023
.again:
        jmp frame

leave:                          ; ask the power to go off; failing that, stop
        mov ax, 0x5301
        xor bx, bx
        int 0x15
        mov ax, 0x5307
        mov bx, 1
        mov cx, 3
        int 0x15
        call dark
.stop:
        hlt
        jmp .stop

dark:                           ; all colours black
        mov dx, 0x3c8
        xor al, al
        out dx, al
        inc dx
        mov cx, 768
.next:
        out dx, al
        loop .next
        ret

random:
        mov ax, [seed]
        mov cx, 25173
        mul cx
        add ax, 13849
        mov [seed], ax
        mov al, ah
        xor ah, ah
        ret

packet:
        incbin packet
shut:   db 26, 5, 3
wide:   db 63, 56, 36
door:
        incbin door
lamp:   dw 0
tick:   dw 0
clock:  dw 0
opened: dw 0
letter: dw 0
seed:   dw 0

palette:
        incbin palette
        align 16
picture:
        incbin picture
