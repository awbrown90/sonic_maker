; ---------------------------------------------------------------------------
; Hook - a candy cane on a pulley.  Jump at it to ride down a garland.
; subtype: entry in XM_Zips (dx, dy, length in pixels, 0)
; ---------------------------------------------------------------------------
hk_at		equ $30				; long: pixels along . fraction
hk_speed	equ $34
hk_wait		equ $36

Obj_Hook:
		dispatch .index
.index:		dc.w	.init-.index,.main-.index,.ride-.index,.back-.index
.init:		setup	Hook,16,48,1
.main:		addi.w	#30,obY(a0)
		moveq	#10,d1
		moveq	#14,d2
		bsr	XM_Touch
		scs	d3
		subi.w	#30,obY(a0)
		tst.b	d3
		beq	.show
		tst.b	(f_playerctrl).w
		bne	.show
		btst	#1,obStatus(a1)
		beq	.show
		bsr	XM_Seize
		move.b	#id_Spring,obAnim(a1)
		addq.b	#2,obRoutine(a0)
		clr.l	hk_at(a0)
		move.w	#$200,hk_speed(a0)
		move.w	#sfx_Switch,d0
		jsr	(QueueSound2).l
.show:		display
.ride:		lea	(v_player).w,a1
		cmpi.b	#4,obRoutine(a1)
		bhs	.lost
		cmpi.w	#$B00,hk_speed(a0)
		bge	.fast
		addi.w	#$18,hk_speed(a0)
.fast:		moveq	#0,d0
		move.w	hk_speed(a0),d0
		lsl.l	#8,d0
		add.l	d0,hk_at(a0)
		bsr	.place
		bhs	.end
		move.w	obX(a0),obX(a1)
		move.w	obY(a0),d0
		addi.w	#49,d0
		move.w	d0,obY(a1)
		move.b	#id_Spring,obAnim(a1)		; hanging on, all the way: by itself this
		move.b	#8,obTimeFrame(a1)		; pose would turn into running after a while
		move.w	#1,(xv_carry).w
		moveq	#15,d0
		and.w	(v_framecount).w,d0
		bne	.nospark
		moveq	#FX_SPARK,d0
		bsr	XM_Effect
.nospark:	moveq	#btnABC,d0
		and.b	(v_jpadpress1).w,d0
		beq	.show
		move.w	#-$580,d2
		bra	.release
.end:		move.w	#-$280,d2
.release:	lea	(v_player).w,a1
		move.w	hk_speed(a0),d1
		tst.w	(a2)
		bpl	.right
		neg.w	d1
.right:		bsr	XM_Release
		move.w	#sfx_Jump,d0
		jsr	(QueueSound2).l
.lost:		move.b	#6,obRoutine(a0)
		move.w	#70,hk_wait(a0)
		clr.b	(f_playerctrl).w
		display
.back:		tst.w	hk_wait(a0)
		beq	.rewind
		subq.w	#1,hk_wait(a0)
		display
.rewind:	subi.l	#$60000,hk_at(a0)
		bpl	.rolling
		clr.l	hk_at(a0)
		move.b	#2,obRoutine(a0)
.rolling:	bsr	.place
		display
; -> position from hk_at; a2 = path; flags hs = past the end
.place:		moveq	#0,d0
		move.b	obSubtype(a0),d0
		lsl.w	#3,d0
		lea	(XM_Zips).l,a2
		adda.w	d0,a2
		move.w	hk_at(a0),d0
		move.w	d0,d1
		muls.w	(a2),d0
		divs.w	4(a2),d0
		add.w	ob_homex(a0),d0
		move.w	d0,obX(a0)
		move.w	d1,d0
		muls.w	2(a2),d0
		divs.w	4(a2),d0
		add.w	ob_homey(a0),d0
		move.w	d0,obY(a0)
		cmp.w	4(a2),d1
		rts

; Take Sonic over for a ride: a1 = Sonic, standing size, no speed.
XM_Seize:
		move.b	#1,(f_playerctrl).w
		clr.l	obVelX(a1)
		clr.w	obInertia(a1)
		clr.b	obAngle(a1)
		clr.b	jumping(a1)
		bclr	#3,obStatus(a1)
		bclr	#4,obStatus(a1)
		bclr	#5,obStatus(a1)
		bclr	#2,obStatus(a1)
		beq	.tall
		move.b	#$13,obHeight(a1)
		move.b	#9,obWidth(a1)
		subq.w	#5,obY(a1)
.tall:		rts

