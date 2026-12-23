; ===========================================================================
; Shared object routines
; ===========================================================================

ob_oldx		equ $3A				; platform position last frame
ob_oldy		equ $3C
xm_art		equ $29				; number of the art copy it uses
ob_home		equ $2A				; long: spawn x,y (words)
ob_homex	equ $2A
ob_homey	equ $2C

; Common start-up: art block, mapping, size, priority, spawn position.
setup		macro	name,wide,high,prio
		bsr	XM_NeedArt
		move.l	#XMap_name,obMap(a0)
		ori.b	#$14,obRender(a0)
		move.b	#wide,obActWid(a0)
		move.b	#high,obHeight(a0)
		move.b	#prio,obPriority(a0)
		move.w	obX(a0),ob_homex(a0)
		move.w	obY(a0),ob_homey(a0)
		move.w	obX(a0),ob_oldx(a0)
		move.w	obY(a0),ob_oldy(a0)
		addq.b	#2,obRoutine(a0)
		endm

; Dispatch on obRoutine through a word table that follows.
dispatch	macro	table
		moveq	#0,d0
		move.b	obRoutine(a0),d0
		move.w	table(pc,d0.w),d0
		jmp	table(pc,d0.w)
		endm

display		macro
		jmp	(DisplaySprite).l
		endm

; Make sure this object's art is in VRAM (queued now, there within a frame or
; two) and point obGfx at it.  Which copy of the art it uses was decided when
; the act was built.
XM_NeedArt:
		moveq	#0,d0
		move.b	xm_art(a0),d0
XM_NeedArt_D0:
		movea.w	d0,a1
		adda.w	a1,a1
		adda.w	a1,a1
		adda.w	a1,a1
		adda.w	a1,a1
		adda.l	#XM_ArtTable,a1
		move.w	6(a1),obGfx(a0)
		lea	(xm_artstate).w,a1
		andi.w	#$FF,d0
		tst.b	(a1,d0.w)
		beq	.load
		rts
.load:		st	(a1,d0.w)
		movem.l	d3-d5/a2-a4,-(sp)
		lea	(XM_ArtTable).l,a2		; source, tiles, first tile, sharers
		lsl.w	#4,d0
		adda.w	d0,a2
		move.l	(a2)+,d1
		move.w	(a2)+,d2			; length in tiles
		move.w	(a2)+,d3			; VRAM tile
		movea.l	(a2)+,a3
.evict:		moveq	#0,d0				; blocks living in the same tiles are gone
		move.b	(a3)+,d0
		cmpi.b	#$FF,d0
		beq	.queue
		clr.b	(a1,d0.w)
		bra	.evict
.queue:		movea.w	(xv_artqp).w,a4
		lsr.l	#1,d1				; DMA counts words
		lsl.w	#5,d3
.piece:		cmpa.w	#(xm_artq+xm_artq_max*14)&$FFFF,a4
		bhs	.full
		moveq	#16,d4
		cmp.w	d4,d2
		bhs	.whole
		move.w	d2,d4
.whole:		sub.w	d4,d2
		move.w	d4,d5
		lsl.w	#4,d5				; words
		move.l	d1,d0
		swap	d5
		clr.w	d5
		lsl.l	#8,d5				; length low byte on top
		or.l	d5,d0
		movep.l	d0,3(a4)
		moveq	#0,d5
		cmpi.w	#16,d4				; 16 tiles = 256 words: low 0, high 1
		bne	.short
		moveq	#1,d5
.short:		move.b	d5,1(a4)
		move.w	d3,d5
		andi.w	#$3FFF,d5
		ori.w	#$4000,d5
		move.w	d5,10(a4)
		move.w	d3,d5
		rol.w	#2,d5
		andi.w	#3,d5
		ori.w	#$80,d5
		move.w	d5,12(a4)
		lea	14(a4),a4
		lsl.w	#4,d4
		add.l	d4,d1
		add.w	d4,d4
		add.w	d4,d3
		tst.w	d2
		bne	.piece
.full:		move.w	a4,(xv_artqp).w
		movem.l	(sp)+,d3-d5/a2-a4
		rts

; Remember where the object was before it moves (call first thing).
XM_Mark:
		move.w	obX(a0),ob_oldx(a0)
		move.w	obY(a0),ob_oldy(a0)
		rts

