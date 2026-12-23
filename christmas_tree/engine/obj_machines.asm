; ---------------------------------------------------------------------------
; Bell - rings when Sonic jumps into it and swaps the red and green parcels.
; ---------------------------------------------------------------------------
Obj_Bell:
		dispatch .index
.index:		dc.w	.init-.index,.main-.index
.init:		setup	Bell,28,28,3
.main:		moveq	#0,d0
		move.b	obTimeFrame(a0),d0
		beq	.quiet
		subq.b	#1,obTimeFrame(a0)
		lsr.w	#2,d0
		andi.w	#3,d0
		move.b	.frames(pc,d0.w),d1
		move.b	d1,d2
		andi.b	#1,d1
		move.b	d1,obFrame(a0)
		lsr.b	#1,d2
		andi.b	#$FE,obRender(a0)
		or.b	d2,obRender(a0)
		cmpi.b	#20,obTimeFrame(a0)		; not twice in one jump
		bhi	.show
.quiet:		moveq	#16,d1
		moveq	#18,d2
		bsr	XM_Touch
		bcc	.show
		btst	#1,obStatus(a1)
		beq	.show
		move.b	#64,obTimeFrame(a0)
		eori.b	#1,(xm_flags+62).w
		tst.w	obVelY(a1)
		bmi	.rung
		move.w	#-$680,obVelY(a1)
.rung:		move.b	#sfx_XmBell,d0
		jsr	(QueueSound2).l
		moveq	#FX_NOTE,d0
		bsr	XM_Effect
.show:		display
.frames:	dc.b	0,1,0,3

; ---------------------------------------------------------------------------
; Toggle - a parcel that is solid while the bell is on its colour.
; subtype bit 0: 0 red, 1 green
; ---------------------------------------------------------------------------
Obj_Toggle:
		dispatch .index
.index:		dc.w	.init-.index,.main-.index
.init:		setup	Toggle,16,16,4
.main:		moveq	#1,d0
		and.b	obSubtype(a0),d0
		moveq	#1,d1
		and.b	(xm_flags+62).w,d1
		cmp.b	d0,d1
		bne	.off
		add.b	d0,d0
		move.b	d0,obFrame(a0)
		moveq	#16,d1
		moveq	#16,d2
		bsr	XM_Solid
		tst.b	obSolid(a0)
		beq	.show
		bsr	XM_Grip
.show:		display
.off:		add.b	d0,d0
		addq.b	#1,d0
		move.b	d0,obFrame(a0)
		bsr	XM_DropSonic
		display

; ---------------------------------------------------------------------------
; Cookie - gingerbread that crumbles under Sonic and is baked anew later.
; ---------------------------------------------------------------------------
Obj_Cookie:
		dispatch .index
.index:		dc.w	.init-.index,.main-.index,.gone-.index
.init:		setup	Cookie,32,16,4
.main:		tst.b	$30(a0)
		bne	.going
		tst.b	obSolid(a0)
		beq	.stand
.going:		addq.b	#1,$30(a0)
		moveq	#0,d0
		move.b	$30(a0),d0
		subi.w	#26,d0
		bmi	.stand
		move.w	d0,d1
		andi.w	#7,d1
		bne	.stand
		lsr.w	#3,d0				; piece 0-3
		bne	.quiet
		move.w	d0,-(sp)
		move.w	#sfx_Collapse,d0
		jsr	(QueueSound2).l
		move.w	(sp)+,d0
.quiet:		move.b	d0,d1
		addq.b	#1,d1
		move.b	d1,obFrame(a0)
		move.w	d0,-(sp)
		addi.w	#FR_Cookie_part0,d0
		moveq	#0,d1
		moveq	#0,d2
		bsr	XM_Shard
		move.w	(sp)+,d0
		move.w	d0,d1
		lsl.w	#4,d1
		subi.w	#24,d1
		add.w	d1,obX(a1)
		cmpi.w	#3,d0
		bne	.stand
		bsr	XM_DropSonic
		addq.b	#2,obRoutine(a0)
		move.b	#150,$30(a0)
		rts
.stand:		moveq	#30,d1
		moveq	#1,d3
		bsr	XM_TopFlat
		display
.gone:		subq.b	#1,$30(a0)
		bne	.wait
		clr.b	obFrame(a0)
		move.b	#2,obRoutine(a0)
		moveq	#FX_POOF,d0
		bsr	XM_Effect
