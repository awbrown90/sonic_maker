; ===========================================================================
; Badniks.  All use the original's touch responses: hit them rolling and they
; turn into an animal.
; ===========================================================================

; Follow the floor.  Returns with d1 = 0, or 1 at a ledge or steep wall.
XM_Walk:
		jsr	(SpeedToPos).l
		jsr	(ObjFloorDist).l
		cmpi.w	#-9,d1
		blt	.edge
		cmpi.w	#12,d1
		bge	.edge
		add.w	d1,obY(a0)
		moveq	#0,d1
		rts
.edge:		move.w	obVelX(a0),d1			; step back
		ext.l	d1
		asl.l	#8,d1
		sub.l	d1,obX(a0)
		moveq	#1,d1
		rts

; d0 = Sonic's x - mine, d1 = its size, d2 = his y - mine
XM_Where:
		move.w	(v_player+obX).w,d0
		sub.w	obX(a0),d0
		move.w	d0,d1
		bpl	.right
		neg.w	d1
.right:		move.w	(v_player+obY).w,d2
		sub.w	obY(a0),d2
		rts

; Turn to face d0 (art faces left: flip when it is positive).
XM_Face:
		andi.b	#$FE,obRender(a0)
		tst.w	d0
		bmi	.left
		ori.b	#1,obRender(a0)
.left:		rts

; ---------------------------------------------------------------------------
; Nutcracker - marches up and down and spits walnuts.
; subtype: pixels to march / 2 (0 = up to the edges)
; ---------------------------------------------------------------------------
nc_left		equ $30				; frames until it turns
nc_wait		equ $32

Obj_Nutcracker:
		dispatch .index
.index:		dc.w	.init-.index,.main-.index,.spit-.index
.init:		setup	Nutcracker,16,30,4
		move.b	#5,obColType(a0)
		move.w	#-$80,obVelX(a0)
		bsr	.patrol
.main:		moveq	#0,d0
		move.b	(v_framecount+1).w,d0
		lsr.w	#3,d0
		andi.w	#3,d0
		move.b	.steps(pc,d0.w),obFrame(a0)
		bsr	XM_Walk
		tst.w	d1
		bne	.turn
		subq.w	#1,nc_left(a0)
		bpl	.same
.turn:		neg.w	obVelX(a0)
		bsr	.patrol
.same:		tst.w	nc_wait(a0)
		beq	.look
		subq.w	#1,nc_wait(a0)
		bra	.show
.look:		bsr	XM_Where
		cmpi.w	#120,d1
		bhi	.show
		addi.w	#70,d2
		cmpi.w	#110,d2
		bhi	.show
		tst.b	obRender(a0)
		bpl	.show
		addq.b	#2,obRoutine(a0)
		move.b	#FR_Nutcracker_spit,obFrame(a0)
		move.w	#36,nc_wait(a0)
.show:		display
.steps:		dc.b	0,1,2,1
.patrol:	moveq	#0,d0
		move.b	obSubtype(a0),d0
		lsl.w	#2,d0
		bne	.set
		move.w	#$7FFF,d0
.set:		move.w	d0,nc_left(a0)
		rts
.spit:		subq.w	#1,nc_wait(a0)
		beq	.done
		cmpi.w	#20,nc_wait(a0)
		bne	.show
		bsr	XM_Where
		asl.w	#1,d0				; aim: about as far as he is
		move.w	d0,d1
		move.w	#-$380,d2
		moveq	#0,d3
		moveq	#FR_Nutcracker_nut,d0
		bsr	XM_Throw
		subq.w	#2,obY(a1)
		move.w	#sfx_Basaran,d0
		bsr	XM_PlaySfx
		display
.done:		move.b	#2,obRoutine(a0)
		move.w	#100,nc_wait(a0)
		display

; ---------------------------------------------------------------------------
; Bellbat - hangs from a bough like a bell, drops and swoops at Sonic.
; ---------------------------------------------------------------------------
Obj_Bellbat:
		dispatch .index