; ---------------------------------------------------------------------------
; Something to stand on, solid from above only.
; d1 = half width, d3 = height of the surface above obY.  With a2 nonzero the
; surface follows a profile: one byte per 2 pixels from the middle outwards,
; how far it has dropped.  obSolid is 2 while Sonic stands on it.
; XM_TopSlope takes a slope in d4 (256ths of a pixel per pixel), or d4 = $7FFF
; for a profile over the whole width, one byte per 4 pixels from the left.
; ---------------------------------------------------------------------------
XM_TopFlat:	suba.l	a2,a2
XM_Top:		moveq	#0,d4
XM_TopSlope:
		lea	(v_player).w,a1
		tst.b	obSolid(a0)
		beq	.landing
		btst	#3,obStatus(a1)
		beq	.forget
		btst	#1,obStatus(a1)
		bne	.leave
		move.w	obX(a0),d0			; carry him along
		sub.w	ob_oldx(a0),d0
		add.w	d0,obX(a1)
		move.w	obX(a1),d0
		sub.w	obX(a0),d0
		move.w	d0,d2
		add.w	d1,d0
		bmi	.leave
		add.w	d1,d1
		cmp.w	d1,d0
		bhs	.leave
		bsr	.surface
		moveq	#0,d2
		move.b	obHeight(a1),d2
		sub.w	d2,d0
		subq.w	#1,d0
		move.w	d0,obY(a1)
		rts
.leave:		bclr	#3,obStatus(a1)
.forget:	bclr	#3,obStatus(a0)
		clr.b	obSolid(a0)
		rts
.landing:
		tst.w	obVelY(a1)
		bmi	.no
		tst.b	(f_playerctrl).w
		bne	.no
		cmpi.b	#6,obRoutine(a1)
		bhs	.no
		move.w	obX(a1),d0
		sub.w	obX(a0),d0
		move.w	d0,d2
		add.w	d1,d0
		bmi	.no
		add.w	d1,d1
		cmp.w	d1,d0
		bhs	.no
		bsr	.surface
		moveq	#0,d2
		move.b	obHeight(a1),d2
		add.w	obY(a1),d2
		sub.w	d0,d2				; how deep his feet are
		addq.w	#4,d2
		bmi	.no
		moveq	#20,d1				; allow for both moving fast
		move.w	obVelY(a1),d3
		bpl	.falling
		moveq	#0,d3
.falling:	lsr.w	#8,d3
		add.w	d3,d1
		cmp.w	d1,d2
		bhi	.no
		btst	#1,obStatus(a1)			; walking past underneath the edge: only
		bne	.land				; step on if the feet are level
		cmpi.w	#9,d2
		bhi	.no
.land:		moveq	#0,d2
		move.b	obHeight(a1),d2
		sub.w	d2,d0
		subq.w	#1,d0
		move.w	d0,obY(a1)
		jsr	(Solid_ResetFloor).l
		move.b	#2,obSolid(a0)
.no:		rts
.surface:	; d2 = offset from the middle -> d0 = surface y
		move.w	obY(a0),d0
		sub.w	d3,d0
		tst.w	d4
		beq	.level
		cmpi.w	#$7FFF,d4
		beq	.table
		move.w	d2,d3
		muls.w	d4,d3
		asr.l	#8,d3
		add.w	d3,d0
		rts
.table:		lsr.w	#1,d1				; d1 was doubled above
		add.w	d1,d2
		add.w	d1,d1
		lsr.w	#2,d2
		moveq	#0,d3
		move.b	(a2,d2.w),d3
		add.w	d3,d0
		rts
.level:		cmpa.w	#0,a2
		beq	.flat
		tst.w	d2
		bpl	.right
		neg.w	d2
.right:		lsr.w	#1,d2
		moveq	#0,d3
		move.b	(a2,d2.w),d3
		add.w	d3,d0
.flat:		rts

; Solid all round.  d1 = half width, d2 = half height.
; Returns d4 = 0 nothing, 1 side, -1 top or bottom.
XM_Solid:
		addi.w	#11,d1
		move.w	d2,d3
		addq.w	#1,d3
		move.w	ob_oldx(a0),d4
		jmp	(SolidObject_NoRenderChk).l

; ---------------------------------------------------------------------------
; Hold Sonic on something small while he stands on it: he does not slide on when
; he lands, stops at once when no direction is pressed, and is eased away from
; the edge.
; ---------------------------------------------------------------------------
XM_Grip:
		lea	(v_player).w,a1
		move.w	(v_framecount).w,d0
		move.w	d0,d1
		sub.w	(xv_gripframe).w,d1
		move.w	d0,(xv_gripframe).w
		cmpi.w	#1,d1
		bls	.held
		move.w	#12,(xv_griptime).w		; he has just landed
