; ---------------------------------------------------------------------------
; Spring - things that throw Sonic upwards.
; subtype: bit 0 look (0 jack-in-the-box, 1 springy bough), bit 4 strong,
; bit 5 adds sideways speed away from its facing, bit 6: a closed star box, the
; way back after a fall.  It opens once the lamppost with the number in bits 1-3
; (bit 7 adds 8) has been passed and sends Sonic up to the last lamppost.  The
; ordinary box on the ground does so too, from the third lamppost on.
; ---------------------------------------------------------------------------
Obj_Spring:
		dispatch .index
.index:		dc.w	.init-.index,.main-.index,.shot-.index,.closed-.index
.init:		btst	#0,obSubtype(a0)
		bne	.twig
		setup	Jack,24,40,4
		bra	.initdone
.twig:		setup	Twig,32,24,4
.initdone:	btst	#6,obSubtype(a0)
		beq	.main
		move.b	#6,obRoutine(a0)
		move.b	#FR_Jack_shut,obFrame(a0)
.closed:	moveq	#$0E,d0
		and.b	obSubtype(a0),d0
		lsr.b	#1,d0
		tst.b	obSubtype(a0)
		bpl	.number
		addq.b	#8,d0
.number:	cmp.b	(v_lastlamp).w,d0
		bhi	.wait
		move.b	#2,obRoutine(a0)
		clr.b	obFrame(a0)
.wait:		moveq	#20,d1				; run past it, or stand on it
		moveq	#14,d3
		bsr	XM_TopFlat
		display
.main:		moveq	#20,d1
		moveq	#14,d2
		btst	#0,obSubtype(a0)
		beq	.box
		moveq	#14,d1				; the bough whips up at a touch
		moveq	#8,d2
		bsr	XM_Touch
		bcc	.show
		btst	#1,obStatus(a1)			; or when he comes down on it
		beq	.launch
		tst.w	obVelY(a1)
		bmi	.show
		bra	.launch
.box:		btst	#6,obSubtype(a0)
		beq	.wall
		moveq	#14,d3
		bsr	XM_TopFlat
		bra	.check
.wall:		bsr	XM_Solid
.check:		tst.b	obSolid(a0)
		beq	.show
.launch:	btst	#6,obSubtype(a0)
		bne	.home
		cmpi.w	#XM_START_Y-160,obY(a0)		; on the ground
		blo	.throw
		cmpi.b	#3,(v_lastlamp).w
		blo	.throw
.home:		bsr	XM_StartFlight
		bclr	#3,obStatus(a0)
		clr.b	obSolid(a0)
		bra	.straight
.throw:		move.w	#-$A00,d0
		btst	#4,obSubtype(a0)
		beq	.weak
		move.w	#-$1000,d0
.weak:		bsr	XM_Launch
		bclr	#3,obStatus(a0)
		clr.b	obSolid(a0)
		btst	#5,obSubtype(a0)
		beq	.straight
		move.w	#$400,d0
		btst	#0,obStatus(a0)
		beq	.right
		neg.w	d0
.right:		move.w	d0,obVelX(a1)
.straight:	move.w	#sfx_Spring,d0
		jsr	(QueueSound2).l
		addq.b	#2,obRoutine(a0)
		clr.b	obTimeFrame(a0)
.shot:		addq.b	#1,obTimeFrame(a0)
		moveq	#0,d0
		move.b	obTimeFrame(a0),d0
		lsr.w	#2,d0
		move.b	.frames(pc,d0.w),d0
		bpl	.set
		move.b	#2,obRoutine(a0)
		moveq	#0,d0
.set:		move.b	d0,obFrame(a0)
.show:		display
.frames:	dc.b	1,2,2,1,2,1,0,1,0,-1
		even

; ---------------------------------------------------------------------------
; Drum - each bounce in a row goes higher.  The highest takes Sonic so far up
; that the drum is unloaded meanwhile, so the count lives with the flags.
; ---------------------------------------------------------------------------
dr_streak	equ xm_flags+59			; next entry of .power
dr_last		equ xm_flags+60			; word: frame of the last bounce

Obj_Drum:
		dispatch .index
.index:		dc.w	.init-.index,.main-.index
.init:		setup	Drum,36,28,4
.main:		tst.b	obTimeFrame(a0)
		beq	.still
		subq.b	#1,obTimeFrame(a0)
		moveq	#0,d0
		btst	#2,obTimeFrame(a0)
		beq	.skin
		moveq	#1,d0