.index:		dc.w	.init-.index,.hang-.index,.drop-.index,.fly-.index
.init:		setup	Bellbat,32,20,3
		move.b	#$B,obColType(a0)
.hang:		bsr	XM_Where
		cmpi.w	#104,d1
		bhi	.show
		cmpi.w	#24,d2
		blt	.show
		cmpi.w	#190,d2
		bgt	.show
		addq.b	#2,obRoutine(a0)
		clr.w	obVelY(a0)
		move.b	#sfx_XmBell,d0
		bsr	XM_PlaySfx
.show:		display
.drop:		jsr	(SpeedToPos).l
		addi.w	#$18,obVelY(a0)
		move.b	#FR_Bellbat_up,obFrame(a0)
		bsr	XM_Where
		cmpi.w	#12,d2
		bgt	.show
		addq.b	#2,obRoutine(a0)
		move.w	obY(a0),$32(a0)
		move.w	#-$180,obVelX(a0)
		tst.w	d0
		bmi	.go
		neg.w	obVelX(a0)
.go:		display
.fly:		jsr	(SpeedToPos).l
		addq.b	#5,$30(a0)
		move.b	$30(a0),d0
		moveq	#10,d2
		bsr	XM_Polar
		add.w	$32(a0),d0
		move.w	d0,obY(a0)
		move.w	(v_framecount).w,d0
		lsr.w	#2,d0
		andi.b	#1,d0
		addq.b	#FR_Bellbat_up,d0
		move.b	d0,obFrame(a0)
		andi.b	#$F,d0
		tst.b	obRender(a0)
		bmi	.show
		addq.b	#1,$34(a0)			; off screen for a while: leave
		bpl	.show
		jmp	(DeleteObject).l

; ---------------------------------------------------------------------------
; Snowman - lobs snowballs.
; ---------------------------------------------------------------------------
Obj_Snowman:
		dispatch .index
.index:		dc.w	.init-.index,.main-.index
.init:		setup	Snowman,24,24,4
		move.b	#6,obColType(a0)
		move.b	#50,$30(a0)
.main:		bsr	XM_Where
		bsr	XM_Face
		clr.b	obFrame(a0)
		cmpi.w	#176,d1
		bhi	.show
		subq.b	#1,$30(a0)
		beq	.reload
		cmpi.b	#24,$30(a0)
		bhi	.show
		move.b	#FR_Snowman_throw,obFrame(a0)
		cmpi.b	#14,$30(a0)
		bne	.show
		move.w	d0,d1				; reaches him in about 50 frames
		add.w	d1,d1
		add.w	d1,d1
		add.w	d0,d1
		move.w	#-$320,d2
		moveq	#1,d3
		moveq	#FR_Snowman_ball,d0
		bsr	XM_Throw
		subi.w	#14,obY(a1)
		move.w	#sfx_Basaran,d0
		bsr	XM_PlaySfx
		bra	.show
.reload:	move.b	#90,$30(a0)
.show:		display

; ---------------------------------------------------------------------------
; Gingerman - you can't catch him: waits, then dashes at Sonic.
; ---------------------------------------------------------------------------
Obj_Gingerman:
		dispatch .index
.index:		dc.w	.init-.index,.wait-.index,.run-.index,.fall-.index
.init:		setup	Gingerman,16,19,4
		move.b	#5,obColType(a0)
.wait:		clr.b	obFrame(a0)
		moveq	#$20,d0				; waves from foot to foot
		and.w	(v_framecount).w,d0
		beq	.still
		move.b	#2,obFrame(a0)
.still:		bsr	XM_Where
		cmpi.w	#136,d1
		bhi	.show
		addi.w	#56,d2
		cmpi.w	#112,d2
		bhi	.show
		move.w	#-$240,obVelX(a0)
		tst.w	d0
		bmi	.go
		neg.w	obVelX(a0)
.go:		addq.b	#2,obRoutine(a0)
		move.b	#80,$30(a0)