.wait:		rts

; ---------------------------------------------------------------------------
; Candle - grows out of a bough.
; subtype: bits 0-1  0 still, 1 up and down, 2 grows while stood on
;          bits 2-3  how far: 48, 96, 144, 192
;          bit 4     flame flickers on and off, bit 5 always burning
; ---------------------------------------------------------------------------
ca_rise		equ $30
ca_flame	equ $32				; 0 out, 1 small, 2 burning

Obj_Candle:
		dispatch .index
.index:		dc.w	.init-.index,.main-.index
.init:		setup	Candle,16,120,4
		bset	#6,obRender(a0)
		move.l	#.draw,obMap(a0)
.main:		moveq	#$0C,d3
		and.b	obSubtype(a0),d3
		lsr.w	#2,d3
		addq.w	#1,d3
		mulu.w	#48,d3				; reach
		moveq	#3,d0
		and.b	obSubtype(a0),d0
		beq	.placed
		subq.b	#1,d0
		bne	.lift
		move.w	(v_framecount).w,d0
		lsr.w	#1,d0
		add.b	ob_homex+1(a0),d0
		jsr	(CalcSine).l
		addi.w	#$100,d0
		mulu.w	d3,d0
		lsr.l	#8,d0
		lsr.l	#1,d0
		move.w	d0,ca_rise(a0)
		bra	.placed
.lift:		tst.b	obSolid(a0)
		beq	.melt
		cmp.w	ca_rise(a0),d3
		ble	.placed
		addq.w	#1,ca_rise(a0)
		moveq	#1,d0
		and.w	(v_framecount).w,d0
		add.w	d0,ca_rise(a0)
		moveq	#$1F,d0
		and.w	(v_framecount).w,d0
		bne	.placed
		moveq	#FX_SPARK,d0
		bsr	XM_Effect
		bra	.placed
.melt:		tst.w	ca_rise(a0)
		beq	.placed
		btst	#0,(v_framecount+1).w
		beq	.placed
		subq.w	#1,ca_rise(a0)
.placed:	move.w	ob_homey(a0),d0
		subi.w	#40,d0
		sub.w	ca_rise(a0),d0
		move.w	d0,obY(a0)
		; the flame
		moveq	#0,d1
		btst	#5,obSubtype(a0)
		beq	.maybe
		moveq	#2,d1
		bra	.flame
.maybe:		btst	#4,obSubtype(a0)
		beq	.flame
		move.w	(v_framecount).w,d0
		add.b	ob_homex(a0),d0
		add.b	ob_homex+1(a0),d0
		moveq	#2,d1
		cmpi.b	#112,d0
		blo	.flame
		moveq	#1,d1
		cmpi.b	#216,d0
		bhs	.flame
		cmpi.b	#128,d0
		blo	.flame
		moveq	#0,d1
.flame:		move.b	d1,ca_flame(a0)
		cmpi.b	#2,d1
		bne	.cold
		subi.w	#13,obY(a0)
		moveq	#5,d1
		moveq	#8,d2
		bsr	XM_Harm
		addi.w	#13,obY(a0)
.cold:		move.w	ca_rise(a0),d2			; a solid pillar down to the bough
		addi.w	#40,d2
		lsr.w	#1,d2
		move.w	d2,-(sp)
		add.w	d2,obY(a0)
		moveq	#14,d1
		bsr	XM_Solid
		move.w	(sp)+,d2
		sub.w	d2,obY(a0)
		tst.b	obSolid(a0)
		beq	.show
		bsr	XM_Grip
.show:		display
.draw:		movem.l	d2-d3,-(sp)
		lea	(XMap_Candle).l,a1
		moveq	#0,d1
		move.b	ca_flame(a0),d1
		beq	.wick
		moveq	#FR_Candle_flame_small,d0
		subq.b	#1,d1
		beq	.fire
		move.w	(v_framecount).w,d0
		lsr.w	#3,d0
		andi.w	#1,d0				; flame_a / flame_b
		bra	.fire
