; ---------------------------------------------------------------------------
; Bauble - an ornament to stand on.
; subtype: bits 0-1 colour (palette line), bits 4-6 movement
;   0 hangs still, dips under weight   1 swings on a chain from its position
;   2 up and down   3 side to side along a wire   4 snaps off
; Its thread is painted down to the height XM_FindTie knows; the rest moves with
; it and is drawn here.
; ---------------------------------------------------------------------------
bau_dip		equ $30
bau_timer	equ $31
bau_tie		equ $32				; where the moving end of the thread begins
bau_angle	equ $34
BAU_CHAIN	equ 148				; length of the chain it swings on

Obj_Bauble:
		dispatch .index
.index:		dc.w	.init-.index,.main-.index,.fall-.index
.init:		setup	Bauble,24,120,4			; tall: its thread shows when it does not
		move.b	obSubtype(a0),d0
		andi.b	#3,d0
		move.b	d0,obFrame(a0)
		bsr	XM_FindTie
		move.w	d0,bau_tie(a0)
		bset	#6,obRender(a0)
		move.l	#XM_DrawHung,obMap(a0)
		moveq	#$70,d0
		and.b	obSubtype(a0),d0
		cmpi.b	#$10,d0
		bne	.main
		move.l	#XM_DrawSwung,obMap(a0)
		move.b	#80,obActWid(a0)
.main:
		bsr	XM_Mark
		moveq	#$70,d0
		and.b	obSubtype(a0),d0
		lsr.w	#3,d0
		move.w	.moves(pc,d0.w),d0
		jsr	.moves(pc,d0.w)
		; sink a little while stood on
		move.b	bau_dip(a0),d0
		tst.b	obSolid(a0)
		beq	.rise
		cmpi.b	#6,d0
		bhs	.dipped
		addq.b	#1,d0
		bra	.dipped
.rise:		tst.b	d0
		beq	.dipped
		subq.b	#1,d0
.dipped:	move.b	d0,bau_dip(a0)
		ext.w	d0
		add.w	d0,obY(a0)
		bsr	.top
		tst.b	obSolid(a0)
		beq	.show
		bsr	XM_Grip
.show:		display
.top:		moveq	#26,d1
		moveq	#24,d3
		lea	(XM_Dome24).l,a2
		bra	XM_Top
.moves:		dc.w	.still-.moves,.swing-.moves,.updown-.moves,.sideways-.moves,.snap-.moves
.still:		move.w	ob_homey(a0),obY(a0)
		rts
.swing:		move.w	(v_framecount).w,d0
		move.w	d0,d1
		add.w	d0,d0
		add.w	d1,d0
		lsr.w	#1,d0
		add.b	ob_homex(a0),d0			; neighbours out of step
		jsr	(CalcSine).l
		muls.w	#14,d0
		asr.w	#8,d0
		move.b	d0,bau_angle(a0)
		move.w	#BAU_CHAIN,d2
		bsr	XM_Polar
		add.w	ob_homex(a0),d0
		move.w	d0,obX(a0)
		add.w	ob_homey(a0),d1
		move.w	d1,obY(a0)
		rts
.updown:	move.w	(v_framecount).w,d0
		add.b	ob_homex+1(a0),d0
		moveq	#44,d2
		bsr	XM_Polar
		add.w	ob_homey(a0),d0
		move.w	d0,obY(a0)
		rts
.sideways:	move.w	(v_framecount).w,d0
		add.b	ob_homey+1(a0),d0
		moveq	#64,d2
		bsr	XM_Polar
		add.w	ob_homex(a0),d0
		move.w	d0,obX(a0)
		move.w	ob_homey(a0),obY(a0)
		rts
.snap:		move.w	ob_homey(a0),obY(a0)
		tst.b	bau_timer(a0)
		bne	.count
		tst.b	obSolid(a0)
		beq	.wait
		move.b	#36,bau_timer(a0)
		rts
.count:		subq.b	#1,bau_timer(a0)
		beq	.go
		moveq	#1,d0				; tremble
		and.b	bau_timer(a0),d0
		add.w	ob_homex(a0),d0
		move.w	d0,obX(a0)
