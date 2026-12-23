; ===========================================================================
; Scenery drawing
;
; The whole act is one big name table in ROM.  Its cells hold tile numbers from
; a pool far larger than VRAM; every tile has a fixed VRAM slot, picked offline
; so that tiles sharing a slot are never on screen together.  Drawing a cell
; checks what its slot holds and queues an upload when it has to change.
;
; Map cell: VHnn nnnn nnnn nnnn (flips, tile).  Tile table: PCC0 0sss ssss ssss.
; ===========================================================================

XM_COLS		equ 44				; cells kept drawn: one spare left, two right
XM_ROWS		equ 31				; one spare above, one below

XM_InitQueues:
		lea	(xm_tileq).w,a0
		move.w	#xm_tileq_max-1,d1
		moveq	#0,d2				; length 32 bytes
		move.w	#$9310,d3
		bsr	.stamp
		lea	(xm_artq).w,a0
		moveq	#xm_artq_max-1,d1
		bsr	.stamp
		move.w	#xm_tileq&$FFFF,d0
		move.w	d0,(xv_tileqp).w
		move.w	d0,(xv_tileqr).w
		move.w	#xm_artq&$FFFF,d0
		move.w	d0,(xv_artqp).w
		move.w	d0,(xv_artqr).w
		clr.w	(xv_nrow).w
		clr.w	(xv_ncol).w
		clr.w	(xv_nbg).w
		lea	(xm_slottab).w,a0
		moveq	#-1,d0
		move.w	#($C00/4)-1,d1
.slots:		move.l	d0,(a0)+
		dbf	d1,.slots
		lea	(xm_artstate).w,a0
		moveq	#0,d0
		moveq	#(128/4)-1,d1
.art:		move.l	d0,(a0)+
		dbf	d1,.art
		rts
.stamp:		move.w	#$9400,(a0)+
		move.w	d3,(a0)+
		move.w	#$9700,(a0)+
		move.w	#$9600,(a0)+
		move.w	#$9500,(a0)+
		addq.w	#4,a0
		dbf	d1,.stamp
		rts

; Turn one map cell into a VRAM cell, queueing its tile if needed.
; a0 map, a1 out, a2 tile table, a3 slot table, a4 queue, a6 slot commands
; d5 = tile art base / 2 with the length byte on top; uses d0-d4
xcell		macro	step
	if step=2
		move.w	(a0)+,d0
	else
		move.w	(a0),d0
		lea	step(a0),a0
	endif
		beq	.blank
		move.w	d0,d1
		andi.w	#$3FFF,d1
		add.w	d1,d1
		move.w	(a2,d1.w),d2
		move.w	d2,d3
		andi.w	#$7FF,d3
		add.w	d3,d3
		cmp.w	(a3,d3.w),d1
		beq	.have
		move.w	d1,(a3,d3.w)
		moveq	#0,d4
		move.w	d1,d4
		lsl.l	#3,d4
		add.l	d5,d4
		movep.l	d4,3(a4)
		add.w	d3,d3
		move.l	(a6,d3.w),10(a4)
		lea	14(a4),a4
.have:		andi.w	#$C000,d0
		lsr.w	#3,d0
		or.w	d2,d0
.blank:		move.w	d0,(a1)+
		endm

XM_FgRegs:
		lea	(XM_FgTiles).l,a2
		lea	(xm_slottab).w,a3
		movea.w	(xv_tileqp).w,a4
		lea	(XM_SlotCmd).l,a6
		move.l	#$10000000+(XM_FgArt>>1),d5
		rts

; Prepare foreground row d6 (cells), columns from (xv_fgx).
XM_PrepRow:
		cmpi.w	#xm_tileq_max*14+(xm_tileq&$FFFF)-XM_COLS*14,(xv_tileqp).w
		bhi	.skip				; queue full: cannot happen below 16 px/frame
		bsr	XM_FgRegs
		move.w	(xv_nrow).w,d0
		move.w	d0,d1
		lsl.w	#7,d1
		lea	(xm_fgrows).w,a1
		adda.w	d1,a1				; output line
		add.w	d0,d0
		add.w	d0,d0
		lea	(xv_rowcmd).w,a0
		adda.w	d0,a0
		move.w	d6,d1
		andi.w	#31,d1
		lsl.w	#7,d1
		addi.w	#$4000,d1
		move.w	d1,(a0)+			; VRAM $C000 + row * 128
		move.w	#$83,(a0)
		addq.w	#1,(xv_nrow).w

		moveq	#0,d0
		move.w	d6,d0
		moveq	#10,d1
		lsl.l	d1,d0				; 512 cells = 1024 bytes a row
		lea	(XM_FgMap).l,a0
		adda.l	d0,a0
		move.w	(xv_fgx).w,d0
		move.w	d0,d1
		add.w	d1,d1
		adda.w	d1,a0
		andi.w	#63,d0
		moveq	#64,d7
		sub.w	d0,d7				; cells before the plane wraps
		add.w	d0,d0
		adda.w	d0,a1
		cmpi.w	#XM_COLS,d7
		bls	.two
		moveq	#XM_COLS,d7
		bra	.first