.wick:		moveq	#FR_Candle_wick,d0
.fire:		move.b	d0,obFrame(a0)
		subq.w	#4,d2
		bsr	XM_DrawFrame
		movem.l	(sp),d2-d3
		lea	(XMap_Candle).l,a1
		move.b	#FR_Candle_top,obFrame(a0)
		bsr	XM_DrawFrame
		movem.l	(sp)+,d2-d3
		move.w	ca_rise(a0),d6
		addi.w	#40+8+31,d6
		lsr.w	#5,d6
		subq.w	#1,d6
		addq.w	#2,d2
		subi.w	#12,d3
.wax:		move.w	#TI_Candle_wax+PAL1,d0
		add.w	obGfx(a0),d0
		move.w	#$0B00,d1
		bsr	XM_PutSprite
		addi.w	#32,d2
		dbf	d6,.wax
		rts

; ---------------------------------------------------------------------------
; Flake - icy plates turning around a big snowflake.
; subtype: bits 0-1 which of the four, bit 2 the hub, bits 4-5 radius
;          (56, 72, 88, 104), bit 6 turns the other way
; ---------------------------------------------------------------------------
Obj_Flake:
		dispatch .index
.index:		dc.w	.init-.index,.main-.index,.hub-.index
.init:		setup	Flake,24,28,4
		btst	#2,obSubtype(a0)
		beq	.plate
		move.b	#4,obRoutine(a0)
		move.b	#FR_Flake_hub,obFrame(a0)
		move.b	#5,obPriority(a0)
.hub:		display
.plate:		bset	#6,obRender(a0)
		move.l	#.draw,obMap(a0)
.main:		bsr	XM_Mark
		moveq	#$30,d2
		and.b	obSubtype(a0),d2
		addi.w	#56,d2
		move.w	(v_framecount).w,d0
		btst	#6,obSubtype(a0)
		beq	.way
		neg.w	d0
.way:		moveq	#3,d1
		and.b	obSubtype(a0),d1
		lsl.w	#6,d1
		add.w	d1,d0
		bsr	XM_Polar
		add.w	ob_homex(a0),d1
		move.w	d1,obX(a0)
		add.w	ob_homey(a0),d0
		move.w	d0,obY(a0)
		moveq	#23,d1
		moveq	#2,d3
		bsr	XM_TopFlat
		tst.b	obSolid(a0)
		beq	.show
		bsr	XM_Grip
.show:		display
.draw:		movem.l	d2-d3,-(sp)
		clr.b	obFrame(a0)
		lea	(XMap_Flake).l,a1
		bsr	XM_DrawFrame
		movem.l	(sp)+,d2-d3
		move.w	ob_homex(a0),d6			; three beads on the way to the hub
		sub.w	obX(a0),d6
		asr.w	#2,d6
		move.w	ob_homey(a0),d7
		sub.w	obY(a0),d7
		asr.w	#2,d7
		subq.w	#4,d2
		subq.w	#4,d3
		moveq	#3-1,d4
.bead:		add.w	d6,d3
		add.w	d7,d2
		move.w	#TI_Flake_dot+PAL2,d0
		add.w	obGfx(a0),d0
		moveq	#0,d1
		bsr	XM_PutSprite
		dbf	d4,.bead
		rts

; ---------------------------------------------------------------------------
; Seesaw - a candy stick over a gumdrop with a heavy golden ball on one end.
; Land on the raised end: the ball flies up and its return throws Sonic.
; subtype bit 0: the ball starts on the right
; ---------------------------------------------------------------------------
sw_tilt		equ $30				; -1 left end down, 1 right end down
sw_ballx	equ $32
sw_bally	equ $34				; long, pixels.fraction above the plank
sw_ballv	equ $38
sw_fly		equ $31

Obj_Seesaw:
		dispatch .index
.index:		dc.w	.init-.index,.main-.index
.init:		setup	Seesaw,56,120,4
		bset	#6,obRender(a0)
		move.l	#.draw,obMap(a0)
		moveq	#-1,d0
		btst	#0,obSubtype(a0)
		beq	.left
		neg.w	d0
.left:		move.b	d0,sw_tilt(a0)
		muls.w	#44,d0
		move.w	d0,sw_ballx(a0)