; Let him go as a ball with speed d1, d2.
XM_Release:
		clr.b	(f_playerctrl).w
		move.w	d1,obVelX(a1)
		move.w	d1,obInertia(a1)
		move.w	d2,obVelY(a1)
		bset	#1,obStatus(a1)
		bset	#2,obStatus(a1)
		move.b	#$E,obHeight(a1)
		move.b	#7,obWidth(a1)
		move.b	#id_Roll,obAnim(a1)
		addq.w	#5,obY(a1)
		rts

; ---------------------------------------------------------------------------
; Helix - the ribbon around the trunk.  Touch its foot and Sonic runs up it,
; passing behind the trunk on every other pass.  Jumping gets off.
; subtype: entry in XM_Helices (axis x, start y, radius, climb per turn,
;          half turns, direction of the first pass 1/-1, 0, 0)
; ---------------------------------------------------------------------------
hx_angle	equ $30				; long: 256ths of a turn . fraction
hx_wait		equ $34

Obj_Helix:
		dispatch .index
.index:		dc.w	.init-.index,.main-.index,.ride-.index
.init:		move.b	#4,obRender(a0)
		move.b	#16,obActWid(a0)
		move.w	obX(a0),ob_homex(a0)
		move.w	obY(a0),ob_homey(a0)
		addq.b	#2,obRoutine(a0)
.main:		tst.w	hx_wait(a0)
		beq	.ready
		subq.w	#1,hx_wait(a0)
		rts
.ready:		moveq	#6,d1
		moveq	#20,d2
		bsr	XM_Touch
		bcc	.no
		tst.b	(f_playerctrl).w
		bne	.no
		bsr	.entry
		move.w	obInertia(a1),d0		; only when running onto it
		muls.w	10(a2),d0
		cmpi.l	#$100,d0
		blt	.no
		bsr	XM_Seize
		move.b	#id_Run,obAnim(a1)
		clr.l	hx_angle(a0)
		addq.b	#2,obRoutine(a0)
.no:		rts
.entry:		moveq	#0,d0
		move.b	obSubtype(a0),d0
		lsl.w	#4,d0
		lea	(XM_Helices).l,a2
		adda.w	d0,a2
		rts
.ride:		lea	(v_player).w,a1
		cmpi.b	#4,obRoutine(a1)
		bhs	.off
		bsr	.entry
		; 9 pixels a frame along the ribbon
		move.l	#375000,d0			; 9 * 256 / 2 pi * 1024
		divu.w	4(a2),d0
		ext.l	d0
		lsl.l	#6,d0
		add.l	d0,hx_angle(a0)
		move.w	hx_angle(a0),d3			; 256ths of a turn since the start
		move.w	8(a2),d0
		lsl.w	#7,d0
		cmp.w	d0,d3
		bhs	.top
		move.w	d3,d0
		subi.w	#64,d0
		move.w	4(a2),d2
		bsr	XM_Polar			; d0 across, d1 towards the viewer
		muls.w	10(a2),d0
		add.w	(a2),d0
		move.w	obX(a1),d4
		move.w	d0,obX(a1)
		sub.w	d0,d4				; facing
		bclr	#0,obStatus(a1)
		tst.w	d4
		ble	.right
		bset	#0,obStatus(a1)
.right:		move.w	d3,d0
		mulu.w	6(a2),d0
		lsr.l	#8,d0
		neg.w	d0
		add.w	2(a2),d0
		move.w	d0,obY(a1)
		move.w	d0,obY(a0)			; stay close, or it would be unloaded
		tst.w	d1
		smi	(xv_behind).w
		move.w	#$A00,obInertia(a1)
		move.b	#id_Run,obAnim(a1)
		move.w	#1,(xv_carry).w
		moveq	#7,d0
		and.w	(v_framecount).w,d0
		bne	.nospark
		jsr	(FindFreeObj).l
		bne	.nospark
		move.b	#OBJ_Effect,obID(a1)
		move.w	(v_player+obX).w,obX(a1)
		move.w	(v_player+obY).w,obY(a1)
		addi.w	#16,obY(a1)
		move.b	#FX_SPARK,obSubtype(a1)
.nospark:	moveq	#btnABC,d0
		and.b	(v_jpadpress1).w,d0
		beq	.no
		lea	(v_player).w,a1
		tst.b	(xv_behind).w			; only from the front
		bne	.no
		moveq	#0,d1
		move.b	(v_jpadhold1).w,d0
		btst	#bitL,d0
		beq	.notleft
		move.w	#-$400,d1
.notleft:	btst	#bitR,d0
		beq	.notright
		move.w	#$400,d1
.notright:	move.w	#-$680,d2
		bsr	XM_Release
		move.w	#sfx_Jump,d0
		jsr	(QueueSound2).l
		bra	.off
.top:		move.w	#$900,d1			; run off the end of it
		muls.w	10(a2),d1
		btst	#0,9(a2)			; an even number of passes ends where it began
		bne	.far
		neg.w	d1
