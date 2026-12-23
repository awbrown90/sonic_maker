; ===========================================================================
; Level game mode
; ===========================================================================

XM_Level:
		bset	#7,(v_gamemode).w
		move.b	#bgm_Fade,d0
		jsr	(QueueSound2).l
		jsr	(ClearPLC).l
		jsr	(PaletteFadeOut).l
		ints_off
		move.l	#$70000002,(vdp_control_port).l	; title card art at tile $580
		lea	(Nem_TitleCard).l,a0
		jsr	(NemDec).l
		ints_on
		moveq	#plcid_Main,d0
		jsr	(AddPLC).l
		moveq	#plcid_Main2,d0
		jsr	(AddPLC).l

		bsr	XM_Reset

		moveq	#palid_Sonic,d0
		jsr	(PalLoad).l
		move.b	#bgm_SYZ,d0			; this slot holds the act's own tune
		jsr	(QueueSound1).l
		move.b	#id_TitleCard,(v_titlecard).w
.card:
		move.b	#id_VBlank_TitleCards,(v_vblank_routine).w
		jsr	(WaitForVBlank).l
		jsr	(ExecuteObjects).l
		bsr	XM_BuildSprites
		jsr	(RunPLC).l
		move.w	(v_ttlcardact+obX).w,d0
		cmp.w	(v_ttlcardact+objoff_30).w,d0
		bne	.card
		tst.l	(v_plc_buffer).w
		bne	.card
		jsr	(Hud_Base).l

		bsr	XM_InitPosition
		bsr	XM_InitQueues
		bsr	XM_Camera_Background
		bsr	XM_DrawAll
		moveq	#palid_Sonic,d0
		jsr	(PalLoad_Fade).l
		bsr	XM_PaletteTarget

		move.b	#id_SonicPlayer,(v_player).w
		move.b	#id_HUD,(v_hud).w
		moveq	#0,d0
		move.w	d0,(v_jpadhold2).w
		move.w	d0,(v_jpadhold1).w
		bsr	XM_ObjMan
		jsr	(ExecuteObjects).l
		bsr	XM_BuildSprites
		moveq	#0,d0
		tst.b	(v_lastlamp).w
		bne	.fromlamp
		move.w	d0,(v_rings).w
		move.l	d0,(v_time).w
		move.b	d0,(v_lifecount).w
.fromlamp:
		move.b	d0,(f_timeover).w
		move.b	d0,(v_shield).w
		move.b	d0,(v_invinc).w
		move.b	d0,(v_shoes).w
		move.w	d0,(v_debuguse).w
		move.w	d0,(f_restart).w
		move.w	d0,(v_framecount).w
		jsr	(OscillateNumInit).l
		move.b	#1,(f_scorecount).w
		move.b	#1,(f_ringcount).w
		move.b	#1,(f_timecount).w

		moveq	#4-1,d1
.settle:
		move.l	d1,-(sp)
		move.b	#id_VBlank_Levels,(v_vblank_routine).w
		jsr	(WaitForVBlank).l
		move.l	(sp)+,d1
		dbf	d1,.settle
		move.w	#$202F,(v_pfade_start).w	; fade in lines 1-3 (Sonic's is already up)
		jsr	(PalFadeIn_Alt).l
		addq.b	#2,(v_ttlcardname+obRoutine).w
		addq.b	#4,(v_ttlcardzone+obRoutine).w
		addq.b	#4,(v_ttlcardact+obRoutine).w
		addq.b	#4,(v_ttlcardoval+obRoutine).w
		bclr	#7,(v_gamemode).w

XM_MainLoop:
		jsr	(PauseGame).l
		move.b	#id_VBlank_Levels,(v_vblank_routine).w
		jsr	(WaitForVBlank).l
		addq.w	#1,(v_framecount).w
		tst.w	(xv_warp).w
		beq	.nowarp
		bsr	XM_DoWarp
.nowarp:
		bsr	XM_LimitFall
		tst.w	(xv_charge).w
		beq	.nocharge
		subq.w	#1,(xv_charge).w
.nocharge:
		bsr	XM_Flight
		jsr	(ExecuteObjects).l
		tst.w	(f_restart).w
		bne	XM_Restart
		cmpi.b	#6,(v_player+obRoutine).w
		bhs	.dying
		bsr	XM_CollectRings
		bsr	XM_Camera
