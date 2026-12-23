; ---------------------------------------------------------------------------
; Star - the goal.  Touching it lights the whole tree and ends the act.
; ---------------------------------------------------------------------------
Obj_Star:
		dispatch .index
.index:		dc.w	.init-.index,.main-.index,.lit-.index,.card-.index
.init:		setup	Star,40,40,3
.main:		move.w	(v_framecount).w,d0
		moveq	#4,d2
		bsr	XM_Polar
		add.w	ob_homey(a0),d0
		move.w	d0,obY(a0)
		moveq	#15,d0
		and.w	(v_framecount).w,d0
		bne	.nospark
		bsr	XM_StarSpark
.nospark:	tst.b	obSubtype(a0)			; title and ending: just shine
		bne	.show
		moveq	#24,d1
		moveq	#26,d2
		bsr	XM_Touch
		bcc	.show
		addq.b	#2,obRoutine(a0)
		move.w	#1,(xv_finale).w
		move.w	#$7FFF,(xv_glow).w
		clr.b	(f_timecount).w
		clr.b	(v_shoes).w
		clr.b	(v_invinc).w
		move.b	#1,(f_lockctrl).w
		clr.w	(v_jpadhold2).w
		clr.w	obInertia(a1)
		clr.w	obVelX(a1)
		move.w	#-$200,obVelY(a1)
		move.b	#sfx_XmStar,d0
		jsr	(QueueSound2).l
		move.w	#80,$30(a0)
		lea	.burst(pc),a2
		moveq	#8-1,d4
		move.w	obGfx(a0),-(sp)
		move.l	#XMap_Effects,obMap(a0)
		move.w	#TILE_Effects,obGfx(a0)
		bsr	XM_Burst
		move.l	#XMap_Star,obMap(a0)
		move.w	(sp)+,obGfx(a0)
.show:		display
.lit:		bsr	.admire
		tst.w	$30(a0)
		beq	.show
		subq.w	#1,$30(a0)
		bne	.show
		jsr	(GotThroughAct).l
		move.w	#XM_LIMIT_LEFT,(v_limitleft2).w	; that routine locks the screen to the right
		addq.b	#2,obRoutine(a0)
		; the climb takes minutes: a time bonus scaled to it
		moveq	#0,d0
		move.b	(v_timemin).w,d0
		add.w	d0,d0
		cmpi.b	#30,(v_timesec).w
		blo	.half
		addq.w	#1,d0
.half:		add.w	d0,d0
		move.w	.bonus(pc,d0.w),(v_timebonus).w
.card:		bsr	.admire
		; the results card has words of its own
		lea	(v_endcard).w,a1
		moveq	#7-1,d1
.element:	cmpi.l	#Map_Got,obMap(a1)
		bne	.other
		tst.b	$3C(a1)				; first time: below the star
		bne	.placed
		st	$3C(a1)
		addi.w	#46,obScreenY(a1)
.placed:
		move.b	obFrame(a1),d0
		cmpi.b	#1,d0
		bls	.words
		cmpi.b	#6,d0				; there is only one act
		bne	.other
		move.b	#2,obFrame(a1)
.words:		move.l	#XM_ResultWords,obMap(a1)
.other:		lea	object_size(a1),a1
		dbf	d1,.element
		display
.admire:	clr.w	(v_player+obInertia).w
		btst	#1,(v_player+obStatus).w
		bne	.falling
		move.b	#btnUp,(v_jpadhold2).w		; he looks up at it
.falling:	moveq	#3,d0
		and.w	(v_framecount).w,d0
		bne	.nofire
		bra	XM_StarSpark
.nofire:	rts
.bonus:		dc.w	5000,5000,5000,5000,5000,5000	; under 3:00
		dc.w	3000,2000,1000,800,600,500	; 3:00 to 6:00
		dc.w	400,300,200,200,100,100		; 6:00 to 9:00
		dc.w	50,50
.burst:		dc.b	FR_Effects_spark2,0,-30,0,-80
		dc.b	FR_Effects_spark2,20,-20,48,-60
		dc.b	FR_Effects_spark2,30,0,70,-24
		dc.b	FR_Effects_spark2,20,20,44,10
		dc.b	FR_Effects_spark2,0,30,0,30
		dc.b	FR_Effects_spark2,-20,20,-44,10
		dc.b	FR_Effects_spark2,-30,0,-70,-24
		dc.b	FR_Effects_spark2,-20,-20,-48,-60
		even

XM_ResultWords:	binclude "gen/results.bin"
		even

; A sparkle somewhere around the object.
XM_StarSpark:
		moveq	#FX_SPARK,d0
		bsr	XM_Effect
		jsr	(RandomNumber).l
		move.w	d0,d1
		andi.w	#$3F,d0
		subi.w	#$20,d0
		add.w	d0,obX(a1)
		lsr.w	#8,d1
		andi.w	#$3F,d1
		subi.w	#$20,d1
		add.w	d1,obY(a1)
		rts

; ---------------------------------------------------------------------------
; Sign - big lettering for the title and the ending, fixed to the screen.
; subtype: mapping frame of the Logo block; bit 7 blinks, bit 6 drops in,
; bit 5 the ending's lettering
; ---------------------------------------------------------------------------
Obj_Sign:
		tst.b	obRoutine(a0)
		bne	.go
		addq.b	#2,obRoutine(a0)
		btst	#5,obSubtype(a0)
		bne	.merry
		moveq	#ART_Logo,d0
		bsr	XM_NeedArt_D0
		move.l	#XMap_Logo,obMap(a0)
		bra	.font
.merry:		moveq	#ART_Merry,d0
		bsr	XM_NeedArt_D0
		move.l	#XMap_Merry,obMap(a0)
.font:		ori.w	#PRI,obGfx(a0)
		clr.b	obPriority(a0)
		move.b	obSubtype(a0),d0
		andi.b	#$1F,d0
		move.b	d0,obFrame(a0)
		move.w	obScreenY(a0),$30(a0)
		btst	#6,obSubtype(a0)
		beq	.go
		subi.w	#140,obScreenY(a0)
.go:		move.w	$30(a0),d0			; ease into place
		sub.w	obScreenY(a0),d0
		beq	.placed
		addq.w	#7,d0
		asr.w	#3,d0
		add.w	d0,obScreenY(a0)
.placed:	tst.b	obSubtype(a0)
		bpl	.show
		btst	#4,(v_framecount+1).w
		bne	.hide
.show:		display
.hide:		rts

Obj_Finale:	jmp	(DeleteObject).l