.skin:		move.b	d0,obFrame(a0)
.still:		lea	(v_player).w,a1
		moveq	#32,d1
		moveq	#20,d2
		bsr	XM_Solid
		tst.b	obSolid(a0)
		beq	.show
		move.w	(v_framecount).w,d0
		sub.w	(dr_last).w,d0
		cmpi.w	#200,d0				; too long ago: start again
		bls	.inarow
		clr.b	(dr_streak).w
.inarow:	move.w	(v_framecount).w,(dr_last).w
		moveq	#0,d1
		move.b	(dr_streak).w,d1
		move.w	.power(pc,d1.w),d0
		bsr	XM_Launch
		bclr	#3,obStatus(a0)
		clr.b	obSolid(a0)
		cmpi.b	#4,(dr_streak).w
		bhs	.most
		addq.b	#2,(dr_streak).w
.most:		move.b	#20,obTimeFrame(a0)
		move.w	#sfx_Drum,d0
		jsr	(QueueSound2).l
.show:		display
.power:		dc.w	-$980,-$C80,-$1000

; ---------------------------------------------------------------------------
; PushGift - a present in the snow.  Lean on it and it moves along with Sonic;
; run into it and it slides ahead.  The button it reaches keeps it.
; ---------------------------------------------------------------------------
pg_locked	equ $30				; set by the button
pg_rest		equ $32				; its height on the button
PG_LEAN		equ $14000			; pixels per frame when pushed, 16.16

Obj_PushGift:
		dispatch .index
.index:		dc.w	.init-.index,.main-.index
.init:		setup	PushGift,28,24,3
		move.b	#16,obHeight(a0)
		move.b	#16,obWidth(a0)
.main:		bsr	XM_Mark
		tst.b	pg_locked(a0)
		beq	.free
		move.b	#FR_PushGift_set,obFrame(a0)	; up on to the button
		move.w	pg_rest(a0),d0
		cmp.w	obY(a0),d0
		bge	.near
		subq.w	#2,obY(a0)
		bra	.near
.free:		; slide and slow down
		move.w	obVelX(a0),d0
		beq	.fall
		ext.l	d0
		asl.l	#8,d0
		add.l	d0,obX(a0)
		moveq	#12,d1
		tst.w	obVelX(a0)
		bpl	.slowr
		neg.w	d1
.slowr:		sub.w	d1,obVelX(a0)
		move.w	obVelX(a0),d0
		eor.w	d1,d0
		bpl	.wall
		clr.w	obVelX(a0)
.wall:		moveq	#0,d3
		move.b	obWidth(a0),d3
		tst.w	obVelX(a0)
		bmi	.wallleft
		jsr	(ObjHitWallRight).l
		tst.w	d1
		bpl	.fall
		add.w	d1,obX(a0)
		bra	.bump
.wallleft:	not.w	d3
		jsr	(ObjHitWallLeft).l
		tst.w	d1
		bpl	.fall
		sub.w	d1,obX(a0)
.bump:		neg.w	obVelX(a0)
		asr	obVelX(a0)
.fall:		move.w	obVelY(a0),d0
		addi.w	#$38,obVelY(a0)
		ext.l	d0
		asl.l	#8,d0
		add.l	d0,obY(a0)
		jsr	(ObjFloorDist).l
		tst.w	d1
		bpl	.solid
		add.w	d1,obY(a0)
		cmpi.w	#$180,obVelY(a0)
		blt	.landed
		move.w	#sfx_Push,d0
		bsr	XM_PlaySfx
.landed:	clr.w	obVelY(a0)
.solid:		move.w	ob_homex(a0),d0			; pushed the wrong way: back it comes
		sub.w	obX(a0),d0
		cmpi.w	#44,d0
		blt	.near
		moveq	#FX_POOF,d0
		bsr	XM_Effect
		bsr	XM_DropSonic
		move.w	ob_homex(a0),obX(a0)
		move.w	ob_homey(a0),obY(a0)
		clr.l	obVelX(a0)
		moveq	#FX_POOF,d0
		bsr	XM_Effect