.show:		display
.run:		bsr	.legs
		bsr	XM_Walk
		tst.w	d1
		bne	.leap
		subq.b	#1,$30(a0)
		bne	.show
		move.b	#2,obRoutine(a0)
		display
.leap:		addq.b	#2,obRoutine(a0)		; runs clean off the edge
		move.w	#-$300,obVelY(a0)
		display
.fall:		bsr	.legs
		jsr	(ObjectFall).l
		tst.w	obVelY(a0)
		bmi	.show
		jsr	(ObjFloorDist).l
		tst.w	d1
		bpl	.show
		add.w	d1,obY(a0)
		clr.w	obVelY(a0)
		move.b	#4,obRoutine(a0)
		display
.legs:		move.w	(v_framecount).w,d0
		lsr.w	#2,d0
		andi.w	#1,d0
		addq.b	#1,d0
		move.b	d0,obFrame(a0)
		move.w	obVelX(a0),d0
		bra	XM_Face

; ---------------------------------------------------------------------------
; Reinbuzz - flies a beat, stops above Sonic, lights its nose and fires.
; subtype: how far it flies each way / 4
; ---------------------------------------------------------------------------
Obj_Reinbuzz:
		dispatch .index
.index:		dc.w	.init-.index,.fly-.index,.aim-.index
.init:		setup	Reinbuzz,28,20,3
		move.b	#8,obColType(a0)
		move.w	#-$180,obVelX(a0)
.fly:		jsr	(SpeedToPos).l
		move.w	(v_framecount).w,d0
		add.w	d0,d0
		moveq	#5,d2
		bsr	XM_Polar
		add.w	ob_homey(a0),d0
		move.w	d0,obY(a0)
		move.w	(v_framecount).w,d0
		lsr.w	#1,d0
		andi.b	#1,d0
		move.b	d0,obFrame(a0)
		move.w	obX(a0),d0
		sub.w	ob_homex(a0),d0
		moveq	#0,d1
		move.b	obSubtype(a0),d1
		lsl.w	#2,d1
		cmp.w	d1,d0
		ble	.notright
		move.w	#-$180,obVelX(a0)
.notright:	neg.w	d1
		cmp.w	d1,d0
		bge	.notleft
		move.w	#$180,obVelX(a0)
.notleft:	move.w	obVelX(a0),d0
		bsr	XM_Face
		tst.w	$32(a0)
		beq	.look
		subq.w	#1,$32(a0)
		display
.look:		bsr	XM_Where
		cmpi.w	#88,d1
		bhi	.show
		cmpi.w	#16,d2
		blt	.show
		cmpi.w	#150,d2
		bgt	.show
		bsr	XM_Face
		addq.b	#2,obRoutine(a0)
		move.w	#50,$32(a0)
.show:		display
.aim:		move.b	#FR_Reinbuzz_aim,obFrame(a0)
		btst	#2,$33(a0)
		bne	.lit
		clr.b	obFrame(a0)
.lit:		subq.w	#1,$32(a0)
		beq	.done
		cmpi.w	#16,$32(a0)
		bne	.show
		move.w	#-$200,d1
		btst	#0,obRender(a0)
		beq	.left
		neg.w	d1
.left:		move.w	#$200,d2
		moveq	#2,d3
		moveq	#FR_Reinbuzz_shot0,d0
		bsr	XM_Throw
		moveq	#-22,d0
		tst.w	obVelX(a1)
		bmi	.nose
		neg.w	d0
.nose:		add.w	d0,obX(a1)
		move.w	#sfx_Electric,d0
		bsr	XM_PlaySfx
		display
.done:		move.b	#2,obRoutine(a0)
		move.w	#90,$32(a0)
		display

; ---------------------------------------------------------------------------
; Orbauble - a grumpy ornament with four spikes going round it.
; ---------------------------------------------------------------------------
Obj_Orbauble:
		dispatch .index
.index:		dc.w	.init-.index,.main-.index
.init:		setup	Orbauble,16,24,4
		move.b	#$B,obColType(a0)
		moveq	#4-1,d6
