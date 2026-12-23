; ===========================================================================
; Title and ending.  Both are the act itself with the camera on rails.
; ===========================================================================

; Set up a scene with the camera at d5, d6.
XM_SceneStart:
		movem.w	d5-d6,-(sp)
		bset	#7,(v_gamemode).w
		jsr	(ClearPLC).l
		jsr	(PaletteFadeOut).l
		bsr	XM_Reset
		movem.w	(sp)+,d5-d6
		move.w	d5,(v_screenposx).w
		move.w	d6,(v_screenposy).w
		move.w	#1,(xv_camlock).w
		clr.b	(v_vblank_routine).w
		bsr	XM_InitQueues
		bsr	XM_Camera_Background
		bsr	XM_DrawAll
		moveq	#palid_Sonic,d0
		jsr	(PalLoad_Fade).l
		bsr	XM_PaletteTarget
		jsr	(OscillateNumInit).l
		rts

XM_SceneShow:	; let the first objects load, then fade in
		moveq	#6-1,d1
.settle:	move.l	d1,-(sp)
		bsr	XM_SceneFrame
		move.l	(sp)+,d1
		dbf	d1,.settle
		jsr	(PaletteFadeIn).l
		bclr	#7,(v_gamemode).w
		rts

XM_SceneFrame:
		move.b	#id_VBlank_Levels,(v_vblank_routine).w
		jsr	(WaitForVBlank).l
		addq.w	#1,(v_framecount).w
		jsr	(ExecuteObjects).l
		tst.w	(xv_scene).w			; flying past the placed objects?
		beq	.bare
		bsr	XM_ObjMan
.bare:		bsr	XM_Camera_Background
		bsr	XM_DrawUpdate
		bsr	XM_BuildSprites
		btst	#7,(v_gamemode).w
		bne	.fading
		bsr	XM_Palette
.fading:	jsr	(RunPLC).l
		jsr	(OscillateNumDo).l
		jmp	(SynchroAnimate).l

; d0 = object, d1 = x, d2 = y, d3 = subtype
XM_ScenePut:
		move.w	d0,-(sp)
		jsr	(FindFreeObj).l
		bne	.full
		move.w	(sp),d0
		move.b	d0,obID(a1)
		move.w	d1,obX(a1)
		move.w	d2,obY(a1)
		move.b	d3,obSubtype(a1)
.full:		addq.w	#2,sp
		rts

; Lettering at screen position d1, d2
XM_SceneSign:
		moveq	#OBJ_Sign,d0
		bsr	XM_ScenePut
		addi.w	#$80,d1
		addi.w	#$80,d2
		move.w	d1,obX(a1)
		move.w	d2,obScreenY(a1)
		rts

XM_Title:
		move.w	#XM_STAR_X-160,d5
		move.w	#XM_STAR_Y-60,d6
		bsr	XM_SceneStart
		moveq	#OBJ_Star,d0
		move.w	#XM_STAR_X,d1
		move.w	#XM_STAR_Y,d2
		moveq	#1,d3
		bsr	XM_ScenePut
		move.b	#ART_Star,xm_art(a1)
		move.w	#160,d1
		move.w	#134,d2
		move.b	#FR_Logo_title+$40,d3
		bsr	XM_SceneSign
		move.w	#160,d1
		move.w	#200,d2
		move.b	#FR_Logo_press+$80,d3
		bsr	XM_SceneSign
		move.b	#bgm_Title,d0
		jsr	(QueueSound1).l
		bsr	XM_SceneShow
.loop:		bsr	XM_SceneFrame
		cmpi.b	#id_Title,(v_gamemode).w
		bne	.out
		andi.b	#btnStart,(v_jpadpress1).w
		beq	.loop
		move.b	#sfx_XmStar,d0
		jsr	(QueueSound2).l
		bsr	XM_NewGame
.out:		rts

XM_NewGame:
		move.b	#3,(v_lives).w
		moveq	#0,d0
		move.w	d0,(v_rings).w
		move.l	d0,(v_time).w
		move.l	d0,(v_score).w
		move.b	d0,(v_lastlamp).w
		move.b	d0,(v_continues).w
		move.l	#5000,(v_scorelife).w
		move.w	#$0400,(v_zone_act).w
		move.b	#id_Level,(v_gamemode).w
		rts

; The lights go on all over: the camera swoops from the star down to the
; presents, and then there is a Christmas card.
XM_Ending:
		move.b	#id_Ending,(v_gamemode).w
		move.w	#XM_STAR_X-160,d5
		move.w	#XM_STAR_Y-90,d6
		bsr	XM_SceneStart
		move.w	#$7FFF,(xv_glow).w
		move.w	#1,(xv_scene).w
		bsr	XM_ObjMan
		move.b	#bgm_Ending,d0
		jsr	(QueueSound1).l
		bsr	XM_SceneShow
		move.w	#80,(xv_timer).w
.hold:		bsr	XM_SceneFrame
		bsr	.skip
		subq.w	#1,(xv_timer).w
		bne	.hold
.fly:		; downwards: gather speed, then slow down.  xv_stage = speed, 8.8
		move.w	(xv_stage).w,d0
		cmpi.w	#XM_START_Y-160-430,(v_screenposy).w
		bhs	.brake
		cmpi.w	#$680,d0
		bhs	.down
		addi.w	#$0E,d0
		bra	.down
.brake:		cmpi.w	#$A0,d0
		bls	.down
		subi.w	#$0E,d0
.down:		move.w	d0,(xv_stage).w
		ext.l	d0
		lsl.l	#8,d0
		add.l	d0,(v_screenposy).w
		cmpi.w	#XM_START_Y-160,(v_screenposy).w
		blo	.sideways
		move.w	#XM_START_Y-160,(v_screenposy).w
