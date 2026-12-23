; ===========================================================================
; Objects and rings
;
; The original loads objects from a list sorted by x, which suits levels a few
; screens tall.  Here both lists are sorted into 128x128 cells and every frame
; looks at the cells around the camera.
; ===========================================================================

LOAD_ROWS	equ 5
LOAD_COLS	equ 6
LOAD_Y		equ 204				; from the middle of the screen
UNLOAD_Y	equ 232

XM_ObjMan:
		move.w	(v_screenposx).w,d0
		subi.w	#128,d0
		andi.w	#$FF80,d0
		move.w	d0,(xv_loadx).w
		move.w	(v_screenposy).w,d0
		addi.w	#112,d0
		move.w	d0,(xv_loady).w

; --- look after what is loaded ---------------------------------------------
		lea	(xm_rec).w,a3
		lea	(v_objstate+3).w,a4		; each record owns one of the bytes stock
		moveq	#1,d6				; objects use to remember their state
.record:
		move.w	(a3),d5
		beq	.nextrecord
		subq.w	#1,d5
		lea	(xm_objstate).w,a2
		adda.w	d5,a2
		moveq	#0,d4
		move.w	d5,d4
		lsl.l	#3,d4
		lea	(XM_Objects).l,a5
		adda.l	d4,a5				; the object's entry
		move.b	(a4),d0				; persist its state
		movea.w	2(a3),a1
		tst.b	obID(a1)
		beq	.left
		cmp.b	obRespawnNo(a1),d6
		bne	.left
		; still alive (stock monitors and lampposts clear bit 7 all the same):
		; unload once its home and itself are both out of range
		ori.b	#$80,d0
		move.b	d0,(a2)
		move.w	(a5),d0
		bsr	XM_OutsideX
		bls	.homex
		move.w	obX(a1),d0
		bsr	XM_OutsideX
		bhi	.unload
.homex:
		move.w	2(a5),d0
		sub.w	(xv_loady).w,d0
		addi.w	#UNLOAD_Y,d0
		cmpi.w	#UNLOAD_Y*2,d0
		bls	.nextrecord
		move.w	obY(a1),d0
		sub.w	(xv_loady).w,d0
		addi.w	#UNLOAD_Y,d0
		cmpi.w	#UNLOAD_Y*2,d0
		bls	.nextrecord
.unload:
		btst	#3,obStatus(a1)			; never pull a platform from under Sonic
		bne	.nextrecord
		jsr	(DeleteChild).l
		bclr	#7,(a2)
.unloaded:	clr.w	(a3)
		bra	.nextrecord
.left:		move.b	d0,(a2)
		bpl	.unloaded			; it unloaded itself
		; destroyed on screen: stays gone, unless its home is off screen (it
		; deleted itself for leaving) or the entry asks to come back
		move.w	(a5),d0
		bsr	XM_OutsideX
		bhi	.forget
		move.w	2(a5),d0
		sub.w	(xv_loady).w,d0
		addi.w	#280,d0
		cmpi.w	#280*2,d0
		bhi	.forget
		btst	#0,7(a5)
		bne	.nextrecord			; returns when next seen: keep waiting
		clr.w	(a3)
		bra	.nextrecord
.forget:	bclr	#7,(a2)
		clr.w	(a3)
.nextrecord:
		addq.w	#4,a3
		addq.w	#1,a4
		addq.b	#1,d6
		cmpi.b	#xm_recs,d6
		bls	.record

; --- load what came into range ---------------------------------------------
		move.w	(xv_loady).w,d0
		subi.w	#256,d0				; two rows above the middle, two below
		bpl	.toprow
		moveq	#0,d0
.toprow:	lsr.w	#7,d0
		moveq	#XM_CELLS_X,d1
		mulu.w	d1,d0
		move.w	(xv_loadx).w,d1
		asr.w	#7,d1				; may be -1 at the left edge
		moveq	#LOAD_COLS-1,d7
		tst.w	d1
		bpl	.leftok
		moveq	#0,d1
		subq.w	#1,d7
.leftok:	add.w	d1,d0
		add.w	d0,d0
		lea	(XM_ObjCells).l,a3
		adda.w	d0,a3
		moveq	#LOAD_ROWS-1,d6
.row:		move.w	d7,d5
		movea.l	a3,a4
.cell:		move.w	(a4)+,d3
		move.w	(a4),d4
		sub.w	d3,d4
		beq	.nextcell
		subq.w	#1,d4