.wait:		rts
.go:		addq.b	#2,obRoutine(a0)
		clr.w	obVelY(a0)
		move.w	#sfx_Switch,d0
		jmp	(QueueSound2).l
.fall:
		bsr	XM_Mark
		move.w	obY(a0),-(sp)
		jsr	(ObjectFall).l
		move.w	obY(a0),d0
		sub.w	(sp)+,d0
		add.w	d0,bau_tie(a0)			; its bit of thread comes along
		bsr	.top
		move.w	(v_screenposy).w,d0
		addi.w	#224+80,d0
		cmp.w	obY(a0),d0
		bge	.show
		bsr	XM_DropSonic
		jmp	(DeleteObject).l

; An ornament and the moving end of its thread.
XM_DrawHung:
		movem.w	d2-d3,-(sp)
		lea	(XMap_Bauble).l,a1
		bsr	XM_DrawFrame
		movem.w	(sp)+,d2-d3
		moveq	#28,d0
		move.w	bau_tie(a0),d1
		move.w	#TI_Bauble_thread+PAL2,d4
		bra	XM_DrawThread

; An ornament swinging on its chain.
XM_DrawSwung:
		lea	(XMap_Bauble).l,a1
		bsr	XM_DrawFrame
		move.b	bau_angle(a0),d0
		move.w	#TI_Bauble_link+PAL1,d1
		moveq	#12,d2
		move.l	#$05000000|((BAU_CHAIN-28)/12),d4
		bra	XM_DrawChain

; Draw frame obFrame(a0) of mapping a1 at d2/d3.
XM_DrawFrame:
		move.b	obRender(a0),d4
		moveq	#0,d1
		move.b	obFrame(a0),d1
		add.w	d1,d1
		adda.w	(a1,d1.w),a1
		moveq	#0,d1
		move.b	(a1)+,d1
		subq.w	#1,d1
		bmi	.none
		bra	XM_DrawPieces
.none:		rts

; ---------------------------------------------------------------------------
; GlassBauble - a clear ball with a monitor inside.  subtype = monitor type.
; ---------------------------------------------------------------------------
Obj_GlassBauble:
		dispatch .index
.index:		dc.w	.init-.index,.main-.index
.init:		bsr	XM_Opened
		beq	.fresh
		jmp	(DeleteObject).l
.fresh:		setup	Glass,28,32,3
		bset	#6,obRender(a0)
		move.l	#.draw,obMap(a0)
.main:		move.w	(v_framecount).w,d0		; sway very slightly
		add.b	ob_homex+1(a0),d0
		moveq	#2,d2
		bsr	XM_Polar
		add.w	ob_homex(a0),d0
		move.w	d0,obX(a0)
		moveq	#24,d1
		moveq	#24,d2
		bsr	XM_Touch
		bcc	.show
		cmpi.b	#id_Roll,obAnim(a1)
		bne	.show
		tst.w	obVelY(a1)			; bounce off it like a badnik
		bmi	.fromunder
		neg.w	obVelY(a1)
.fromunder:	move.l	#XMap_Glass,obMap(a0)
		lea	.pieces(pc),a2
		moveq	#8-1,d4
		bsr	XM_Burst
		move.w	#sfx_SSGlass,d0
		jsr	(QueueSound2).l
		moveq	#10,d0
		jsr	(AddPoints).l
		bra	XM_Reveal
.show:		display
.draw:		movem.l	d2-d3,-(sp)
		lea	(XMap_Glass).l,a1		; glass in front
		clr.b	obFrame(a0)
		bsr	XM_DrawFrame
		movem.l	(sp)+,d2-d3
		lea	(Map_Monitor).l,a1
		moveq	#2,d1
		add.b	obSubtype(a0),d1
		add.w	d1,d1
		adda.w	(a1,d1.w),a1
		moveq	#0,d1
		move.b	(a1)+,d1
		subq.w	#1,d1
		movea.w	#ArtTile_Monitor,a3
		moveq	#0,d4
		bra	XM_DrawPieces_Gfx
