; ===========================================================================
; Camera
; ===========================================================================

XM_Camera_Snap:
		move.w	(v_player+obX).w,d0
		subi.w	#160,d0
		bsr	XM_ClampX
		move.w	d0,(v_screenposx).w
		move.w	(v_player+obY).w,d0
		subi.w	#96,d0
		bsr	XM_ClampY
		move.w	d0,(v_screenposy).w
		rts

XM_ClampX:	cmp.w	(v_limitleft2).w,d0
		bge	.left
		move.w	(v_limitleft2).w,d0
.left:		cmp.w	(v_limitright2).w,d0
		ble	.right
		move.w	(v_limitright2).w,d0
.right:		rts

XM_ClampY:	cmp.w	(v_limittop2).w,d0
		bge	.top
		move.w	(v_limittop2).w,d0
.top:		cmp.w	(v_limitbtm2).w,d0
		ble	.bottom
		move.w	(v_limitbtm2).w,d0
.bottom:	rts

; Same feel as the original: a 16 pixel dead zone sideways, a 64 pixel one in
; the air, 6 pixels per frame while walking and 16 at speed.
XM_Camera:
		tst.w	(xv_camlock).w
		bne	.done
		move.w	(v_player+obX).w,d0
		sub.w	(v_screenposx).w,d0
		subi.w	#144,d0
		bmi	.goleft
		subi.w	#16,d0
		bmi	.xdone
		cmpi.w	#16,d0
		ble	.movex
		moveq	#16,d0
		bra	.movex
.goleft:	cmpi.w	#-16,d0
		bge	.movex
		moveq	#-16,d0
.movex:		add.w	(v_screenposx).w,d0
		bsr	XM_ClampX
		move.w	d0,d1				; never more than the drawing can follow
		sub.w	(v_screenposx).w,d1
		cmpi.w	#16,d1
		ble	.notright
		moveq	#16,d1
.notright:	cmpi.w	#-16,d1
		bge	.notleft
		moveq	#-16,d1
.notleft:	add.w	d1,(v_screenposx).w
.xdone:
		move.w	(v_player+obY).w,d0
		sub.w	(v_screenposy).w,d0
		btst	#2,(v_player+obStatus).w
		beq	.notrolling
		subq.w	#5,d0
.notrolling:	sub.w	(v_lookshift).w,d0
		moveq	#16,d1
		btst	#1,(v_player+obStatus).w
		beq	.ground
		addi.w	#32,d0
		bmi	.movey
		subi.w	#64,d0
		bpl	.movey
		rts
.ground:
		cmpi.w	#$60,(v_lookshift).w
		beq	.normal
		moveq	#2,d1
		bra	.movey
.normal:	move.w	(v_player+obInertia).w,d2
		bpl	.abs
		neg.w	d2
.abs:		cmpi.w	#$800,d2
		bhs	.movey
		moveq	#6,d1
		tst.w	(xv_carry).w			; riding something: keep up with it
		beq	.movey
		moveq	#16,d1
.movey:		cmp.w	d1,d0
		ble	.notfast
		move.w	d1,d0
.notfast:	neg.w	d1
		cmp.w	d1,d0
		bge	.gooddy
		move.w	d1,d0
.gooddy:	add.w	(v_screenposy).w,d0
		bsr	XM_ClampY
		move.w	d0,(v_screenposy).w
.done:		clr.w	(xv_carry).w
		rts

; ---------------------------------------------------------------------------
; Background position, line scroll and vertical scroll for the next VBlank
; ---------------------------------------------------------------------------
XM_Camera_Background:
		addi.l	#$2000,(xv_cloud).w		; clouds drift an eighth of a pixel a frame
		moveq	#0,d0				; background y = camera y * XM_BG_SPAN / world
		move.w	(v_screenposy).w,d0
		mulu.w	#XM_BG_RATIO,d0
		swap	d0
		move.w	d0,(xv_bgpos).w

		move.w	(v_screenposy).w,d1
		move.w	(xv_shake).w,d3
		beq	.steady
		subq.w	#1,(xv_shake).w
		addq.w	#2,d1
		btst	#1,d3
		beq	.steady
		subq.w	#4,d1
		bpl	.steady
		moveq	#0,d1
.steady:
		move.w	d1,(v_scrposy_vdp).w
		move.w	d0,(v_bgscrposy_vdp).w
		move.w	d0,(v_bgscreenposy).w

		; one scroll value per background layer
		lea	(XM_LayerSpeed).l,a0
		lea	(xv_layers).w,a1
		move.w	(v_screenposx).w,d2
		move.w	(xv_cloud).w,d3
		moveq	#XM_LAYERS-1,d1
.layer:		move.w	(a0)+,d0
		mulu.w	d2,d0
		swap	d0
		move.w	(a0)+,d4			; drift multiplier
		muls.w	d3,d4
		add.w	d4,d0
		neg.w	d0
		move.w	d0,(a1)+
		dbf	d1,.layer

		lea	(v_hscrolltablebuffer).w,a1
		lea	(xv_layers).w,a2
		lea	(XM_BgLayers).l,a0
		move.w	(xv_bgpos).w,d0
		move.w	d0,d1
		lsr.w	#3,d0
		adda.w	d0,a0
		move.w	d2,d5
		neg.w	d5
		swap	d5				; foreground scroll in the high word
		not.w	d1
		andi.w	#7,d1				; lines left in the first row, minus one
		move.w	#224-1,d7
.band:		moveq	#0,d0
		move.b	(a0)+,d0
		move.w	(a2,d0.w),d5
		sub.w	d1,d7
.line:		move.l	d5,(a1)+
		dbf	d1,.line
		moveq	#7,d1
		subq.w	#1,d7
		bmi	.filled
		cmpi.w	#7,d7
		bhs	.band
		move.w	d7,d1
		bra	.band
.filled:	rts