.entry:		lea	(xm_objstate).w,a2
		tst.b	(a2,d3.w)
		bmi	.nextentry
		bsr	XM_LoadObject
.nextentry:	addq.w	#1,d3
		dbf	d4,.entry
.nextcell:	dbf	d5,.cell
		lea	XM_CELLS_X*2(a3),a3
		cmpa.l	#XM_ObjCellsEnd,a3
		bhs	.done
		dbf	d6,.row
.done:		rts

XM_OutsideX:	; d0 = x -> flags: hi if outside the load window
		andi.w	#$FF80,d0
		sub.w	(xv_loadx).w,d0
		cmpi.w	#128+320+192,d0
		rts

XM_LoadObject:	; d3 = entry number; keeps d3-d7, a3-a4
		moveq	#0,d0
		move.w	d3,d0
		lsl.l	#3,d0
		lea	(XM_Objects).l,a5
		adda.l	d0,a5
		move.w	(a5),d0
		bsr	XM_OutsideX
		bhi	.no
		move.w	2(a5),d0
		sub.w	(xv_loady).w,d0
		addi.w	#LOAD_Y,d0
		cmpi.w	#LOAD_Y*2,d0
		bhi	.no
		lea	(xm_rec).w,a0			; free record
		moveq	#1,d2
.find:		tst.w	(a0)
		beq	.found
		addq.w	#4,a0
		addq.w	#1,d2
		cmpi.w	#xm_recs,d2
		bls	.find
.no:		rts
.found:		jsr	(FindFreeObj).l
		bne	.no
		move.w	d3,d0
		addq.w	#1,d0
		move.w	d0,(a0)+
		move.w	a1,(a0)
		bset	#7,(a2,d3.w)
		lea	(v_objstate+2).w,a0
		move.b	(a2,d3.w),(a0,d2.w)
		move.b	d2,obRespawnNo(a1)
		move.w	(a5),obX(a1)
		move.w	2(a5),obY(a1)
		move.b	4(a5),obID(a1)
		move.b	5(a5),obSubtype(a1)
		move.b	6(a5),d0
		move.b	d0,obRender(a1)
		move.b	d0,obStatus(a1)
		move.w	d3,xm_entry(a1)
		move.b	7(a5),d0
		lsr.b	#1,d0
		move.b	d0,xm_art(a1)
		rts

; ---------------------------------------------------------------------------
; Rings.  Placed rings are not objects: they are drawn and collected from the
; ring list (x, y; y with bit 15 set where scenery would hide the ring).  Rings lost after a hit are the original bouncing objects.
; ---------------------------------------------------------------------------
XM_CollectRings:
		cmpi.b	#4,(v_player+obRoutine).w
		bhs	.no
		cmpi.w	#90,(v_player+flashtime).w
		bhs	.no
		move.w	(v_player+obX).w,d2
		subi.w	#8+6,d2				; Sonic's left edge less the ring's half width
		move.w	(v_player+obY).w,d3
		moveq	#0,d5
		move.b	(v_player+obHeight).w,d5
		subq.b	#3,d5
		sub.w	d5,d3
		subq.w	#6,d3
		add.w	d5,d5
		addi.w	#12,d5
		move.w	d3,d0
		bmi	.no
		lsr.w	#7,d0
		moveq	#XM_CELLS_X,d1
		mulu.w	d1,d0
		move.w	d2,d1
		bmi	.no
		lsr.w	#7,d1
		add.w	d1,d0
		add.w	d0,d0
		lea	(XM_RingCells).l,a3
		adda.w	d0,a3
		bsr	.pair
		lea	XM_CELLS_X*2(a3),a3
.pair:		cmpa.l	#XM_RingCellsEnd,a3
		bhs	.no
		move.w	(a3),d0				; two neighbouring cells
		move.w	4(a3),d7
		sub.w	d0,d7
		beq	.no
		subq.w	#1,d7
		lea	(xm_ringstate).w,a2
		adda.w	d0,a2
		add.w	d0,d0
		add.w	d0,d0
		lea	(XM_Rings).l,a1
		adda.w	d0,a1