.pieces:	dc.b	FR_Glass_bit0,-14,-14,-28,-40
		dc.b	FR_Glass_bit1,14,-14,28,-44
		dc.b	FR_Glass_bit2,-18,2,-36,-16
		dc.b	FR_Glass_bit0,18,2,34,-20
		dc.b	FR_Glass_bit1,-12,16,-20,4
		dc.b	FR_Glass_bit2,12,16,22,0
		dc.b	FR_Glass_bit1,0,-20,6,-56
		dc.b	FR_Glass_bit0,0,18,-6,12

; ---------------------------------------------------------------------------
; LightBridge - a sagging string of big bulbs.  subtype = bulbs (each 16 wide);
; the object sits at its middle.  Bulbs light up as Sonic runs over them.
; bit 7: only there while the ribbon dynamo has charge
; ---------------------------------------------------------------------------
lb_push		equ $30				; how far the weight has settled (0-64)
lb_node		equ $31				; bulb he is on
lb_power	equ $32

Obj_LightBridge:
		dispatch .index
.index:		dc.w	.init-.index,.main-.index
.init:		setup	Bulbs,8,40,4
		bset	#6,obRender(a0)
		move.l	#.draw,obMap(a0)
		move.b	obSubtype(a0),d0
		andi.b	#$80,d0
		move.b	d0,lb_power(a0)
		andi.b	#$7F,obSubtype(a0)
		moveq	#0,d0
		move.b	obSubtype(a0),d0
		lsl.w	#3,d0
		move.b	d0,obActWid(a0)
.main:
		tst.b	lb_power(a0)
		beq	.powered
		tst.w	(xv_charge).w
		bne	.powered
		bsr	XM_DropSonic
		clr.b	lb_push(a0)
		display
.powered:
		lea	(v_player).w,a1
		moveq	#0,d1
		move.b	obActWid(a0),d1
		move.w	obX(a1),d0
		sub.w	obX(a0),d0
		add.w	d1,d0				; position along the string
		add.w	d1,d1
		tst.b	obSolid(a0)
		beq	.off
		btst	#3,obStatus(a1)
		beq	.forget
		btst	#1,obStatus(a1)
		bne	.leave
		cmp.w	d1,d0
		blo	.on
.leave:		bclr	#3,obStatus(a1)
.forget:	bclr	#3,obStatus(a0)
		clr.b	obSolid(a0)
		bra	.settle
.on:		lsr.w	#4,d0
		cmp.b	lb_node(a0),d0
		beq	.samebulb
		move.b	d0,lb_node(a0)
		moveq	#0,d2
		move.w	obInertia(a1),d2
		beq	.samebulb
		move.w	#sfx_Switch,d0			; a soft tick per bulb
		jsr	(QueueSound2).l
.samebulb:	cmpi.b	#64,lb_push(a0)
		bhs	.hold
		addq.b	#4,lb_push(a0)
.hold:		moveq	#0,d0
		move.b	lb_node(a0),d0
		bsr	.height
		add.w	obY(a0),d0
		subq.w	#8,d0
		moveq	#0,d1
		move.b	obHeight(a1),d1
		sub.w	d1,d0
		move.w	d0,obY(a1)
		display
.off:		cmp.w	d1,d0
		bhs	.settle
		tst.w	obVelY(a1)
		bmi	.settle
		tst.b	(f_playerctrl).w
		bmi	.settle
		cmpi.b	#6,obRoutine(a1)
		bhs	.settle
		lsr.w	#4,d0
		move.w	d0,d3
		bsr	.height
		add.w	obY(a0),d0
		subq.w	#8,d0				; top of that bulb
		moveq	#0,d2
		move.b	obHeight(a1),d2
		add.w	obY(a1),d2
		sub.w	d0,d2
		addq.w	#4,d2
		bmi	.settle
		moveq	#0,d1
		move.b	obVelY(a1),d1
		addi.w	#18,d1
		cmp.w	d1,d2
		bhi	.settle
		move.b	d3,lb_node(a0)
		jsr	(Solid_ResetFloor).l
		move.b	#2,obSolid(a0)
		bra	.hold
