; ===========================================================================
; Christmas Tree Zone - overlay for Sonic the Hedgehog (REV01)
; Everything here is new; the original cartridge stays as it is apart from the
; short jumps listed in build/overlay.py.
; ===========================================================================
		cpu	68000
		include	"macros.inc"
		include	"gen/s1.inc"
		include	"ram.inc"
		include	"gen/objequ.inc"
		include	"gen/world.inc"

		org	$80000
XM_Start:
		include	"level.asm"
		include	"camera.asm"
		include	"draw.asm"
		include	"collide.asm"
		include	"objman.asm"
		include	"sprites.asm"
		include	"objlib.asm"
		include	"objects.asm"
		include	"scenes.asm"
XM_CodeEnd:
		even
		include	"gen/objart.inc"
		include	"gen/data.inc"
XM_End:
		end