.held:		move.w	obInertia(a1),d0
		tst.w	(xv_griptime).w
		beq	.steady
		subq.w	#1,(xv_griptime).w
		cmpi.w	#$80,d0
		ble	.notright
		move.w	#$80,d0
.notright:	cmpi.w	#-$80,d0
		bge	.steady
		move.w	#-$80,d0
.steady:	moveq	#btnL|btnR,d1
		and.b	(v_jpadhold2).w,d1
		bne	.walks
		move.w	d0,d1				; lose a quarter each frame
		asr.w	#2,d1
		sub.w	d1,d0
		move.w	obX(a1),d1
		sub.w	obX(a0),d1
		cmpi.w	#12,d1
		ble	.nottoofar
		subq.w	#1,obX(a1)
.nottoofar:	cmpi.w	#-12,d1
		bge	.walks
		addq.w	#1,obX(a1)
.walks:		move.w	d0,obInertia(a1)
		rts

; -> d0 = height at which the painted thread of the thing at (obX, obY) ends and
; its own begins (World.hung in build/world.py)
XM_FindTie:
		lea	(XM_Ties).l,a1
.look:		movem.w	(a1)+,d0-d2
		tst.w	d0
		bmi	.found				; the end of the list
		cmp.w	obX(a0),d0
		bne	.look
		cmp.w	obY(a0),d1
		bne	.look
.found:		move.w	d2,d0
		rts

; Draw the lower end of a thread: from world height d1 down to d0 pixels above
; the thing at d2/d3 (screen), with tile d4 of its art.
XM_DrawThread:
		add.w	obGfx(a0),d4
		move.w	d2,d6
		sub.w	d0,d6				; its lower end
		move.w	d1,d2
		sub.w	(v_screenposy).w,d2
		addi.w	#$80,d2
.piece:		cmp.w	d6,d2
		bge	.done
		move.w	d4,d0
		move.w	#$0100,d1
		bsr	XM_PutSprite
		addi.w	#16,d2
		bra	.piece
.done:		rts

; Draw a chain from (ob_homex, ob_homey) at angle d0 (0 = straight down) with
; tile d1 of this object's art, a link every d2 pixels.  d4 = links - 1, and in
; its upper half the size of one: $0000 (8x8) or $0500 (16x16).
XM_DrawChain:
		add.w	obGfx(a0),d1
		movea.w	d1,a3
		jsr	(CalcSine).l
		muls.w	d2,d0				; one step along it, 24.8
		muls.w	d2,d1
		movea.l	d0,a4
		movea.l	d1,a1
		moveq	#$80-4,d3
		cmpi.l	#$10000,d4
		blo	.small
		subq.w	#4,d3
.small:		move.w	ob_homex(a0),d6
		sub.w	(v_screenposx).w,d6
		add.w	d3,d6
		ext.l	d6
		asl.l	#8,d6
		move.w	ob_homey(a0),d7
		sub.w	(v_screenposy).w,d7
		add.w	d3,d7
		ext.l	d7
		asl.l	#8,d7
.link:		move.l	d6,d3
		asr.l	#8,d3
		move.l	d7,d2
		asr.l	#8,d2
		move.w	a3,d0
		move.l	d4,d1
		swap	d1
		bsr	XM_PutSprite
		add.l	a4,d6
		add.l	a1,d7
		dbf	d4,.link
		rts

; Is Sonic touching the box d1 x d2 (half sizes) around the object?
; Carry set = yes.  a1 = Sonic.
XM_Touch:
		lea	(v_player).w,a1
		tst.b	(f_playerctrl).w
		bmi	.no
		cmpi.b	#4,obRoutine(a1)
		bhs	.no
		move.w	obX(a1),d0
		sub.w	obX(a0),d0
		addq.w	#8,d1
		add.w	d1,d0
		add.w	d1,d1
		cmp.w	d1,d0
		bhs	.no
		moveq	#0,d0
		move.b	obHeight(a1),d0
		subq.w	#3,d0
		add.w	d0,d2
		move.w	obY(a1),d0
		sub.w	obY(a0),d0
		add.w	d2,d0
		add.w	d2,d2
		cmp.w	d2,d0
		rts
.no:		andi	#$FE,ccr
		rts

; Let go of anything standing on or pushing this object (before it vanishes).
XM_DropSonic:
		bclr	#5,obStatus(a0)
		beq	.nopush
		bclr	#5,(v_player+obStatus).w
.nopush:
		btst	#3,obStatus(a0)
		beq	.no
		lea	(v_player).w,a1
		bclr	#3,obStatus(a1)
		bclr	#3,obStatus(a0)
		bset	#1,obStatus(a1)
		clr.b	obSolid(a0)