.near:		lea	(v_player).w,a1
		move.w	obVelX(a1),d6
		moveq	#16,d1
		moveq	#16,d2
		bsr	XM_Solid
		cmpi.w	#1,d4
		bne	.show
		tst.b	pg_locked(a0)
		bne	.show
		; pushed from the side: d6 = his speed on impact
		move.w	obX(a0),d0
		sub.w	obX(a1),d0
		move.w	d6,d1
		eor.w	d0,d1
		bmi	.show				; moving away
		move.w	d6,d1
		bpl	.abs
		neg.w	d1
.abs:		cmpi.w	#$300,d1
		blo	.shove
		move.w	d6,obVelX(a0)			; a real knock
		move.w	#sfx_Push,d0
		jsr	(QueueSound2).l
		bra	.show
.shove:		btst	#5,obStatus(a0)
		beq	.show
		move.l	#PG_LEAN,d1			; they move together, like the
		moveq	#$40,d2				; original's stone blocks
		tst.w	d0
		bpl	.shoved
		neg.l	d1
		neg.w	d2
.shoved:	move.w	obX+2(a0),obX+2(a1)		; in step to the fraction of a pixel
		add.l	d1,obX(a0)
		add.l	d1,obX(a1)
		clr.w	obVelX(a0)
		clr.w	obVelX(a1)
		move.w	d2,obInertia(a1)
		move.w	#sfx_Push,d0
		jsr	(QueueSound2).l
.show:		display

; ---------------------------------------------------------------------------
; Button - floor switch.  subtype: bits 0-5 flag, bit 6 stays down
; Pressed by Sonic or by a sliding present, which it catches.
; ---------------------------------------------------------------------------
Obj_Button:
		dispatch .index
.index:		dc.w	.init-.index,.main-.index
.init:		setup	Button,16,8,4
		moveq	#0,d0
		move.b	obRespawnNo(a0),d0
		move.b	d0,$31(a0)
.main:		moveq	#0,d6
		; a present within reach?
		lea	(v_lvlobjspace).w,a2
		moveq	#96-1,d5
.look:		cmpi.b	#OBJ_PushGift,obID(a2)
		bne	.next
		move.w	obX(a2),d0
		sub.w	obX(a0),d0
		addi.w	#12,d0
		cmpi.w	#24,d0
		bhi	.next
		move.w	obY(a2),d0
		sub.w	obY(a0),d0
		addi.w	#56,d0
		cmpi.w	#72,d0
		bhi	.next
		move.w	obX(a0),obX(a2)
		move.w	obY(a0),d0
		subi.w	#16,d0
		move.w	d0,pg_rest(a2)
		st	pg_locked(a2)
		clr.w	obVelX(a2)
		moveq	#1,d6
		bra	.found
.next:		lea	$40(a2),a2
		dbf	d5,.look
.found:		tst.b	d6
		bne	.press
		moveq	#14,d1
		moveq	#6,d3
		bsr	XM_TopFlat
		tst.b	obSolid(a0)
		sne	d6
.press:		moveq	#$3F,d0
		and.b	obSubtype(a0),d0
		lea	(xm_flags).w,a1
		adda.w	d0,a1
		tst.b	d6
		beq	.up
		tst.b	(a1)
		bne	.down
		move.b	#1,(a1)
		move.w	#sfx_Switch,d0
		jsr	(QueueSound2).l
.down:		move.b	#1,obFrame(a0)
		display
.up:		btst	#6,obSubtype(a0)
		bne	.held
		clr.b	(a1)
.held:		move.b	(a1),obFrame(a0)
		display

; ---------------------------------------------------------------------------
; Gate - candy-cane bars that rise when a flag is set.
; subtype: bits 0-5 flag.  64 tall, 32 wide.
; ---------------------------------------------------------------------------
Obj_Gate:
		dispatch .index
.index:		dc.w	.init-.index,.main-.index
.init:		setup	Gate,16,48,4
.main:		bsr	XM_Mark
		moveq	#$3F,d0
		and.b	obSubtype(a0),d0
		lea	(xm_flags).w,a1
		move.w	$30(a0),d1
		tst.b	(a1,d0.w)
		beq	.close
		cmpi.w	#80,d1
		bhs	.moved
		tst.w	d1
		bne	.opening
		move.w	#sfx_Rumbling,d0
		bsr	XM_PlaySfx
.opening:	addq.w	#4,d1
		bra	.moved
.close:		tst.w	d1
		beq	.moved
		subq.w	#1,d1