.two:		move.w	#XM_COLS,d6
		sub.w	d7,d6
		bsr	.run
		lea	-128(a1),a1
		move.w	d6,d7
		beq	.finish
.first:		bsr	.run
.finish:	move.w	a4,(xv_tileqp).w
.skip:		rts
.run:		subq.w	#1,d7
.cell:
		xcell	2
		dbf	d7,.cell
		rts

; Prepare foreground column d6 (cells), rows from (xv_fgy).
XM_PrepCol:
		cmpi.w	#xm_tileq_max*14+(xm_tileq&$FFFF)-XM_ROWS*14,(xv_tileqp).w
		bhi	.skip
		bsr	XM_FgRegs
		move.w	(xv_ncol).w,d0
		move.w	d0,d1
		lsl.w	#6,d1
		lea	(xm_fgcols).w,a1
		adda.w	d1,a1
		add.w	d0,d0
		add.w	d0,d0
		lea	(xv_colcmd).w,a0
		adda.w	d0,a0
		move.w	d6,d1
		andi.w	#63,d1
		add.w	d1,d1
		addi.w	#$4000,d1
		move.w	d1,(a0)+
		move.w	#$83,(a0)
		addq.w	#1,(xv_ncol).w

		moveq	#0,d0
		move.w	(xv_fgy).w,d0
		move.w	d0,d2
		moveq	#10,d1
		lsl.l	d1,d0
		lea	(XM_FgMap).l,a0
		adda.l	d0,a0
		add.w	d6,d6
		adda.w	d6,a0
		andi.w	#31,d2
		moveq	#32,d7
		sub.w	d2,d7
		add.w	d2,d2
		adda.w	d2,a1
		cmpi.w	#XM_ROWS,d7
		bls	.two
		moveq	#XM_ROWS,d7
		bra	.first
.two:		moveq	#XM_ROWS,d6
		sub.w	d7,d6
		bsr	.run
		lea	-64(a1),a1
		move.w	d6,d7
		beq	.finish
.first:		bsr	.run
.finish:	move.w	a4,(xv_tileqp).w
.skip:		rts
.run:		subq.w	#1,d7
.cell:
		xcell	1024
		dbf	d7,.cell
		rts

; Prepare background row d6 (the background is exactly one plane wide).
XM_PrepBg:
		cmpi.w	#xm_tileq_max*14+(xm_tileq&$FFFF)-64*14,(xv_tileqp).w
		bhi	.skip
		lea	(XM_BgTiles).l,a2
		lea	(xm_slottab).w,a3
		movea.w	(xv_tileqp).w,a4
		lea	(XM_SlotCmd).l,a6
		move.l	#$10000000+(XM_BgArt>>1),d5
		move.w	(xv_nbg).w,d0
		move.w	d0,d1
		lsl.w	#7,d1
		lea	(xm_bgrows).w,a1
		adda.w	d1,a1
		add.w	d0,d0
		add.w	d0,d0
		lea	(xv_bgcmd).w,a0
		adda.w	d0,a0
		move.w	d6,d1
		andi.w	#31,d1
		lsl.w	#7,d1
		addi.w	#$6000,d1
		move.w	d1,(a0)+			; VRAM $E000 + row * 128
		move.w	#$83,(a0)
		addq.w	#1,(xv_nbg).w
		lsl.w	#7,d6
		lea	(XM_BgMap).l,a0
		adda.w	d6,a0
		moveq	#64-1,d7
.cell:
		xcell	2
		dbf	d7,.cell
		move.w	a4,(xv_tileqp).w
.skip:		rts

