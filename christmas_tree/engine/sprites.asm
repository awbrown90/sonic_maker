; ===========================================================================
; Sprite list builder.  Works like the original and adds two things: objects
; with bit 6 of their render flags set draw themselves through the routine in
; obMap, and the placed rings go in just behind Sonic.
; ===========================================================================

XM_BuildSprites:
		lea	(v_spritetablebuffer).w,a2
		moveq	#0,d5
		lea	(v_spritequeue).w,a4
		moveq	#0,d7
.layer:
		cmpi.w	#3,d7
		bne	.norings
		tst.w	(xv_ringn).w
		beq	.norings
		bsr	XM_DrawRings
.norings:
		tst.w	(a4)
		beq	.nextlayer
		moveq	#2,d6
.object:
		movea.w	(a4,d6.w),a0
		tst.b	obID(a0)
		beq	.skip
		bclr	#7,obRender(a0)
		move.b	obRender(a0),d4
		move.b	d4,d0
		andi.w	#$0C,d0
		beq	.screen
		moveq	#0,d0
		move.b	obActWid(a0),d0
		move.w	obX(a0),d3
		sub.w	(v_screenposx).w,d3
		move.w	d3,d1
		add.w	d0,d1
		bmi	.skip
		move.w	d3,d1
		sub.w	d0,d1
		cmpi.w	#320,d1
		bge	.skip
		addi.w	#$80,d3
		moveq	#32,d0
		btst	#4,d4
		beq	.height
		moveq	#0,d0
		move.b	obHeight(a0),d0
.height:	move.w	obY(a0),d2
		sub.w	(v_screenposy).w,d2
		move.w	d2,d1
		add.w	d0,d1
		bmi	.skip
		move.w	d2,d1
		sub.w	d0,d1
		cmpi.w	#224,d1
		bge	.skip
		addi.w	#$80,d2
		bra	.draw
.screen:	move.w	obScreenY(a0),d2
		move.w	obX(a0),d3
.draw:
		movea.l	obMap(a0),a1
		btst	#6,d4
		beq	.mapped
		cmpa.w	#v_player&$FFFF,a0		; for Sonic bit 6 is the loop flag
		beq	.mapped
		movem.l	d6-d7/a4,-(sp)
		jsr	(a1)
		movem.l	(sp)+,d6-d7/a4
		bra	.visible
.mapped:	moveq	#0,d1
		btst	#5,d4
		bne	.pieces
		move.b	obFrame(a0),d1
		add.b	d1,d1
		adda.w	(a1,d1.w),a1
		move.b	(a1)+,d1
		subq.b	#1,d1
		bmi	.visible
.pieces:	bsr	XM_DrawPieces
.visible:	bset	#7,obRender(a0)
.skip:		addq.w	#2,d6
		subq.w	#2,(a4)
		bne	.object
.nextlayer:	lea	$80(a4),a4
		addq.w	#1,d7
		cmpi.w	#8,d7
		blo	.layer
		bsr	XM_DrawSnow
		bsr	XM_InFront
		move.b	d5,(v_spritecount).w
		cmpi.b	#80,d5
		beq	.full
		clr.l	(a2)
		rts
.full:		clr.b	-5(a2)
		rts

; Around the ribbon the trunk is drawn in front of everything, so that it can
; hide Sonic on his way round the back.  At any other time all sprites there go
; in front of it.  a2 = end of the sprite list, d5 = sprites in it.
XM_InFront:
		tst.b	(xv_behind).w
		bne	.no
		tst.b	d5
		beq	.no
		lea	(XM_Helices).l,a1
		move.w	(a1),d0				; the ribbon's axis on the screen?
		sub.w	(v_screenposx).w,d0
		add.w	4(a1),d0
		move.w	4(a1),d1
		add.w	d1,d1
		addi.w	#320,d1
		cmp.w	d1,d0
		bhi	.no
		move.w	6(a1),d1			; from its foot up to its top
		mulu.w	8(a1),d1
		lsr.w	#1,d1
		move.w	2(a1),d0
		addi.w	#64,d0
		sub.w	(v_screenposy).w,d0
		bmi	.no
		addi.w	#224+128,d1
		cmp.w	d1,d0
		bhi	.no
		moveq	#0,d0
		move.b	d5,d0
		subq.w	#1,d0
		movea.l	a2,a1