.far:		clr.b	(f_playerctrl).w
		move.w	d1,obVelX(a1)
		move.w	d1,obInertia(a1)
		bset	#1,obStatus(a1)
.off:		clr.b	(xv_behind).w
		clr.b	(f_playerctrl).w
		move.b	#2,obRoutine(a0)
		move.w	#40,hx_wait(a0)
		move.w	ob_homey(a0),obY(a0)
		rts

; ---------------------------------------------------------------------------
; PathSwap - switches Sonic between the two sides of a loop as he crosses.
; subtype: bit 0 side after crossing rightwards, bit 1 side after crossing
;          leftwards, bit 4 a zone at the side of the loop: near it he is always
;          on the side in bit 0, bit 5 the foot of the loop: whoever runs in is
;          sped up until he is fast enough to get all the way round
; ---------------------------------------------------------------------------
ps_time		equ $32				; frame in which it last sped him up
XM_LOOP_RUN	equ 160				; it begins this far before the middle
XM_LOOP_SPEED	equ $900
XM_LOOP_KEEP	equ $500

Obj_PathSwap:
		lea	(v_player).w,a1
		btst	#5,obSubtype(a0)
		bne	.foot
		moveq	#0,d2
		btst	#4,obSubtype(a0)
		beq	.crossing
		move.w	obX(a1),d0
		sub.w	obX(a0),d0
		addi.w	#44,d0
		cmpi.w	#88,d0
		bhs	.no
		move.w	obY(a1),d0
		sub.w	obY(a0),d0
		addi.w	#112,d0
		cmpi.w	#176,d0
		bhs	.no
		bra	.rightwards
.crossing:	move.w	obX(a1),d0
		cmp.w	obX(a0),d0
		sge	d1				; now to the right of it?
		tst.b	obRoutine(a0)
		bne	.watch
		addq.b	#2,obRoutine(a0)
		move.b	d1,$30(a0)
		rts
.watch:		cmp.b	$30(a0),d1
		beq	.no
		move.b	d1,$30(a0)
		move.w	obY(a1),d0
		sub.w	obY(a0),d0
		addi.w	#64,d0
		cmpi.w	#128,d0
		bhs	.no
		moveq	#0,d2
		tst.b	d1
		bne	.rightwards
		moveq	#1,d2
.rightwards:	bclr	#6,obRender(a1)
		btst	d2,obSubtype(a0)
		beq	.no
		bset	#6,obRender(a1)
.no:		rts
.foot:		btst	#1,obStatus(a1)			; only on the ground
		bne	.no
		move.w	obX(a1),d0
		sub.w	obX(a0),d0
		move.w	obInertia(a1),d1
		moveq	#btnL,d2
		btst	#6,obRender(a1)
		beq	.in
		neg.w	d0				; from the right: all the other way round
		neg.w	d1
		moveq	#btnR,d2
.in:		tst.w	d1
		ble	.no
		and.b	(v_jpadhold2).w,d2		; he wants to stop
		bne	.no
		move.w	obY(a1),d3
		sub.w	obY(a0),d3
		cmpi.w	#8,d0
		ble	.runup
		cmpi.w	#128,d0				; on the way up he does not slow down
		bhs	.no				; too much, even when nothing is pressed
		addi.w	#216,d3
		cmpi.w	#256,d3
		bhs	.no
		cmpi.w	#XM_LOOP_KEEP,d1
		bge	.no
		move.w	#XM_LOOP_KEEP,d1
.store:		btst	#6,obRender(a1)
		beq	.rightward
		neg.w	d1
.rightward:	move.w	d1,obInertia(a1)
		rts
.runup:		cmpi.w	#-XM_LOOP_RUN,d0
		blt	.no
		addi.w	#40,d3
		cmpi.w	#80,d3
		bhs	.no
		cmpi.w	#XM_LOOP_SPEED,d1
		bge	.no
		addi.w	#$90,d1
		cmpi.w	#-16,d0				; not much ground left
		bge	.full
		cmpi.w	#XM_LOOP_SPEED,d1
		ble	.set
.full:		move.w	#XM_LOOP_SPEED,d1
.set:		bsr	.store
		move.w	(v_framecount).w,d0
		move.w	d0,d1
		sub.w	ps_time(a0),d1
		move.w	d0,ps_time(a0)
		cmpi.w	#90,d1
		blo	.no
		move.w	#sfx_Teleport,d0		; whoosh
		jmp	(QueueSound2).l

; ---------------------------------------------------------------------------
; Train - an engine and its wagons on a straight track.  It leaves when Sonic
; climbs aboard and backs up to the station once he has gone.
; subtype: 0 the engine, 1.. the wagons.  Track length: XM_TRACK
; ---------------------------------------------------------------------------
Obj_Train:
		dispatch .index