.dying:
		bsr	XM_Camera_Background
		bsr	XM_DrawUpdate
		bsr	XM_BuildSprites
		bsr	XM_ObjMan
		bsr	XM_Palette
		jsr	(RunPLC).l
		jsr	(OscillateNumDo).l
		jsr	(SynchroAnimate).l
		move.w	(vdp_control_port+4).l,(xv_load).w
		cmpi.b	#id_Level,(v_gamemode).w
		beq	XM_MainLoop
		rts

XM_Restart:
		tst.w	(xv_finale).w
		beq	XM_Level
		clr.w	(xv_finale).w
		clr.b	(v_lastlamp).w
		bra	XM_Ending

; Original cartridge levels are only 2048 pixels tall, so Sonic never falls
; long enough to outrun the camera.  Here he could: cap the fall at 16 px/frame.
XM_LimitFall:
		cmpi.w	#$1000,(v_player+obVelY).w
		ble	.fine
		move.w	#$1000,(v_player+obVelY).w
.fine:		rts

; Clear the engine's memory and set the display up.
XM_Reset:
		lea	(v_objspace).w,a1
		move.w	#($2000/4)-1,d1
		bsr	XM_Clear
		lea	(v_misc_variables).w,a1
		move.w	#((v_misc_variables_end-v_misc_variables)/4)-1,d1
		bsr	XM_Clear
		lea	(v_levelvariables).w,a1
		move.w	#((v_levelvariables_end-v_levelvariables)/4)-1,d1
		bsr	XM_Clear
		lea	(v_timingandscreenvariables).w,a1
		move.w	#((v_timingandscreenvariables_end-v_timingandscreenvariables)/4)-1,d1
		bsr	XM_Clear
		lea	(xm_ringstate).w,a1
		move.w	#((xm_clear_end-xm_ringstate)/4)-1,d1
		bsr	XM_Clear
		lea	(xv_dmacmd).w,a1
		move.w	#($400/4)-1,d1
		bsr	XM_Clear
		move.w	#1,(xv_ringn).w			; draw the placed rings

		ints_off
		jsr	(ClearScreen).l
		lea	(vdp_control_port).l,a6
		move.w	#$8B03,(a6)			; line scroll
		move.w	#$8230,(a6)			; foreground at $C000
		move.w	#$8407,(a6)			; background at $E000
		move.w	#$857C,(a6)			; sprites at $F800
		move.w	#$9001,(a6)			; 64x32 cell planes
		move.w	#$8004,(a6)
		move.w	#$8730,(a6)			; backdrop: first colour of the sky palette
		move.w	#$8ADF,(v_hblank_hreg).w
		move.w	(v_hblank_hreg).w,(a6)
		move.w	(v_vdp_buffer1).w,d0		; display on
		ori.b	#$40,d0
		move.w	d0,(a6)
		move.l	#$40000000,(a6)			; tile 0 is the empty tile
		moveq	#0,d0
		moveq	#8-1,d1
.empty:		move.l	d0,-4(a6)
		dbf	d1,.empty
		ints_on
		rts

XM_Clear:	moveq	#0,d0
.loop:		move.l	d0,(a1)+
		dbf	d1,.loop
		rts

; ---------------------------------------------------------------------------
XM_InitPosition:
		clr.b	(v_dle_routine).w
		move.l	#XM_LIMIT_RIGHT,d0
		move.l	d0,(v_limitleft2).w
		move.l	d0,(v_limitleft1).w
		move.l	#XM_LIMIT_BOTTOM,d0
		move.l	d0,(v_limittop2).w
		move.l	d0,(v_limittop1).w
		move.w	#$60,(v_lookshift).w
		tst.b	(v_lastlamp).w
		beq	.fresh
		jsr	(Lamp_LoadInfo).l
		bra	.camera
.fresh:
		move.w	#XM_START_X,(v_player+obX).w
		move.w	#XM_START_Y,(v_player+obY).w
.camera:
		bra	XM_Camera_Snap