.no:		rts

; Hurt Sonic if he is inside the box d1 x d2.
XM_Harm:
		bsr	XM_Touch
		bcc	.no
		tst.w	flashtime(a1)
		bne	.no
		tst.b	(v_invinc).w
		bne	.no
		move.l	a0,-(sp)
		movea.l	a0,a2
		movea.l	a1,a0
		jsr	(HurtSonic).l
		movea.l	(sp)+,a0
.no:		rts

; Throw something: d0 = frame, d1/d2 = speed, d3 = kind (0 heavy, 1 light, 2
; straight).  Uses this object's art.
XM_Throw:
		move.w	d0,-(sp)
		jsr	(FindFreeObj).l
		bne	.none
		move.b	#OBJ_Shot,obID(a1)
		move.w	obX(a0),obX(a1)
		move.w	obY(a0),obY(a1)
		move.l	obMap(a0),obMap(a1)
		move.w	obGfx(a0),obGfx(a1)
		move.b	1(sp),obFrame(a1)
		move.w	d1,obVelX(a1)
		move.w	d2,obVelY(a1)
		move.b	d3,obSubtype(a1)
		addq.w	#2,sp
		rts
.none:		lea	(xm_free).w,a1
		addq.w	#2,sp
		rts

Obj_Shot:
		tst.b	obRoutine(a0)
		bne	.go
		addq.b	#2,obRoutine(a0)
		move.b	#4,obRender(a0)
		move.b	#8,obActWid(a0)
		move.b	#5,obHeight(a0)
		move.b	#3,obPriority(a0)
		move.b	#$87,obColType(a0)
		move.b	obFrame(a0),$30(a0)
		bra	.show				; the first frame it is not drawn yet
.go:		tst.b	obRender(a0)
		bpl	.gone
		jsr	(SpeedToPos).l
		cmpi.b	#1,obSubtype(a0)
		bhi	.straight
		blo	.heavy
		addi.w	#$14,obVelY(a0)
		bra	.floor
.heavy:		addi.w	#$28,obVelY(a0)
.floor:		tst.w	obVelY(a0)
		bmi	.show
		jsr	(ObjFloorDist).l
		tst.w	d1
		bpl	.show
		moveq	#FX_POOF,d0
		bsr	XM_Effect
.gone:		jmp	(DeleteObject).l
.straight:	move.w	(v_framecount).w,d0
		lsr.w	#2,d0
		andi.b	#1,d0
		add.b	$30(a0),d0
		move.b	d0,obFrame(a0)
.show:		display

; Something with a monitor inside: was that opened before?  ne = yes
XM_Opened:
		moveq	#0,d0
		move.b	obRespawnNo(a0),d0
		lea	(v_objstate+2).w,a1
		btst	#0,(a1,d0.w)
		rts

; It is broken: turn into the monitor, which falls to whatever is below.
XM_Reveal:
		move.b	#id_Monitor,obID(a0)
		clr.b	obRoutine(a0)
		clr.b	obRender(a0)
		clr.w	obVelX(a0)
		move.w	#-$80,obVelY(a0)
		clr.b	obAnim(a0)
		move.b	#4,ob2ndRout(a0)
		rts

; Send Sonic flying with vertical speed d0 (negative = up).
XM_Launch:
		lea	(v_player).w,a1
		move.w	d0,obVelY(a1)
		bset	#1,obStatus(a1)
		bclr	#3,obStatus(a1)
		bclr	#5,obStatus(a1)
		clr.b	jumping(a1)
		move.b	#id_Spring,obAnim(a1)
		move.b	#2,obRoutine(a1)
		clr.w	(xv_carry).w
		rts

; Spawn a loose piece: d0 = mapping frame, d1 = x speed, d2 = y speed, using
; this object's art.  It falls and vanishes.  Keeps a0; returns a1.
XM_Shard:
		move.w	d0,-(sp)
		jsr	(FindFreeObj).l
		bne	.none
		move.b	#OBJ_Shard,obID(a1)
		move.w	obX(a0),obX(a1)
		move.w	obY(a0),obY(a1)
		move.l	obMap(a0),obMap(a1)
		move.w	obGfx(a0),obGfx(a1)
		move.w	(sp),d0
		move.b	d0,obFrame(a1)
		move.w	d1,obVelX(a1)
		move.w	d2,obVelY(a1)
		addq.w	#2,sp
		rts
.none:		lea	(xm_free).w,a1			; nowhere: callers may still write to it
		addq.w	#2,sp
		rts