.index:		dc.w	.init-.index,.main-.index
.init:		tst.b	obSubtype(a0)
		bne	.wagon
		setup	Engine,48,40,3
		clr.l	(xv_trainpos).w			; the engine brings the timetable
		clr.w	(xv_trainspeed).w
		bra	.main
.wagon:		setup	Wagon,40,32,3
.main:		bsr	XM_Mark
		tst.b	obSubtype(a0)
		bne	.follow
		bsr	.drive
.follow:	move.w	ob_homex(a0),d0
		add.w	(xv_trainpos).w,d0
		move.w	d0,obX(a0)
		; joints in the rails
		move.w	d0,d1
		andi.w	#$3F,d1
		subq.w	#6,d1
		move.w	ob_homey(a0),d0
		tst.w	d1
		bpl	.smooth
		tst.w	(xv_trainspeed).w
		beq	.smooth
		subq.w	#1,d0
.smooth:	move.w	d0,obY(a0)
		move.w	(xv_trainpos).w,d0
		lsr.w	#3,d0
		andi.b	#1,d0
		move.b	d0,obFrame(a0)
		tst.b	obSubtype(a0)
		beq	.engine
		moveq	#36,d1
		moveq	#14,d3
		bsr	XM_TopFlat
		bra	.board
.engine:	moveq	#48,d1
		moveq	#32,d3
		move.w	#$7FFF,d4
		lea	(.profile).l,a2
		bsr	XM_TopSlope
.board:		tst.b	obSolid(a0)
		beq	.show
		tst.w	(xv_fling).w			; all change! he flies on without it
		beq	.stay
		clr.w	(xv_fling).w
		clr.w	(xv_aboard).w
		bsr	XM_DropSonic
		lea	(v_player).w,a1
		move.w	#$900,d1
		move.w	#-$300,d2
		bsr	XM_Release
		move.w	#sfx_Spring,d0
		jsr	(QueueSound2).l
		bra	.show
.stay:
		move.w	#2,(xv_aboard).w
		move.w	#1,(xv_carry).w
.show:		display
.drive:		tst.w	(xv_fling).w
		beq	.nofling
		subq.w	#1,(xv_fling).w
.nofling:	tst.w	(xv_aboard).w
		beq	.empty
		subq.w	#1,(xv_aboard).w
		cmpi.w	#XM_TRACK,(xv_trainpos).w
		blo	.go
		tst.w	(xv_trainspeed).w
		beq	.halt
		move.w	#2,(xv_fling).w			; into the buffers
		move.w	#12,(xv_shake).w
		move.w	#sfx_ChainStomp,d0
		jsr	(QueueSound2).l
		bra	.halt
.go:
		tst.w	(xv_trainspeed).w
		bne	.rolling
		move.b	#sfx_XmWhistle,d0
		jsr	(QueueSound2).l
.rolling:	cmpi.w	#$3C0,(xv_trainspeed).w
		bge	.move
		addi.w	#$10,(xv_trainspeed).w
		bra	.move
.halt:		clr.w	(xv_trainspeed).w
		rts
.empty:		tst.w	(xv_trainpos).w
		beq	.halt
		cmpi.w	#XM_TRACK,(xv_trainpos).w	; nobody aboard: finish the trip first
		bhs	.arrived
		tst.w	(xv_trainspeed).w
		bmi	.reverse
		bne	.move
.arrived:	move.w	(v_player+obX).w,d0
		sub.w	obX(a0),d0
		bpl	.dist
		neg.w	d0
.dist:		cmpi.w	#400,d0
		blo	.halt
		move.w	#-$10,(xv_trainspeed).w
.reverse:	cmpi.w	#-$600,(xv_trainspeed).w
		ble	.move
		subi.w	#$20,(xv_trainspeed).w
.move:		move.w	(xv_trainspeed).w,d0
		ext.l	d0
		asl.l	#8,d0
		add.l	d0,(xv_trainpos).w
		bpl	.running
		clr.l	(xv_trainpos).w
		clr.w	(xv_trainspeed).w
.running:	moveq	#15,d0
		and.w	(v_framecount).w,d0
		bne	.nosmoke
		moveq	#FX_SMOKE,d0
		bsr	XM_Effect
		addi.w	#22,obX(a1)
		subi.w	#40,obY(a1)
		moveq	#$10,d0
		and.w	(v_framecount).w,d0
		bne	.nosmoke
		move.b	#sfx_XmChuff,d0
		bsr	XM_PlaySfx
.nosmoke:	rts
.profile:	dc.b	0,0,0,0,0,0,0,0,0,0,8,14,13,12,7,0,0,0,0,0,10,22,26,32,34
		even