.settle:	tst.b	lb_push(a0)
		beq	.show
		subq.b	#4,lb_push(a0)
.show:		display

; d0 = bulb -> d0 = how far it hangs below the ends.  Keeps d3-d7.
.height:	movem.l	d3-d5,-(sp)
		moveq	#0,d5
		move.b	obSubtype(a0),d5		; n
		moveq	#0,d4
		move.b	lb_node(a0),d4			; loaded bulb i
		move.w	d0,d3				; j
		; resting curve: 28 * t * (1 - t)
		add.w	d0,d0
		addq.w	#1,d0
		move.w	d5,d1
		add.w	d1,d1
		sub.w	d0,d1
		mulu.w	d1,d0				; (2j+1)(2n-2j-1)
		mulu.w	#7,d0
		move.w	d5,d1
		mulu.w	d1,d1
		divu.w	d1,d0				; / n^2  -> up to 7
		move.w	d0,-(sp)
		tst.b	lb_push(a0)
		beq	.unloaded
		; depth under the weight grows towards the middle
		move.w	d4,d1
		addq.w	#1,d1
		move.w	d5,d2
		sub.w	d4,d2
		cmp.w	d2,d1
		bls	.nearer
		move.w	d2,d1
.nearer:	add.w	d1,d1
		addq.w	#2,d1				; pixels
		; share of it for bulb j: a quarter sine rising to bulb i from each end
		cmp.w	d4,d3
		bgt	.rightside
		addq.w	#1,d3
		addq.w	#1,d4
		bra	.share
.rightside:	sub.w	d5,d3
		neg.w	d3
		sub.w	d5,d4
		neg.w	d4
.share:		lsl.w	#6,d3
		ext.l	d3
		divu.w	d4,d3
		move.b	d3,d0
		move.w	d1,-(sp)
		jsr	(CalcSine).l
		muls.w	(sp)+,d0
		move.w	d0,d3				; pixels * 256
		moveq	#0,d0
		move.b	lb_push(a0),d0
		jsr	(CalcSine).l
		muls.w	d3,d0
		swap	d0
		add.w	(sp)+,d0
		bra	.heightdone
.unloaded:	move.w	(sp)+,d0
.heightdone:	movem.l	(sp)+,d3-d5
		rts

.draw:		moveq	#0,d6				; bulb number
		subi.w	#8,d2
		moveq	#0,d0
		move.b	obActWid(a0),d0
		sub.w	d0,d3
		move.w	d2,a1
.bulb:		cmpi.w	#$80-16,d3
		ble	.skip
		cmpi.w	#$80+320,d3
		bge	.drawn
		move.w	d6,d0
		movem.l	d3/a1,-(sp)
		bsr	.height
		movem.l	(sp)+,d3/a1
		move.w	a1,d2
		add.w	d0,d2
		moveq	#3,d0
		and.w	d6,d0
		add.w	d0,d0
		move.w	.colours(pc,d0.w),d0
		add.w	obGfx(a0),d0
		tst.b	lb_power(a0)
		beq	.steady
		move.w	(xv_charge).w,d1
		beq	.unlit				; dark and not solid
		cmpi.w	#70,d1
		bhs	.lit
		btst	#2,d1				; about to go out
		beq	.lit
		bra	.unlit
		; lit: under him, or on its turn in the twinkle
.steady:
		tst.b	obSolid(a0)
		beq	.twinkle
		moveq	#0,d1
		move.b	lb_node(a0),d1
		sub.w	d6,d1
		addq.w	#1,d1
		cmpi.w	#2,d1
		bls	.lit
.twinkle:	move.w	(v_framecount).w,d1
		lsr.w	#4,d1
		add.w	d6,d1
		andi.w	#3,d1
		bne	.unlit
.lit:		addq.w	#4,d0
.unlit:		move.w	#$0500,d1
		bsr	XM_PutSprite
