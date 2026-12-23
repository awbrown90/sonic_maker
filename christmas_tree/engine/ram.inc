; RAM used by the overlay.  The act keeps its maps in ROM, so the areas the
; original engine uses for 256x256 chunks ($FF0000-$FFA3FF), the level layout
; ($FFA400) and 16x16 blocks ($FFB000-$FFC7FF) are free.

xm_ringstate	equ $FFFF8000		; 1 byte per ring: 0 = there, 1.. = sparkle, $FF = gone
xm_objstate	equ $FFFF8400		; 1 byte per placed object: bit 7 loaded, bit 0 remembered
xm_artstate	equ $FFFF8C00		; 1 byte per art block: nonzero = in VRAM
xm_rec		equ $FFFF8C80		; loaded objects: entry index + 1, object address (128 x 4)
xm_recs		equ 128
xm_nodes	equ $FFFF8E80		; scratch for light strings (12 strings x 32 bytes)
xm_flags	equ $FFFF9000		; 64 puzzle/switch flags
xm_snow		equ $FFFF9040		; snowflakes (16 x 8 bytes)
xm_free		equ $FFFF9100
xm_tileq	equ $FFFF9400		; tile uploads, 14 bytes each
xm_tileq_max	equ 160
xm_clear_end	equ $FFFFA400

xm_slottab	equ $FFFFB000		; which tile each VRAM slot holds
xm_fgrows	equ $FFFFBC00		; prepared foreground rows (3 x 128)
xm_fgcols	equ $FFFFBD80		; prepared foreground columns (3 x 64)
xm_bgrows	equ $FFFFBE40		; prepared background rows (2 x 128)
xm_artq		equ $FFFFC000		; object art uploads, 14 bytes each
xm_artq_max	equ 64

		phase	$FFFFA400
xv_dmacmd:	ds.w 1
xv_fgx:		ds.w 1			; camera cell the foreground plane is drawn for
xv_fgy:		ds.w 1
xv_bgy:		ds.w 1			; background row the plane is drawn for
xv_bgpos:	ds.w 1			; background camera y in pixels
xv_nrow:	ds.w 1			; prepared rows / columns waiting for VBlank
xv_ncol:	ds.w 1
xv_nbg:		ds.w 1
xv_rowcmd:	ds.l 3			; VRAM write commands for them
xv_colcmd:	ds.l 3
xv_bgcmd:	ds.l 2
xv_tileqp:	ds.w 1			; end pointer of the tile queue
xv_tileqr:	ds.w 1			; read pointer (uploads left from earlier frames)
xv_artqp:	ds.w 1
xv_artqr:	ds.w 1
xv_loadx:	ds.w 1			; left edge of the object load window
xv_loady:	ds.w 1			; middle of the screen
xv_palband:	ds.w 1			; palette band in use
xv_cloud:	ds.l 1			; cloud drift
xv_warp:	ds.w 1			; nonzero: redraw everything (tests, checkpoints)
xv_warpx:	ds.w 1
xv_warpy:	ds.w 1
xv_finale:	ds.w 1			; nonzero once the star has been reached
xv_lights:	ds.w 1			; light animation counter
xv_shake:	ds.w 1
xv_load:	ds.w 1			; scanline at which the frame's work finished
xv_frame:	ds.w 1
xv_look:	ds.w 1			; camera look-ahead
xv_camlock:	ds.w 1			; nonzero: an object is steering the camera
xv_camx:	ds.w 1
xv_camy:	ds.w 1
xv_ringn:	ds.w 1
xv_lampx:	ds.w 1
xv_carry:	ds.w 1			; object that is carrying Sonic
xv_behind:	ds.w 1			; nonzero: the ribbon has him behind the trunk
xv_glow:	ds.w 1
xv_dim:		ds.w 1			; darkness of the candle section
xv_seed:	ds.l 1
xv_layers:	ds.w 12			; background layer scroll values
xv_lightlit:	ds.w 1
xv_charge:	ds.w 1			; light bridges: frames of power left
xv_trainpos:	ds.l 1			; train: pixels from the station . fraction
xv_trainspeed:	ds.w 1
xv_aboard:	ds.w 1
xv_fling:	ds.w 1			; the train has just hit the buffers
xv_scene:	ds.w 1			; title and ending: step
xv_timer:	ds.w 1
xv_stage:	ds.w 1
xv_flight:	ds.w 1			; nonzero: on the way up from a star box
xv_gripframe:	ds.w 1			; frame in which something small last held Sonic
xv_griptime:	ds.w 1			; frames left in which his landing is held
xv_end:
		dephase
	if xv_end > $FFFFA800
		error "overlay variables overflow the level layout area"
	endif

xm_entry	equ $3E			; unused word at the end of an object's memory