.each:		subq.l	#8,a1
		ori.w	#PRI,4(a1)
		dbf	d0,.each
.no:		rts

; Draw a stock-format mapping: a1 = pieces, d1 = count - 1, d2/d3 = position
; (+128), d4 = render flags, obGfx(a0) = base tile.
XM_DrawPieces:
		movea.w	obGfx(a0),a3
XM_DrawPieces_Gfx:
		btst	#0,d4
		bne	.xflip
		btst	#1,d4
		bne	.yflip
.normal:	cmpi.b	#80,d5
		bhs	.return
		move.b	(a1)+,d0
		ext.w	d0
		add.w	d2,d0
		move.w	d0,(a2)+
		move.b	(a1)+,(a2)+
		addq.b	#1,d5
		move.b	d5,(a2)+
		move.b	(a1)+,d0
		lsl.w	#8,d0
		move.b	(a1)+,d0
		add.w	a3,d0
		move.w	d0,(a2)+
		move.b	(a1)+,d0
		ext.w	d0
		add.w	d3,d0
		andi.w	#$1FF,d0
		bne	.x1
		moveq	#1,d0
.x1:		move.w	d0,(a2)+
		dbf	d1,.normal
.return:	rts
.yflip:		cmpi.b	#80,d5
		bhs	.return
		bsr	.flippedy
		move.b	(a1)+,(a2)+
		addq.b	#1,d5
		move.b	d5,(a2)+
		move.b	(a1)+,d0
		lsl.w	#8,d0
		move.b	(a1)+,d0
		add.w	a3,d0
		eori.w	#VF,d0
		move.w	d0,(a2)+
		move.b	(a1)+,d0
		ext.w	d0
		add.w	d3,d0
		andi.w	#$1FF,d0
		bne	.x2
		moveq	#1,d0
.x2:		move.w	d0,(a2)+
		dbf	d1,.yflip
		rts
.flippedy:	move.b	(a1)+,d0
		move.b	(a1),d4
		ext.w	d0
		neg.w	d0
		lsl.b	#3,d4
		andi.w	#$18,d4
		addq.w	#8,d4
		sub.w	d4,d0
		add.w	d2,d0
		move.w	d0,(a2)+
		rts
.xflip:		btst	#1,d4
		bne	.xyflip
.xf:		cmpi.b	#80,d5
		bhs	.return
		move.b	(a1)+,d0
		ext.w	d0
		add.w	d2,d0
		move.w	d0,(a2)+
		move.b	(a1)+,d4
		move.b	d4,(a2)+
		addq.b	#1,d5
		move.b	d5,(a2)+
		move.b	(a1)+,d0
		lsl.w	#8,d0
		move.b	(a1)+,d0
		add.w	a3,d0
		eori.w	#HF,d0
		bsr	.flippedx
		dbf	d1,.xf
		rts
.flippedx:	move.w	d0,(a2)+
		move.b	(a1)+,d0
		ext.w	d0
		neg.w	d0
		add.b	d4,d4
		andi.w	#$18,d4
		addq.w	#8,d4
		sub.w	d4,d0
		add.w	d3,d0
		andi.w	#$1FF,d0
		bne	.x3
		moveq	#1,d0
.x3:		move.w	d0,(a2)+
		rts
.xyflip:	cmpi.b	#80,d5
		bhs	.return
		bsr	.flippedy
		move.b	(a1)+,d4
		move.b	d4,(a2)+
		addq.b	#1,d5
		move.b	d5,(a2)+
		move.b	(a1)+,d0
		lsl.w	#8,d0
		move.b	(a1)+,d0
		add.w	a3,d0
		eori.w	#HF|VF,d0
		bsr	.flippedx
		dbf	d1,.xyflip
		rts

; One sprite: d0 = tile word, d1 = size byte << 8, d2 = y + 128, d3 = x + 128
; (top left).  Skips sprites off screen.
XM_PutSprite:
		cmpi.w	#$80-32,d3
		bls	.off
		cmpi.w	#$80+320,d3
		bhs	.off
		cmpi.w	#$80-32,d2
		bls	.off
		cmpi.w	#$80+224,d2
		bhs	.off
		cmpi.b	#80,d5
		bhs	.off
		move.w	d2,(a2)+
		addq.b	#1,d5
		move.b	d5,d1
		move.w	d1,(a2)+
		move.w	d0,(a2)+
		move.w	d3,(a2)+
.off:		rts