; A burst of n shards from a table of (frame, dx, dy, xspeed/16, yspeed/16).
XM_Burst:	; a2 = table, d4 = count - 1
.next:		moveq	#0,d0
		move.b	(a2)+,d0
		move.b	(a2)+,d5
		move.b	(a2)+,d6
		move.b	(a2)+,d1
		ext.w	d1
		lsl.w	#4,d1
		move.b	(a2)+,d2
		ext.w	d2
		lsl.w	#4,d2
		bsr	XM_Shard
		ext.w	d5
		add.w	d5,obX(a1)
		ext.w	d6
		add.w	d6,obY(a1)
		dbf	d4,.next
		rts

Obj_Shard:
		tst.b	obRoutine(a0)
		bne	.go
		addq.b	#2,obRoutine(a0)
		move.b	#4,obRender(a0)
		move.b	#16,obActWid(a0)
		move.b	#1,obPriority(a0)
.go:		jsr	(ObjectFall).l
		move.w	(v_screenposy).w,d0
		addi.w	#224+32,d0
		cmp.w	obY(a0),d0
		blt	.gone
		tst.b	obRender(a0)
		bpl	.age
		clr.b	obTimeFrame(a0)
.age:		addq.b	#1,obTimeFrame(a0)
		cmpi.b	#30,obTimeFrame(a0)
		bhi	.gone
		display
.gone:		jmp	(DeleteObject).l

; Small effects: subtype picks a run of frames in the effects block.
; Spawned by XM_Effect with d0 = kind, at this object's position; returns a1.
XM_Effect:
		move.w	d0,-(sp)
		jsr	(FindFreeObj).l
		bne	.none
		move.b	#OBJ_Effect,obID(a1)
		move.w	obX(a0),obX(a1)
		move.w	obY(a0),obY(a1)
		move.w	(sp),d0
		move.b	d0,obSubtype(a1)
		addq.w	#2,sp
		rts
.none:		lea	(xm_free).w,a1			; callers may still move it
		addq.w	#2,sp
		rts

Obj_Effect:
		tst.b	obRoutine(a0)
		bne	.go
		addq.b	#2,obRoutine(a0)
		moveq	#ART_Effects,d0
		bsr	XM_NeedArt_D0
		move.l	#XMap_Effects,obMap(a0)
		move.b	#4,obRender(a0)
		move.b	#16,obActWid(a0)
		move.b	#1,obPriority(a0)
		moveq	#0,d0
		move.b	obSubtype(a0),d0
		add.w	d0,d0
		add.w	d0,d0
		lea	.kinds(pc,d0.w),a1
		move.b	(a1)+,obFrame(a0)
		move.b	(a1)+,$30(a0)			; last frame
		move.b	(a1)+,$31(a0)			; ticks per frame
		move.b	(a1)+,$32(a0)			; rise speed
		move.b	$31(a0),obTimeFrame(a0)
.go:		move.b	$32(a0),d0
		ext.w	d0
		ext.l	d0
		lsl.l	#8,d0
		lsl.l	#4,d0
		sub.l	d0,obY(a0)
		subq.b	#1,obTimeFrame(a0)
		bpl	.show
		move.b	$31(a0),obTimeFrame(a0)
		addq.b	#1,obFrame(a0)
		move.b	obFrame(a0),d0
		cmp.b	$30(a0),d0
		bls	.show
		jmp	(DeleteObject).l
.show:		display
.kinds:		; first frame, last frame, ticks, rise
		dc.b	FR_Effects_spark0,FR_Effects_spark3,4,0	; 0 sparkle
		dc.b	FR_Effects_puff0,FR_Effects_puff3,5,6		; 1 smoke puff
		dc.b	FR_Effects_poof0,FR_Effects_poof3,3,0		; 2 snow poof
		dc.b	FR_Effects_note0,FR_Effects_note1,14,12	; 3 music note
FX_SPARK	equ 0
FX_SMOKE	equ 1
FX_POOF		equ 2
FX_NOTE		equ 3

; d0 = angle (byte) -> d0 = sine * d2 / 256, d1 = cosine * d2 / 256
XM_Polar:
		move.w	d2,-(sp)
		jsr	(CalcSine).l
		move.w	(sp)+,d2
		muls.w	d2,d0
		asr.l	#8,d0
		muls.w	d2,d1
		asr.l	#8,d1
		rts

XM_PlaySfx:	; d0 = sound; only if the object is on screen
		tst.b	obRender(a0)
		bpl	.quiet
		jmp	(QueueSound2).l
.quiet:		rts
