; ===========================================================================
; Terrain collision against the act's own 16x16 map
;
; Map word: bits 0-10 shape; 11/12 top/side solidity on path B; 13/14 the same
; on path A.  Path B applies while bit 6 of the object's render flags is set.
; Shapes carry their own heights, widths and angle, so there are no flips.
; Interface as in the original: d2 = y, d3 = x, d5 = solidity bit (13 or 14),
; d6 = nonzero when looking up/left, a3 = direction (+-16), a4 = angle buffer;
; returns d1 = distance to the surface.
; ===========================================================================

; -> d0 = shape * 16 (0 = open air), d4 = map word
colcell		macro	air
		move.w	d2,d0
		cmpi.w	#XM_WORLD_H,d0
		bhs	air
		andi.w	#$FFF0,d0
		swap	d0
		clr.w	d0
		swap	d0
		lsl.l	#5,d0				; y / 16 * 512 bytes
		move.w	d3,d1
		andi.w	#$FF0,d1
		lsr.w	#3,d1
		add.w	d1,d0				; cannot carry: 512-byte aligned rows
		lea	(XM_ColMap).l,a1
		adda.l	d0,a1
		move.w	(a1),d4
		beq	air
		lsr.l	#1,d0
		movea.l	d0,a2				; block number, for its angle
		btst	#6,obRender(a0)
		beq	.patha
		move.w	d4,d0
		andi.w	#$1800,d0
		lsl.w	#2,d0
		andi.w	#$7FF,d4
		or.w	d0,d4
.patha:		btst	d5,d4
		beq	air
		adda.l	#XM_ColAngle,a2
		move.b	(a2),(a4)
		move.w	d4,d0
		andi.w	#$7FF,d0
		lsl.w	#4,d0
		endm

; The two routines are mirror images: XM_FindFloor scans columns of heights
; along y, XM_FindWall rows of widths along x.
colscan		macro	along,across,table,again
.start:
		colcell .air
		move.w	across,d1
		andi.w	#15,d1
		add.w	d0,d1
		lea	(table).l,a2
		move.b	(a2,d1.w),d0
		beq	.air
		ext.w	d0
		tst.w	d6
		beq	.looking
		neg.w	d0
.looking:	tst.w	d0
		bmi	.hanging
		cmpi.b	#$10,d0
		beq	.full
		move.w	along,d1
		andi.w	#15,d1
		add.w	d1,d0
		moveq	#15,d1
		sub.w	d0,d1
		rts
.hanging:	move.w	along,d1
		andi.w	#15,d1
		add.w	d1,d0
		bpl	.air
.full:		sub.w	a3,along
		bsr	again
		add.w	a3,along
		subi.w	#16,d1
		rts
.air:		add.w	a3,along
		bsr	again
		sub.w	a3,along
		addi.w	#16,d1
		rts
		endm

colscan2	macro	along,across,table
		colcell .air
		move.w	across,d1
		andi.w	#15,d1
		add.w	d0,d1
		lea	(table).l,a2
		move.b	(a2,d1.w),d0
		beq	.air
		ext.w	d0
		tst.w	d6
		beq	.looking
		neg.w	d0
.looking:	tst.w	d0
		bmi	.hanging
		move.w	along,d1
		andi.w	#15,d1
		add.w	d1,d0
		moveq	#15,d1
		sub.w	d0,d1
		rts
.hanging:	move.w	along,d1
		andi.w	#15,d1
		add.w	d1,d0
		bpl	.air
		not.w	d1
		rts
.air:		moveq	#15,d1
		move.w	along,d0
		andi.w	#15,d0
		sub.w	d0,d1
		rts
		endm

XM_FindFloor:
		colscan	d2,d3,XM_ColHeights,XM_FindFloor2
XM_FindFloor2:
		colscan2 d2,d3,XM_ColHeights
XM_FindWall:
		colscan	d3,d2,XM_ColWidths,XM_FindWall2
XM_FindWall2:
		colscan2 d3,d2,XM_ColWidths

; ---------------------------------------------------------------------------
; Landing.  The original looks at two blocks, 32 pixels, at most, and when Sonic
; moves more sideways than down it lands him at any depth.  Coming up through a
; branch he could so end up on the ground, but with his feet in the snow.  These
; three are called from the original code (hooks in build/overlay.py).
; ---------------------------------------------------------------------------

; Like Sonic_FindFloor, but knows how deep he really is in a branch.
; -> d1 = distance of the deeper foot, d0 = of the other one, d3 = angle;
; if d1 < -16: d2 = -1 in the solid ground, 0 in something open from below
XM_FindLanding:
		jsr	(Sonic_FindFloor).l
		cmpi.w	#-16,d1
		bge	.done
		movem.l	d0-d1/d3,-(sp)
		moveq	#14,d5
		bsr	.feet
		tst.w	d1
		movem.l	(sp)+,d0-d1/d3
		bmi	.rock				; movem leaves the flags alone
		moveq	#13,d5
		bsr	.feet
		moveq	#0,d2
.done:		rts
.rock:		moveq	#-1,d2
		rts
.feet:		moveq	#0,d6				; both feet, solidity bit d5
		movea.w	#16,a3
		move.w	obY(a0),d2
		moveq	#0,d0
		move.b	obHeight(a0),d0
		add.w	d0,d2
		moveq	#0,d3
		move.b	obWidth(a0),d3
		add.w	obX(a0),d3
		lea	(v_anglebuffer).w,a4
		bsr	.foot
		move.w	d1,-(sp)
		moveq	#0,d0
		move.b	obWidth(a0),d0
		move.w	obX(a0),d3
		sub.w	d0,d3
		lea	(v_anglebuffer2).w,a4
		bsr	.foot
		move.w	(sp)+,d0
		moveq	#0,d2
		jmp	(Sonic_FindSmaller).l
.foot:		bsr	XM_FindFloor
		cmpi.w	#-16,d1
		bge	.measured
		subi.w	#16,d2				; both blocks were full: one more
		bsr	XM_FindFloor
		addi.w	#16,d2
		subi.w	#16,d1
.measured:	rts

; The same while he moves more sideways than down: d1 >= 0 if he is too deep
; to be put on top of what he is in.  Returns the flags of d1.
XM_FindLandingAside:
		bsr	XM_FindLanding
		cmpi.w	#-16,d1
		bge	.fine
		tst.w	d2
		bmi	.fine
		moveq	#0,d2				; as far as he may have come in a frame
		move.b	obVelY(a0),d2
		move.b	obVelX(a0),d4
		bpl	.right
		neg.b	d4
.right:		ext.w	d4
		lsr.w	#1,d4
		add.w	d4,d2
		addq.w	#8,d2
		add.w	d1,d2
		bpl	.fine
		moveq	#0,d1
.fine:		tst.w	d1
		rts

; He walks, but the surface is more than 14 pixels above his feet.  The original
; does nothing about that; here he climbs out.  (a3 < 0: he runs on a ceiling)
XM_BelowFloor:
		cmpa.w	#0,a3
		blt	.no
		subq.w	#4,obY(a0)
.no:		rts