; Test hook: put Sonic somewhere else and redraw.
XM_DoWarp:
		clr.w	(xv_warp).w
		move.w	(xv_warpx).w,(v_player+obX).w
		move.w	(xv_warpy).w,(v_player+obY).w
		clr.l	(v_player+obVelX).w
		clr.w	(v_player+obInertia).w
		move.b	#2,(v_player+obRoutine).w
		bclr	#3,(v_player+obStatus).w
		bsr	XM_Camera_Snap
		bsr	XM_Camera_Background
		move.w	(v_vdp_buffer1).w,d0
		andi.b	#$BF,d0
		move.w	d0,(vdp_control_port).l
		bsr	XM_DrawAll
		bsr	XM_ObjMan
		move.w	(v_vdp_buffer1).w,d0
		ori.b	#$40,d0
		move.w	d0,(vdp_control_port).l
		rts

; ===========================================================================
; VBlank for level modes (reached through a jump over VBlank_Levels)
; ===========================================================================

XM_VBlank:
		lea	(vdp_control_port).l,a5
		stopZ80
		jsr	(ReadJoypads).l
		lea	(vdp_control_port).l,a5
		dmaRAM	v_palette&$FFFFFF,$80,0,$C000
		dmaRAM	v_hscrolltablebuffer&$FFFFFF,$380,$FC00,$4000
		dmaRAM	v_spritetablebuffer&$FFFFFF,$280,$F800,$4000
		tst.b	(f_sonframechg).w
		beq	.nosonic
		dmaRAM	v_sgfx_buffer&$FFFFFF,$2E0,$F000,$4000
		clr.b	(f_sonframechg).w
.nosonic:
		bsr	XM_UploadPlanes
		bsr	XM_UploadTiles
		startZ80
		lea	(vdp_data_port).l,a6
		jsr	(HUD_Update).l
		jsr	(ProcessPLC_3Tiles).l
		tst.w	(v_generictimer).w
		beq	.end
		subq.w	#1,(v_generictimer).w
.end:		rts

; ---------------------------------------------------------------------------
; Palettes: lines 1-3 come from a table indexed by camera height, so dusk turns
; to night during the climb.  Three colours per line cycle as fairy lights.
; ---------------------------------------------------------------------------
XM_PaletteTarget:
		bsr	XM_PalRow
		move.w	d0,(xv_palband).w
		lea	(v_palette_fading+$20).w,a2
		bsr	XM_CopyPalRow
		rts

XM_PalRow:	; -> d0 = band, a1 = its 96 bytes of colour
		moveq	#0,d0
		move.w	(v_screenposy).w,d0
		lsr.w	#5,d0
		move.w	d0,d1
		mulu.w	#96,d1
		lea	(XM_Palettes).l,a1
		adda.l	d1,a1
		rts

XM_CopyPalRow:
		moveq	#(96/4)-1,d1
.copy:		move.l	(a1)+,(a2)+
		dbf	d1,.copy
		rts

XM_Palette:
		bsr	XM_PalRow
		cmp.w	(xv_palband).w,d0
		beq	.same
		move.w	d0,(xv_palband).w
		lea	(v_palette+$20).w,a2
		bsr	XM_CopyPalRow
		bsr	XM_PalRow
.same:
		; fairy lights: each of the three colours brightens in turn
		addq.w	#1,(xv_lights).w
		tst.w	(xv_glow).w			; the star is lit: everything twinkles
		beq	.calm
		addq.w	#3,(xv_lights).w
.calm:
		move.w	(xv_lights).w,d0
		andi.w	#$7F,d0
		lsr.w	#3,d0				; 16 steps
		mulu.w	#12,d0
		lea	(XM_LightCycle).l,a1
		adda.w	d0,a1
		move.l	(a1)+,(v_palette+$40+26).w	; line 2, colours 13-14
		move.w	(a1)+,(v_palette+$40+30).w	; line 2, colour 15
		move.l	(a1)+,(v_palette+$60+26).w	; line 3, colours 13-14
		move.w	(a1)+,(v_palette+$60+30).w
		rts

; ---------------------------------------------------------------------------
; Power-on goes here instead of the SEGA screen.
; ---------------------------------------------------------------------------
XM_Boot:
		bsr	XM_NewGame
		move.b	#id_Title,(v_gamemode).w
		rts
