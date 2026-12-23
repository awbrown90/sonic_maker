; ===========================================================================
; Objects.  Subtypes are documented in build/level.py next to their helpers.
; ===========================================================================
		include	"obj_ornaments.asm"
		include	"obj_toys.asm"
		include	"obj_machines.asm"
		include	"obj_rides.asm"
		include	"obj_badniks.asm"
		include	"obj_star.asm"

; how far a 48-pixel ball's surface drops, every 2 pixels from the middle (the
; steep rim is not followed all the way down)
XM_Dome24:	dc.b	0,0,0,1,1,2,3,4,6,8,10,12,13,14
		even