.main:		lea	(v_player).w,a1
		move.w	obVelY(a1),d6			; how hard he is coming down
		move.b	obSolid(a0),d5
		move.b	sw_tilt(a0),d4
		ext.w	d4
		muls.w	#46,d4				; 20 pixels over 112
		moveq	#52,d1
		moveq	#5,d3
		suba.l	a2,a2
		movem.w	d5-d6,-(sp)
		bsr	XM_TopSlope
		movem.w	(sp)+,d5-d6
		tst.b	sw_fly(a0)
		bne	.flying
		tst.b	obSolid(a0)
		beq	.show
		; which end is he on?  Only the raised one matters
		move.w	obX(a1),d0
		sub.w	obX(a0),d0
		moveq	#1,d1
		cmpi.w	#10,d0
		bgt	.end
		moveq	#-1,d1
		cmpi.w	#-10,d0
		bge	.show
.end:		cmp.b	sw_tilt(a0),d1
		beq	.show
		move.b	d1,sw_tilt(a0)
		st	sw_fly(a0)
		clr.l	sw_bally(a0)
		tst.b	d5
		beq	.landed
		moveq	#0,d6				; he walked over: a gentle toss
.landed:	asr.w	#1,d6
		addi.w	#$700,d6
		cmpi.w	#$B00,d6
		ble	.toss
		move.w	#$B00,d6
.toss:		move.w	d6,sw_ballv(a0)
		move.w	#sfx_Switch,d0
		jsr	(QueueSound2).l
		bra	.show
.flying:	move.w	sw_ballv(a0),d0
		subi.w	#$38,sw_ballv(a0)
		ext.l	d0
		asl.l	#8,d0
		add.l	d0,sw_bally(a0)
		bpl	.show
		; back down: tip over and throw him
		clr.b	sw_fly(a0)
		clr.l	sw_bally(a0)
		neg.b	sw_tilt(a0)
		move.w	#sfx_ChainStomp,d0
		jsr	(QueueSound2).l
		tst.b	obSolid(a0)
		beq	.show
		move.w	sw_ballv(a0),d0
		subi.w	#$680,d0			; high enough to clear the branch above
		cmpi.w	#-$1000,d0
		bge	.speed
		move.w	#-$1000,d0
.speed:		bsr	XM_Launch
		bclr	#3,obStatus(a0)
		clr.b	obSolid(a0)
		move.w	#sfx_Spring,d0
		jsr	(QueueSound2).l
.show:		display
.draw:		movem.l	d2-d3,-(sp)
		; the ball rests on its end of the plank
		move.w	sw_ballx(a0),d0
		add.w	d0,d3
		move.b	sw_tilt(a0),d1
		ext.w	d1
		muls.w	d1,d0
		muls.w	#46,d0
		asr.l	#8,d0
		add.w	d0,d2
		sub.w	sw_bally(a0),d2
		subi.w	#17,d2
		lea	(XMap_Seesaw).l,a1
		move.b	#FR_Seesaw_weight,obFrame(a0)
		bsr	XM_DrawFrame
		movem.l	(sp),d2-d3
		lea	(XMap_Seesaw).l,a1
		clr.b	obFrame(a0)
		andi.b	#$FE,obRender(a0)
		tst.b	sw_tilt(a0)
		bpl	.plank
		ori.b	#1,obRender(a0)
.plank:		bsr	XM_DrawFrame
		movem.l	(sp)+,d2-d3
		andi.b	#$FE,obRender(a0)
		lea	(XMap_Seesaw).l,a1
		move.b	#FR_Seesaw_gum,obFrame(a0)
		bra	XM_DrawFrame

; ---------------------------------------------------------------------------
; Wreck - a great silver ornament on a chain.  Run into it to set it swinging;
; fast enough, it knocks down gingerbread walls.
; subtype: chain length / 4
; ---------------------------------------------------------------------------
wr_angle	equ $30				; long: 256ths of a turn . fraction
wr_speed	equ $34				; long, per frame
wr_wait		equ $38
wr_len		equ $2E

Obj_Wreck:
		dispatch .index
.index:		dc.w	.init-.index,.main-.index
.init:		setup	Wreck,40,80,3
		bset	#6,obRender(a0)
		move.l	#.draw,obMap(a0)
		moveq	#0,d0
		move.b	obSubtype(a0),d0
		add.w	d0,d0
		add.w	d0,d0
		move.w	d0,wr_len(a0)
.main:		moveq	#0,d0
		move.b	wr_angle+1(a0),d0
		jsr	(CalcSine).l
		muls.w	#-18,d0				; a swing takes about 2.5 seconds
		add.l	d0,wr_speed(a0)
		move.l	wr_speed(a0),d0
		asr.l	#8,d0
		sub.l	d0,wr_speed(a0)
		move.l	wr_speed(a0),d0
		add.l	d0,wr_angle(a0)
		bsr	.place
		tst.b	wr_wait(a0)
		beq	.ready
		subq.b	#1,wr_wait(a0)
		bra	.walls