.sideways:	; towards the next pretty place.  xv_timer = speed, 8.8
		lea	.path(pc),a1
		move.w	(v_screenposy).w,d0
.find:		cmp.w	(a1)+,d0
		blo	.found
		addq.l	#2,a1
		bra	.find
.found:		move.w	(a1),d1
		sub.w	(v_screenposx).w,d1
		move.w	d1,d2				; how far still to go
		asl.w	#3,d1				; wanted speed: a 32nd of the way
		cmpi.w	#$A00,d1
		ble	.notright
		move.w	#$A00,d1
.notright:	cmpi.w	#-$A00,d1
		bge	.notleft
		move.w	#-$A00,d1
.notleft:	sub.w	(xv_timer).w,d1			; change it gently
		cmpi.w	#$38,d1
		ble	.easer
		moveq	#$38,d1
.easer:		cmpi.w	#-$38,d1
		bge	.easel
		moveq	#-$38,d1
.easel:		add.w	d1,(xv_timer).w
		move.w	(xv_timer).w,d0
		ext.l	d0
		lsl.l	#8,d0
		add.l	d0,(v_screenposx).w
		moveq	#3,d0
		and.w	(v_framecount).w,d0
		bne	.nospark
		bsr	.sparkle
.nospark:	bsr	XM_SceneFrame
		bsr	.skip
		cmpi.w	#XM_START_Y-160,(v_screenposy).w
		blo	.fly
		addq.w	#1,(xv_scene).w			; a moment among the presents
		cmpi.w	#130,(xv_scene).w
		blo	.fly

.card:		move.w	#XM_CARD_X,d5
		move.w	#XM_CARD_Y,d6
		bsr	XM_SceneStart
		move.w	#$7FFF,(xv_glow).w
		move.l	#XM_LIMIT_RIGHT,(v_limitleft2).w
		move.l	#XM_LIMIT_BOTTOM,(v_limittop2).w
		move.b	#id_SonicPlayer,(v_player).w
		move.w	#XM_CARD_SONIC_X,(v_player+obX).w
		move.w	#XM_CARD_SONIC_Y,(v_player+obY).w
		move.b	#1,(f_lockctrl).w
		move.b	#btnUp,(v_jpadhold2).w
		bsr	XM_SceneShow
		move.w	#40,(xv_timer).w
.quiet:		bsr	XM_SceneFrame
		subq.w	#1,(xv_timer).w
		bne	.quiet
		move.w	#XM_CARD_SIGN_X,d1
		moveq	#XM_CARD_SIGN_Y,d2
		move.b	#FR_Merry_text+$60,d3
		bsr	XM_SceneSign
		move.w	#60*24,(xv_timer).w
.wait:		bsr	XM_SceneFrame
		andi.b	#btnStart,(v_jpadpress1).w
		bne	.end
		subq.w	#1,(xv_timer).w
		bne	.wait
.end:		move.b	#id_Title,(v_gamemode).w
		rts
.skip:		andi.b	#btnStart,(v_jpadpress1).w	; Start goes straight to the card
		beq	.stay
		addq.l	#4,sp
		bra	.card
.stay:		rts
.path:		dc.w	 600,1888			; above this height, keep to that place
		dc.w	1450,2090
		dc.w	2000,2330
		dc.w	2650,1290
		dc.w	3350,1700
		dc.w	3950,1888
		dc.w	4650,2300
		dc.w	5200,1180
		dc.w	$7FFF,500
.sparkle:	jsr	(RandomNumber).l
		move.w	d0,d1
		andi.w	#$FF,d1
		addi.w	#32,d1
		add.w	(v_screenposx).w,d1
		lsr.w	#8,d0
		move.w	d0,d2
		add.w	(v_screenposy).w,d2
		moveq	#OBJ_Effect,d0
		moveq	#FX_SPARK,d3
		bra	XM_ScenePut

; ---------------------------------------------------------------------------
; Falling snow, worked out from the frame number: no memory, no objects.
; Called at the end of the sprite builder (a2, d5).
; ---------------------------------------------------------------------------
XM_DrawSnow:
		move.w	(v_framecount).w,d6
		moveq	#18-1,d7
.flake:		move.w	d7,d3
		mulu.w	#113,d3
		move.w	d7,d0				; drifts to and fro
		lsl.w	#4,d0
		add.w	d6,d0
		move.w	d0,d2
		andi.w	#$7F,d0
		cmpi.w	#$40,d0
		blo	.rising
		neg.w	d0
		addi.w	#$80,d0
.rising:	lsr.w	#2,d0
		add.w	d0,d3
		sub.w	(v_screenposx).w,d3
		andi.w	#$1FF,d3
		cmpi.w	#320,d3
		bhs	.next
		move.w	d7,d2
		mulu.w	#71,d2
		add.w	d6,d2
		btst	#0,d7
		beq	.slow
		move.w	d6,d0
		lsr.w	#1,d0
		add.w	d0,d2
.slow:		sub.w	(v_screenposy).w,d2
		andi.w	#$FF,d2
		cmpi.w	#224,d2
		bhs	.next
		addi.w	#$80,d3
		addi.w	#$80,d2
		moveq	#3,d0
		and.w	d7,d0
		add.w	d0,d0
		move.w	.kinds(pc,d0.w),d0
		moveq	#0,d1
		bsr	XM_PutSprite
.next:		dbf	d7,.flake
		rts
.kinds:		dc.w	TILE_Effects+TI_Effects_snow0+PAL2
		dc.w	TILE_Effects+TI_Effects_snow1+PAL2
		dc.w	TILE_Effects+TI_Effects_snow0+PAL2
		dc.w	TILE_Effects+TI_Effects_snow2+PAL2