.skip:		addi.w	#16,d3
		addq.w	#1,d6
		cmp.b	obSubtype(a0),d6
		blo	.bulb
.drawn:		rts
.colours:	dc.w	TI_Bulbs_dark+PAL1
		dc.w	TI_Bulbs_dark
		dc.w	TI_Bulbs_dark+PAL2
		dc.w	TI_Bulbs_gold+PAL1

; ---------------------------------------------------------------------------
; Bumper - a bauble that knocks Sonic away from its middle.
; subtype bit 0: drifts up and down
; ---------------------------------------------------------------------------
bum_tie		equ $32				; where the moving end of its thread begins

Obj_Bumper:
		dispatch .index
.index:		dc.w	.init-.index,.main-.index
.init:		setup	Bumper,20,110,3
		bset	#6,obRender(a0)
		move.l	#.draw,obMap(a0)
		bsr	XM_FindTie
		move.w	d0,bum_tie(a0)
.main:		btst	#0,obSubtype(a0)
		beq	.fixed
		move.w	(v_framecount).w,d0
		add.b	ob_homex+1(a0),d0
		moveq	#40,d2
		bsr	XM_Polar
		add.w	ob_homey(a0),d0
		move.w	d0,obY(a0)
.fixed:		tst.b	obTimeFrame(a0)
		beq	.ready
		subq.b	#1,obTimeFrame(a0)
		moveq	#0,d0
		btst	#2,obTimeFrame(a0)
		beq	.flash
		moveq	#1,d0
.flash:		move.b	d0,obFrame(a0)
.ready:		moveq	#17,d1
		moveq	#17,d2
		bsr	XM_Touch
		bcc	.show
		move.w	obX(a0),d1
		move.w	obY(a0),d2
		sub.w	obX(a1),d1
		sub.w	obY(a1),d2
		jsr	(CalcAngle).l
		jsr	(CalcSine).l
		move.w	#-$700,d3			; straight away from its middle
		move.w	d0,d2
		muls.w	d3,d1
		muls.w	d3,d2
		asr.l	#8,d1
		asr.l	#8,d2
		movem.w	d1-d2,obVelX(a1)
		andi.b	#$C7,obStatus(a1)		; off whatever he stood on or pushed
		bset	#1,obStatus(a1)
		clr.b	jumping(a1)
		move.b	#15,obTimeFrame(a0)
		move.w	#sfx_Bumper,d0
		jsr	(QueueSound2).l
		cmpi.b	#10,$30(a0)			; ten scoring hits each
		bhs	.show
		addq.b	#1,$30(a0)
		moveq	#1,d0
		jsr	(AddPoints).l
.show:		display
.draw:		movem.w	d2-d3,-(sp)
		lea	(XMap_Bumper).l,a1
		bsr	XM_DrawFrame
		movem.w	(sp)+,d2-d3
		btst	#0,obSubtype(a0)
		beq	.drawn
		moveq	#24,d0
		move.w	bum_tie(a0),d1
		move.w	#TI_Bumper_thread+PAL2,d4
		bra	XM_DrawThread
.drawn:		rts

; ---------------------------------------------------------------------------
; Grip - nothing to see: holds Sonic on an ornament that is painted scenery.
; It sits in the middle of the top; subtype = half the width it covers.
; ---------------------------------------------------------------------------
Obj_Grip:
		lea	(v_player).w,a1
		moveq	#%1010,d0			; in the air, or on some object
		and.b	obStatus(a1),d0
		bne	.no
		moveq	#0,d1
		move.b	obSubtype(a0),d1
		move.w	obX(a1),d0
		sub.w	obX(a0),d0
		add.w	d1,d0
		add.w	d1,d1
		cmp.w	d1,d0
		bhs	.no
		moveq	#8,d0
		add.b	obHeight(a1),d0
		add.w	obY(a1),d0
		sub.w	obY(a0),d0			; his feet are on it?
		cmpi.w	#24,d0
		blo	XM_Grip
.no:		rts