.spike:		jsr	(FindFreeObj).l
		bne	.main
		move.b	#OBJ_OrbSpike,obID(a1)
		move.w	a0,$30(a1)
		move.w	obGfx(a0),obGfx(a1)
		move.b	d6,d0
		lsl.b	#6,d0
		move.b	d0,obAngle(a1)
		move.w	obX(a0),obX(a1)
		move.w	obY(a0),obY(a1)
		dbf	d6,.spike
.main:		bsr	XM_Where
		cmpi.w	#160,d1
		bhi	.float
		moveq	#-$40,d1
		tst.w	d0
		bmi	.go
		neg.w	d1
.go:		move.w	d1,obVelX(a0)
		jsr	(SpeedToPos).l
.float:		move.w	(v_framecount).w,d0
		moveq	#8,d2
		bsr	XM_Polar
		add.w	ob_homey(a0),d0
		move.w	d0,obY(a0)
		display

Obj_OrbSpike:
		tst.b	obRoutine(a0)
		bne	.go
		addq.b	#2,obRoutine(a0)
		move.l	#XMap_Orbauble,obMap(a0)
		move.b	#FR_Orbauble_spike,obFrame(a0)
		move.b	#4,obRender(a0)
		move.b	#8,obActWid(a0)
		move.b	#3,obPriority(a0)
		move.b	#$98,obColType(a0)
.go:		movea.w	$30(a0),a1
		cmpi.b	#OBJ_Orbauble,obID(a1)
		bne	.gone
		addq.b	#2,obAngle(a0)
		move.b	obAngle(a0),d0
		moveq	#30,d2
		move.w	a1,-(sp)
		bsr	XM_Polar
		movea.w	(sp)+,a1
		add.w	obX(a1),d1
		move.w	d1,obX(a0)
		add.w	obY(a1),d0
		move.w	d0,obY(a0)
		display
.gone:		moveq	#FX_SPARK,d0
		bsr	XM_Effect
		jmp	(DeleteObject).l

; ---------------------------------------------------------------------------
; Icicle - shivers and falls when Sonic comes underneath.
; ---------------------------------------------------------------------------
Obj_Icicle:
		dispatch .index
.index:		dc.w	.init-.index,.hang-.index,.shake-.index,.fall-.index
.init:		setup	Icicle,8,16,3
		move.b	#$8B,obColType(a0)
.hang:		bsr	XM_Where
		cmpi.w	#36,d1
		bhi	.show
		tst.w	d2
		bmi	.show
		cmpi.w	#200,d2
		bhi	.show
		addq.b	#2,obRoutine(a0)
		move.b	#18,$30(a0)
.show:		display
.shake:		moveq	#1,d0
		and.b	$30(a0),d0
		add.w	ob_homex(a0),d0
		move.w	d0,obX(a0)
		subq.b	#1,$30(a0)
		bne	.show
		addq.b	#2,obRoutine(a0)
		display
.fall:		jsr	(ObjectFall).l
		jsr	(ObjFloorDist).l
		tst.w	d1
		bmi	.smash
		move.w	(v_screenposy).w,d0
		addi.w	#260,d0
		cmp.w	obY(a0),d0
		bge	.show
		jmp	(DeleteObject).l
.smash:		lea	.bits(pc),a2
		moveq	#4-1,d4
		bsr	XM_Burst
		move.w	#sfx_SSGlass,d0
		bsr	XM_PlaySfx
		jmp	(DeleteObject).l
.bits:		dc.b	FR_Icicle_bit,-4,6,-20,-34
		dc.b	FR_Icicle_bit,4,6,20,-38
		dc.b	FR_Icicle_bit,-2,0,-9,-50
		dc.b	FR_Icicle_bit,3,-4,8,-46
		even

; ---------------------------------------------------------------------------
; Holly - prickly leaves painted into the scenery.
; subtype: half its width / 4
; ---------------------------------------------------------------------------
Obj_Holly:
		moveq	#0,d1
		move.b	obSubtype(a0),d1
		lsl.w	#2,d1
		moveq	#8,d2
		bra	XM_Harm
