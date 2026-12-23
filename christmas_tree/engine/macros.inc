; Small macros shared by the overlay.  Names of the original engine's routines
; and variables come from s1.inc, which the build generates.

		padding off
		page	0
		supmode	on

even		macro
	if (*)&1
		dc.b 0
	endif
		endm

stopZ80		macro
		move.w	#$100,($A11100).l
.wait:		btst	#0,($A11100).l
		bne	.wait
		endm

startZ80	macro
		move.w	#0,($A11100).l
		endm

ints_off	macro
		move.w	#$2700,sr
		endm

ints_on		macro
		move.w	#$2300,sr
		endm

; Queue a sound effect.  Clobbers nothing.
sfx		macro	id
		move.b	#id,(v_snddriver_ram+v_soundqueue1).w
		endm

; DMA length bytes from RAM to a fixed VRAM/CRAM address.  a5 = control port.
; cmd is $4000 (VRAM) or $C000 (CRAM).
dmaRAM		macro	src,len,dst,cmd
		move.l	#$94000000+((((len)>>1)&$FF00)<<8)+$9300+(((len)>>1)&$FF),(a5)
		move.l	#$96000000+((((src)>>1)&$FF00)<<8)+$9500+(((src)>>1)&$FF),(a5)
		move.w	#$9700+((((src)>>1)&$7F0000)>>16),(a5)
		move.w	#cmd+((dst)&$3FFF),(a5)
		move.w	#$80+(((dst)&$C000)>>14),(xv_dmacmd).w
		move.w	(xv_dmacmd).w,(a5)
		endm

; Branch to dest if the object's spawn column is outside the load window.
outside_x	macro	pos,dest
		move.w	pos,d0
		andi.w	#$FF80,d0
		sub.w	(xv_loadx).w,d0
		cmpi.w	#128+320+192,d0
		bhi	dest
		endm

; One sprite mapping piece in the stock format:
;   y offset, size (width/height in tiles, 1-4), tile, x offset, attributes
; attributes: 0, HF, VF, HF|VF, or a palette/priority word.
HF		equ $0800
VF		equ $1000
PRI		equ $8000
PAL1		equ $2000
PAL2		equ $4000
PAL3		equ $6000
piece		macro	yy,ww,hh,tile,xx,attr
		dc.b	yy
		dc.b	(((ww)-1)<<2)|((hh)-1)
		dc.w	(tile)+(attr)
		dc.b	xx
		endm

sfx_Drum	equ sfx_ChainStomp
; sound numbers the original never uses; build/music.py supplies the sounds
sfx_XmBell	equ $A2
sfx_XmWhistle	equ $A5
sfx_XmChuff	equ $AB
sfx_XmStar	equ $B8