; ---------------------------------------------------------------------------
; Follow the camera: prepare whatever rows and columns came into view.
; ---------------------------------------------------------------------------
XM_DrawUpdate:
		; uploads left over from a busy frame move to the front of the queue
		movea.w	(xv_tileqr).w,a0
		lea	(xm_tileq).w,a1
		movea.w	(xv_tileqp).w,a2
		cmpa.w	a1,a0
		beq	.compact
.move:		cmpa.w	a2,a0
		bhs	.moved
		move.l	(a0)+,(a1)+
		move.l	(a0)+,(a1)+
		move.l	(a0)+,(a1)+
		move.w	(a0)+,(a1)+
		bra	.move
.moved:		move.w	a1,(xv_tileqp).w
		move.w	#xm_tileq&$FFFF,(xv_tileqr).w
.compact:
		clr.w	(xv_nrow).w
		clr.w	(xv_ncol).w
		clr.w	(xv_nbg).w

		move.w	(v_screenposx).w,d6
		lsr.w	#3,d6
		subq.w	#1,d6
		bpl	.xok
		moveq	#0,d6
.xok:		cmp.w	(xv_fgx).w,d6
		beq	.rows
		bgt	.right
.left:		subq.w	#1,(xv_fgx).w
		move.w	d6,-(sp)
		move.w	(xv_fgx).w,d6
		bsr	XM_PrepCol
		move.w	(sp)+,d6
		cmp.w	(xv_fgx).w,d6
		blt	.left
		bra	.rows
.right:		addq.w	#1,(xv_fgx).w
		move.w	d6,-(sp)
		move.w	(xv_fgx).w,d6
		addi.w	#XM_COLS-1,d6
		bsr	XM_PrepCol
		move.w	(sp)+,d6
		cmp.w	(xv_fgx).w,d6
		bgt	.right
.rows:
		move.w	(v_screenposy).w,d6
		lsr.w	#3,d6
		subq.w	#1,d6
		bpl	.yok
		moveq	#0,d6
.yok:		cmp.w	(xv_fgy).w,d6
		beq	.background
		bgt	.down
.up:		subq.w	#1,(xv_fgy).w
		move.w	d6,-(sp)
		move.w	(xv_fgy).w,d6
		bsr	XM_PrepRow
		move.w	(sp)+,d6
		cmp.w	(xv_fgy).w,d6
		blt	.up
		bra	.background
.down:		addq.w	#1,(xv_fgy).w
		move.w	d6,-(sp)
		move.w	(xv_fgy).w,d6
		addi.w	#XM_ROWS-1,d6
		bsr	XM_PrepRow
		move.w	(sp)+,d6
		cmp.w	(xv_fgy).w,d6
		bgt	.down
.background:
		move.w	(xv_bgpos).w,d6
		lsr.w	#3,d6
		subq.w	#1,d6
		bpl	.bok
		moveq	#0,d6
.bok:		cmp.w	(xv_bgy).w,d6
		beq	.done
		bgt	.bdown
		subq.w	#1,(xv_bgy).w
		move.w	(xv_bgy).w,d6
		bra	XM_PrepBg
.bdown:		addq.w	#1,(xv_bgy).w
		move.w	(xv_bgy).w,d6
		addi.w	#XM_ROWS-1,d6
		bra	XM_PrepBg
.done:		rts

; Draw both planes from scratch.  Interrupts are held off while uploading.
XM_DrawAll:
		clr.w	(xv_nrow).w
		clr.w	(xv_ncol).w
		clr.w	(xv_nbg).w
		move.w	#xm_tileq&$FFFF,(xv_tileqp).w
		move.w	#xm_tileq&$FFFF,(xv_tileqr).w
		move.w	(v_screenposx).w,d0
		lsr.w	#3,d0
		subq.w	#1,d0
		bpl	.x
		moveq	#0,d0
.x:		move.w	d0,(xv_fgx).w
		move.w	(v_screenposy).w,d0
		lsr.w	#3,d0
		subq.w	#1,d0
		bpl	.y
		moveq	#0,d0
.y:		move.w	d0,(xv_fgy).w
		move.w	(xv_bgpos).w,d0
		lsr.w	#3,d0
		subq.w	#1,d0
		bpl	.b
		moveq	#0,d0
.b:		move.w	d0,(xv_bgy).w
		moveq	#XM_ROWS-1,d7