.ready:		moveq	#27,d1
		moveq	#27,d2
		bsr	XM_Touch
		bcc	.walls
		move.b	#24,wr_wait(a0)
		move.w	#sfx_HitBoss,d0
		jsr	(QueueSound2).l
		move.w	obVelX(a1),d0
		move.w	d0,d1
		bpl	.abs
		neg.w	d1
.abs:		cmpi.w	#$180,d1
		blo	.nudge
		move.w	#10430,d2			; his momentum goes into the ball
		ext.l	d2
		divu.w	wr_len(a0),d2
		muls.w	d0,d2
		add.l	d2,wr_speed(a0)
		asr.w	#2,d0
		neg.w	d0
		move.w	d0,obVelX(a1)
		move.w	d0,obInertia(a1)
		bra	.walls
.nudge:		move.w	#$300,d0			; it swung into him: a harmless shove
		move.w	obX(a1),d1
		cmp.w	obX(a0),d1
		bhs	.shove
		neg.w	d0
.shove:		move.w	d0,obVelX(a1)
		move.w	d0,obInertia(a1)
.walls:		lea	(v_lvlobjspace).w,a2
		moveq	#96-1,d5
.look:		cmpi.b	#OBJ_Wall,obID(a2)
		bne	.next
		move.w	obX(a2),d0
		sub.w	obX(a0),d0
		addi.w	#46,d0
		cmpi.w	#92,d0
		bhi	.next
		move.w	obY(a2),d0
		sub.w	obY(a0),d0
		addi.w	#76,d0
		cmpi.w	#152,d0
		bhi	.next
		move.l	wr_speed(a0),d0
		bpl	.fast
		neg.l	d0
.fast:		cmpi.l	#$E000,d0
		blo	.bounce
		st	$30(a2)				; crash!
		asr.w	wr_speed(a0)
		roxr.w	wr_speed+2(a0)
		bra	.next
.bounce:	neg.l	wr_speed(a0)
		move.l	wr_speed(a0),d0
		add.l	d0,wr_angle(a0)
		add.l	d0,wr_angle(a0)
.next:		lea	$40(a2),a2
		dbf	d5,.look
		display
.place:		moveq	#0,d0
		move.b	wr_angle+1(a0),d0
		move.w	wr_len(a0),d2
		bsr	XM_Polar
		add.w	ob_homex(a0),d0
		move.w	d0,obX(a0)
		add.w	ob_homey(a0),d1
		move.w	d1,obY(a0)
		rts
.draw:		clr.b	obFrame(a0)
		lea	(XMap_Wreck).l,a1
		bsr	XM_DrawFrame
		moveq	#0,d4
		move.w	wr_len(a0),d4			; down to the top of the ball
		subi.w	#32,d4
		lsr.w	#3,d4
		moveq	#8,d2
		move.b	wr_angle+1(a0),d0
		move.w	#TI_Wreck_link,d1
		bra	XM_DrawChain

; ---------------------------------------------------------------------------
; Wall - gingerbread bricks, too tough to roll through.  subtype: blocks high
; ---------------------------------------------------------------------------
Obj_Wall:
		dispatch .index
.index:		dc.w	.init-.index,.main-.index
.init:		setup	Wall,16,64,4
		bset	#6,obRender(a0)
		move.l	#.draw,obMap(a0)
.main:		tst.b	$30(a0)
		bne	.crash
		moveq	#16,d1
		moveq	#0,d2
		move.b	obSubtype(a0),d2
		lsl.w	#4,d2
		bsr	XM_Solid
		display
.crash:		bsr	XM_DropSonic
		move.w	#sfx_WallSmash,d0
		jsr	(QueueSound2).l
		move.w	#14,(xv_shake).w
		moveq	#100,d0
		jsr	(AddPoints).l
		move.l	#XMap_Wall,obMap(a0)
		moveq	#0,d6
		move.b	obSubtype(a0),d6
		add.w	d6,d6
		subq.w	#1,d6				; rows of two bricks