.moved:		move.w	d1,$30(a0)
		move.w	ob_homey(a0),d0
		sub.w	d1,d0
		move.w	d0,obY(a0)
		moveq	#14,d1
		moveq	#40,d2
		bsr	XM_Solid
		display

; ---------------------------------------------------------------------------
; SnowEgg - a snowman somebody built behind the last present.  He laughs when
; Sonic comes near.  One hit and he bursts, and out falls what he was hiding.
; subtype: what the monitor holds
; ---------------------------------------------------------------------------
Obj_SnowEgg:
		dispatch .index
.index:		dc.w	.init-.index,.main-.index
.init:		bsr	XM_Opened
		beq	.fresh
		jmp	(DeleteObject).l
.fresh:		setup	SnowEgg,36,40,4
.main:		bsr	XM_Where
		moveq	#0,d0
		cmpi.w	#110,d1
		bhi	.still
		move.w	(v_framecount).w,d0
		lsr.w	#3,d0
		andi.w	#1,d0
.still:		move.b	d0,obFrame(a0)
		moveq	#20,d1
		moveq	#30,d2
		bsr	XM_Touch
		bcc	.show
		cmpi.b	#id_Roll,obAnim(a1)
		bne	.show
		tst.w	obVelY(a1)			; bounce off him like a badnik
		bmi	.burst
		neg.w	obVelY(a1)
.burst:		lea	.pieces(pc),a2
		moveq	#9-1,d4
		bsr	XM_Burst
		move.w	#sfx_HitBoss,d0
		jsr	(QueueSound2).l
		moveq	#100,d0				; what the real one is worth
		jsr	(AddPoints).l
		bra	XM_Reveal
.show:		display
.pieces:	dc.b	FR_SnowEgg_tache,0,-12,4,-64
		dc.b	FR_SnowEgg_specs,0,-22,-10,-76
		dc.b	FR_SnowEgg_clod,-14,-20,-26,-44
		dc.b	FR_SnowEgg_clod,14,-20,24,-48
		dc.b	FR_SnowEgg_clod,-20,4,-38,-24
		dc.b	FR_SnowEgg_clod,20,4,36,-28
		dc.b	FR_SnowEgg_clod,-10,18,-18,-8
		dc.b	FR_SnowEgg_clod,10,18,20,-12
		dc.b	FR_SnowEgg_clod,0,0,-4,-52
		even

; ---------------------------------------------------------------------------
; The flight from a star box up to the last lamppost.  Sonic's own code and all
; collisions are off; XM_Flight moves him, once a frame, until he is there.
; ---------------------------------------------------------------------------
XM_StartFlight:
		lea	(v_player).w,a1
		move.w	#1,(xv_flight).w
		move.b	#$81,(f_playerctrl).w
		clr.w	obVelX(a1)
		move.w	#-$1000,obVelY(a1)		; nothing catches him on the way up
		move.w	#$800,obInertia(a1)
		andi.b	#$C7,obStatus(a1)
		ori.b	#6,obStatus(a1)			; in the air, as a ball
		move.b	#$E,obHeight(a1)
		move.b	#7,obWidth(a1)
		move.b	#id_Roll,obAnim(a1)
		move.b	#sfx_XmStar,d0
		jmp	(QueueSound2).l

XM_Flight:
		tst.w	(xv_flight).w
		beq	.no
		lea	(v_player).w,a1
		move.w	obY(a1),d1
		sub.w	(v_lamp_ypos).w,d1
		addi.w	#56,d1				; how far still to go
		ble	.there
		subi.w	#16,obY(a1)
		lsr.w	#4,d1
		addq.w	#1,d1				; in how many frames
		move.w	(v_lamp_xpos).w,d0
		sub.w	obX(a1),d0
		ext.l	d0
		lsl.l	#8,d0
		divs.w	d1,d0
		ext.l	d0
		lsl.l	#8,d0
		add.l	d0,obX(a1)
		moveq	#3,d0
		and.w	(v_framecount).w,d0
		bne	.no
		move.w	obX(a1),d1
		move.w	obY(a1),d2
		moveq	#OBJ_Effect,d0
		moveq	#FX_SPARK,d3
		bra	XM_ScenePut
.there:		clr.w	(xv_flight).w
		clr.b	(f_playerctrl).w
		clr.w	obInertia(a1)
		move.w	#-$180,obVelY(a1)
.no:		rts