.row:		move.w	d7,-(sp)
		move.w	(xv_fgy).w,d6
		add.w	d7,d6
		bsr	XM_PrepRow
		bsr	XM_FlushNow
		move.w	(sp),d7
		move.w	(xv_bgy).w,d6
		add.w	d7,d6
		bsr	XM_PrepBg
		bsr	XM_FlushNow
		move.w	(sp)+,d7
		dbf	d7,.row
		rts

XM_FlushNow:
		ints_off
		lea	(vdp_control_port).l,a5
		stopZ80
		bsr	XM_UploadPlanes
		move.w	#xm_tileq_max-1,d7
		bsr	XM_UploadTiles_Max
		startZ80
		ints_on
		move.w	#xm_tileq&$FFFF,(xv_tileqp).w
		move.w	#xm_tileq&$FFFF,(xv_tileqr).w
		rts

; ---------------------------------------------------------------------------
; VBlank side.  a5 = VDP control port.
; ---------------------------------------------------------------------------
XM_UploadPlanes:
		; columns first: each one carries a cell that was not prepared, in the
		; row just outside the old window, which a new row then overwrites
		move.w	(xv_ncol).w,d7
		beq	.rows
		move.w	#$8F80,(a5)			; step a whole row per word
		lea	(xv_colcmd).w,a0
		move.l	#$96000000+((((xm_fgcols&$FFFFFF)>>1)&$FF00)<<8)+$9500+(((xm_fgcols&$FFFFFF)>>1)&$FF),d0
		moveq	#32,d1
		bsr	.lines
		move.w	#$8F02,(a5)
.rows:
		move.w	(xv_nrow).w,d7
		beq	.bg
		lea	(xv_rowcmd).w,a0
		move.l	#$96000000+((((xm_fgrows&$FFFFFF)>>1)&$FF00)<<8)+$9500+(((xm_fgrows&$FFFFFF)>>1)&$FF),d0
		moveq	#64,d1				; next line, in words
		bsr	.lines
.bg:
		move.w	(xv_nbg).w,d7
		beq	.none
		lea	(xv_bgcmd).w,a0
		move.l	#$96000000+((((xm_bgrows&$FFFFFF)>>1)&$FF00)<<8)+$9500+(((xm_bgrows&$FFFFFF)>>1)&$FF),d0
		moveq	#64,d1
		bsr	.lines
.none:		clr.w	(xv_nrow).w
		clr.w	(xv_ncol).w
		clr.w	(xv_nbg).w
		rts
.lines:		subq.w	#1,d7
.line:		move.w	#$9400,(a5)
		move.w	#$9300,d2
		move.b	d1,d2
		move.w	d2,(a5)
		move.l	d0,(a5)
		move.w	#$977F,(a5)
		move.w	(a0)+,(a5)
		move.w	(a0)+,(xv_dmacmd).w
		move.w	(xv_dmacmd).w,(a5)
		add.b	d1,d0				; source low byte
		bcc	.nocarry
		addi.l	#$10000,d0			; source middle byte
.nocarry:	dbf	d7,.line
		rts

; Upload queued scenery tiles, then spend what is left on object art.
XM_UploadTiles:
		moveq	#64-1,d7
XM_UploadTiles_Max:
		movea.w	(xv_tileqr).w,a0
		movea.w	(xv_tileqp).w,a1
.tile:		cmpa.w	a1,a0
		bhs	.tilesdone
		move.l	(a0)+,(a5)
		move.l	(a0)+,(a5)
		move.w	(a0)+,(a5)
		move.w	(a0)+,(a5)
		move.w	(a0)+,(xv_dmacmd).w
		move.w	(xv_dmacmd).w,(a5)
		dbf	d7,.tile
		move.w	a0,(xv_tileqr).w
		rts
.tilesdone:
		move.w	a0,(xv_tileqr).w
		movea.w	(xv_artqr).w,a0
		movea.w	(xv_artqp).w,a1
.art:		subi.w	#16,d7				; art comes in pieces of up to 512 bytes
		bmi	.enough
		cmpa.w	a1,a0
		bhs	.artdone
		move.l	(a0)+,(a5)
		move.l	(a0)+,(a5)
		move.w	(a0)+,(a5)
		move.w	(a0)+,(a5)
		move.w	(a0)+,(xv_dmacmd).w
		move.w	(xv_dmacmd).w,(a5)
		bra	.art
.artdone:	lea	(xm_artq).w,a0
		move.w	a0,(xv_artqp).w
.enough:	move.w	a0,(xv_artqr).w
		rts