.ring:		move.w	(a1)+,d0
		move.w	(a1)+,d1
		andi.w	#$7FFF,d1
		tst.b	(a2)+
		bne	.next
		sub.w	d2,d0
		cmpi.w	#16+12,d0
		bhi	.next
		sub.w	d3,d1
		cmp.w	d5,d1
		bhi	.next
		move.b	#1,-1(a2)
		movem.l	d2-d7/a1-a3,-(sp)
		jsr	(CollectRing).l
		movem.l	(sp)+,d2-d7/a1-a3
.next:		dbf	d7,.ring
.no:		rts

; Called while sprites are being built: a2 = sprite list, d5 = sprites so far.
XM_DrawRings:
		movem.l	d6-d7/a4-a5,-(sp)
		move.w	(v_screenposy).w,d0
		subq.w	#8,d0
		bpl	.y
		moveq	#0,d0
.y:		lsr.w	#7,d0
		moveq	#XM_CELLS_X,d1
		mulu.w	d1,d0
		move.w	(v_screenposx).w,d1
		subq.w	#8,d1
		bpl	.x
		moveq	#0,d1
.x:		lsr.w	#7,d1
		add.w	d1,d0
		add.w	d0,d0
		lea	(XM_RingCells).l,a3
		adda.w	d0,a3
		moveq	#3-1,d6
.row:		move.w	(a3),d0
		move.w	8(a3),d7			; four cells in one go
		sub.w	d0,d7
		beq	.nextrow
		subq.w	#1,d7
		lea	(xm_ringstate).w,a5
		adda.w	d0,a5
		add.w	d0,d0
		add.w	d0,d0
		lea	(XM_Rings).l,a4
		adda.w	d0,a4
.ring:		move.w	(a4)+,d3
		move.w	(a4)+,d2			; bit 15: in front of high scenery
		bclr	#31,d7
		bclr	#15,d2
		beq	.plain
		bset	#31,d7
.plain:
		move.b	(a5)+,d1
		cmpi.b	#$FF,d1
		beq	.next
		sub.w	(v_screenposx).w,d3
		addi.w	#$80-8,d3
		cmpi.w	#$80-16,d3
		bls	.offscreen
		cmpi.w	#$80+320,d3
		bhs	.offscreen
		sub.w	(v_screenposy).w,d2
		addi.w	#$80-8,d2
		cmpi.w	#$80-16,d2
		bls	.offscreen
		cmpi.w	#$80+224,d2
		bhs	.offscreen
		cmpi.b	#80,d5
		bhs	.next
		moveq	#0,d0
		tst.b	d1
		bne	.sparkle
		move.b	(v_ani1_frame).w,d0
		bra	.put
.sparkle:	addq.b	#1,-1(a5)
		move.b	d1,d0
		lsr.b	#2,d0
		addq.b	#4,d0
		cmpi.b	#8,d0
		blo	.put
		move.b	#$FF,-1(a5)
		bra	.next
.put:		add.w	d0,d0
		add.w	d0,d0
		move.w	d2,(a2)+
		addq.b	#1,d5
		move.b	.size(pc,d0.w),(a2)+
		move.b	d5,(a2)+
		move.w	.size+2(pc,d0.w),d1
		btst	#31,d7
		beq	.low
		ori.w	#$8000,d1
.low:		move.w	d1,(a2)+
		moveq	#0,d1
		move.b	.size+1(pc,d0.w),d1
		add.w	d1,d3
		move.w	d3,(a2)+
.next:		dbf	d7,.ring
.nextrow:	lea	XM_CELLS_X*2(a3),a3
		cmpa.l	#XM_RingCellsEnd,a3
		bhs	.done
		dbf	d6,.row
.done:		movem.l	(sp)+,d6-d7/a4-a5
		rts
.offscreen:	tst.b	d1
		beq	.next
		move.b	#$FF,-1(a5)			; sparkles do not wait for the camera
		bra	.next
.size:		; size, x offset, tile
		dc.b $05,0
		dc.w ArtTile_Ring+0+PAL1
		dc.b $05,0
		dc.w ArtTile_Ring+4+PAL1
		dc.b $01,4
		dc.w ArtTile_Ring+8+PAL1
		dc.b $05,0
		dc.w ArtTile_Ring+4+PAL1+HF
		dc.b $05,0
		dc.w ArtTile_Ring+10+PAL1
		dc.b $05,0
		dc.w ArtTile_Ring+10+PAL1+HF+VF
		dc.b $05,0
		dc.w ArtTile_Ring+10+PAL1+HF
		dc.b $05,0
		dc.w ArtTile_Ring+10+PAL1+VF