.row:		moveq	#1,d5
.brick:		moveq	#FR_Wall_chunk,d0
		move.w	d6,d1
		lsl.w	#6,d1
		addi.w	#$180,d1
		move.w	d6,d2
		neg.w	d2
		lsl.w	#6,d2
		subi.w	#$180,d2
		tst.w	d5
		beq	.back
		addi.w	#$100,d1
.back:		movem.w	d5-d6,-(sp)
		bsr	XM_Shard
		movem.w	(sp)+,d5-d6
		move.w	d6,d0
		lsl.w	#4,d0
		moveq	#0,d1
		move.b	obSubtype(a0),d1
		lsl.w	#4,d1
		sub.w	d1,d0
		addq.w	#8,d0
		sub.w	d0,obY(a1)
		move.w	d5,d0
		lsl.w	#4,d0
		subq.w	#8,d0
		add.w	d0,obX(a1)
		dbf	d5,.brick
		dbf	d6,.row
		jmp	(DeleteObject).l
.draw:		moveq	#0,d6
		move.b	obSubtype(a0),d6
		move.w	d6,d0
		lsl.w	#4,d0
		sub.w	d0,d2
		subi.w	#16,d3
		subq.w	#1,d6
.block:		move.w	#TI_Wall_block+PAL1,d0
		add.w	obGfx(a0),d0
		move.w	#$0F00,d1
		bsr	XM_PutSprite
		addi.w	#32,d2
		dbf	d6,.block
		rts

; ---------------------------------------------------------------------------
; Spool - a reel of ribbon.  Run on top of it:
;   subtype bits 0-6: it climbs up its ribbons, at most this * 8 pixels
;   subtype bit 7:    it stays put and charges the light bridges
; ---------------------------------------------------------------------------
sp_climb	equ $30				; long
sp_turn		equ $34

Obj_Spool:
		dispatch .index
.index:		dc.w	.init-.index,.main-.index
.init:		setup	Spool,32,30,4
.main:		bsr	XM_Mark
		lea	(v_player).w,a1
		moveq	#0,d5				; how fast it turns
		tst.b	obSolid(a0)
		beq	.free
		move.w	obInertia(a1),d5
		bpl	.abs
		neg.w	d5
.abs:		move.w	obX(a1),d0			; he runs on the spot
		sub.w	obX(a0),d0
		cmpi.w	#7,d0
		ble	.notright
		moveq	#7,d0
.notright:	cmpi.w	#-7,d0
		bge	.held
		moveq	#-7,d0
.held:		add.w	obX(a0),d0
		move.w	d0,obX(a1)
.free:		add.w	d5,sp_turn(a0)
		btst	#3,sp_turn(a0)
		sne	d0
		andi.b	#1,d0
		move.b	d0,obFrame(a0)
		btst	#7,obSubtype(a0)
		bne	.dynamo
		moveq	#0,d1
		cmpi.w	#$80,d5
		blo	.unwind
		move.w	d5,d1
		lsl.l	#6,d1				; a quarter of his speed
		bra	.wind
.unwind:	move.l	#-$8000,d1
.wind:		add.l	sp_climb(a0),d1
		bpl	.low
		moveq	#0,d1
.low:		moveq	#$7F,d0
		and.b	obSubtype(a0),d0
		lsl.w	#3,d0
		swap	d0
		clr.w	d0
		cmp.l	d0,d1
		ble	.high
		move.l	d0,d1
.high:		move.l	d1,sp_climb(a0)
		move.w	ob_homey(a0),d0
		sub.w	sp_climb(a0),d0
		move.w	d0,obY(a0)
		bra	.stand
.dynamo:	lsr.w	#8,d5				; up to 6 a frame against a loss of 1
		beq	.stand
		add.w	(xv_charge).w,d5
		cmpi.w	#XM_CHARGE_MAX,d5
		ble	.charged
		move.w	#XM_CHARGE_MAX,d5
.charged:	move.w	d5,(xv_charge).w
		moveq	#7,d0
		and.w	(v_framecount).w,d0
		bne	.stand
		moveq	#FX_SPARK,d0
		bsr	XM_Effect
.stand:		moveq	#27,d1
		moveq	#25,d3
		bsr	XM_TopFlat
		tst.b	obSolid(a0)
		beq	.show
		btst	#7,obSubtype(a0)
		bne	.show
		move.w	#1,(xv_carry).w
.show:		display
