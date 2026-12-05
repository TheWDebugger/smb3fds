; ===========================================================================
; Super Mario Bros. 3 - World 1-1 - Famicom Disk System port (partial)
;
; Physics routines are extracted verbatim from the Southbird disassembly
; (see smb3_physics.s).  Everything in this file is new glue code:
;   * FDS boot/NMI, nametable column streaming, scrolling
;   * tile collision (replaces the huge original Player_DetectSolids)
;   * a tiny object manager that runs the Goomba logic from ObjNorm_GroundTroop
;   * sprite drawing from the original Mario / Goomba frame tables
; ===========================================================================
.p02
.include "defs.inc"
.include "assets.inc"

.segment "CODE"

; ---------------------------------------------------------------------------
; Reset (entered by the FDS BIOS through the vector at $DFFC after loading)
; ---------------------------------------------------------------------------
Reset:
	sei
	cld
	ldx #$FF
	txs
	lda #0
	sta PPU_CTL1
	sta PPU_CTL2
	sta FDS_IRQ_TIMER_CTL		; no FDS timer IRQ
	; vertical mirroring (horizontal scrolling): $4025 bit 3 = 0
	lda FDS_SHADOW_4025
	and #$F7
	sta FDS_SHADOW_4025
	sta $4025

	; clear zero page and $0200-$07FF (leave the stack page alone)
	lda #0
	tax
@clr:	sta $00,x
	sta $0200,x
	sta $0300,x
	sta $0400,x
	sta $0500,x
	sta $0600,x
	sta $0700,x
	inx
	bne @clr

	bit PPU_STAT
@vb1:	bit PPU_STAT
	bpl @vb1

	lda #$20			; 8x16 sprites, NMI still OFF during init
	sta CtrlShadow
	jsr LoadPalette
	jsr InitGame
	jsr InitNametables

	lda #$C0			; BIOS NMI: bits 7-6 set -> game NMI vector #3
	sta FDS_PPUCTL_SHADOW
	lda #$A0			; NMI on, 8x16 sprites, BG @ $0000
	sta CtrlShadow
	sta PPU_CTL1
	lda #%00011110			; show BG + sprites, incl. left 8 pixels
	sta PPU_CTL2

Main:
	jsr WaitNMI
	jsr ReadPad
	jsr GameFrame
	jmp Main

WaitNMI:
	lda #0
	sta NMI_Ready
@w:	lda NMI_Ready
	beq @w
	rts

; ---------------------------------------------------------------------------
; NMI
; ---------------------------------------------------------------------------
NMI:
	pha
	txa
	pha
	tya
	pha

	lda #0
	sta PPU_OAMADR
	lda #>Sprite_RAM
	sta OAM_DMA

	lda ColPending
	beq @nocol
	jsr UploadColumn
	lda #0
	sta ColPending
@nocol:
	lda ScrollXHi
	and #1
	ora CtrlShadow
	sta PPU_CTL1
	lda ScrollXLo
	sta PPU_SCROLL
	lda #0
	sta PPU_SCROLL
	inc NMI_Ready

	pla
	tay
	pla
	tax
	pla
IRQ:
	rti

; ---------------------------------------------------------------------------
; Palette
; ---------------------------------------------------------------------------
LoadPalette:
	lda #$3F
	sta PPU_VADDR
	lda #$00
	sta PPU_VADDR
	ldx #0
@l:	lda PaletteData,x
	sta PPU_VDATA
	inx
	cpx #32
	bne @l
	rts

; ---------------------------------------------------------------------------
; Controller (Famicom hard-wired pad: $4016 bit 0)
; ---------------------------------------------------------------------------
ReadPad:
	lda Pad_Holding
	sta Pad_Last
	lda #1
	sta JOY1
	lda #0
	sta JOY1
	sta Temp_Var1
	ldx #8
@l:	lda JOY1
	lsr a
	rol Temp_Var1
	dex
	bne @l
	lda Temp_Var1
	sta Pad_Holding
	eor Pad_Last
	and Pad_Holding
	sta Pad_Input
	rts

; ---------------------------------------------------------------------------
; Game initialisation
; ---------------------------------------------------------------------------
InitGame:
	; Level 1-1 start: Player_X = $18, Player_Y = $0180 (LEVEL1_YSTART_180)
	lda #$18
	sta Player_X
	lda #$80
	sta Player_Y
	lda #1
	sta Player_YHi
	lda #SPR_HFLIP
	sta Player_FlipBits
	lda #1
	sta Player_InAir		; drop in from the start position

	ldx #0
@o:	cpx #NUM_GOOMBAS
	beq @done
	lda GoombaXLo,x
	sta Objects_X,x
	lda GoombaXHi,x
	sta Objects_XHi,x
	lda GoombaYLo,x
	sta Objects_Y,x
	lda GoombaYHi,x
	sta Objects_YHi,x
	lda #OBJSTATE_WAITING
	sta Objects_State,x
	inx
	bne @o
@done:	lda #32
	sta NextCol
	rts

; ---------------------------------------------------------------------------
; Initial nametable fill: world columns 0..31 (rendering is off)
; ---------------------------------------------------------------------------
InitNametables:
	lda #0
	sta Temp_Var16
@c:	lda Temp_Var16
	jsr BuildColumn
	jsr UploadColumn
	inc Temp_Var16
	lda Temp_Var16
	cmp #32
	bne @c
	rts

; ---------------------------------------------------------------------------
; BuildColumn: A = world column (16px).  Fills ColBufL/R + ColAttr.
; Each 16x16 tile is expanded with the original Tile_Layout_TS1 tables.
; ---------------------------------------------------------------------------
BuildColumn:
	sta Temp_Var1			; w
	lsr a
	lsr a
	lsr a
	lsr a
	sta Temp_Var2			; screen
	and #1
	asl a
	asl a
	ora #$20
	sta ColAddrHi
	lda Temp_Var1
	and #$0F
	sta Temp_Var3			; col in screen
	asl a
	sta ColAddrLo
	lda Temp_Var3
	lsr a
	sta ColAttrLo
	lda #0
	sta PtrA
	lda Temp_Var2
	clc
	adc #>MapData
	sta PtrA+1

	lda #0
	sta Temp_Var5			; row
@row:	asl a
	asl a
	asl a
	asl a
	ora Temp_Var3
	tay
	lda (PtrA),y
	tay
	lda Temp_Var5
	asl a
	tax
	lda TileUL,y
	sta ColBufL,x
	lda TileLL,y
	sta ColBufL+1,x
	lda TileUR,y
	sta ColBufR,x
	lda TileLR,y
	sta ColBufR+1,x
	inc Temp_Var5
	lda Temp_Var5
	cmp #MAP_ROWS
	bne @row

	; ---- attribute bytes for this 32px column pair ----
	lda Temp_Var3
	and #$0E
	sta Temp_Var6			; c0 (even column)
	lda #0
	sta Temp_Var5			; ay
@att:	lda Temp_Var5
	asl a
	sta Temp_Var7			; r0
	clc
	adc #1
	cmp #MAP_ROWS
	bcc @r1ok
	lda #MAP_ROWS-1
@r1ok:	sta Temp_Var8			; r1 (clamped)
	; top-left
	lda Temp_Var7
	asl a
	asl a
	asl a
	asl a
	ora Temp_Var6
	tay
	jsr PalAt
	sta Temp_Var9
	; top-right
	lda Temp_Var7
	asl a
	asl a
	asl a
	asl a
	ora Temp_Var6
	tay
	iny
	jsr PalAt
	asl a
	asl a
	ora Temp_Var9
	sta Temp_Var9
	; bottom-left
	lda Temp_Var8
	asl a
	asl a
	asl a
	asl a
	ora Temp_Var6
	tay
	jsr PalAt
	asl a
	asl a
	asl a
	asl a
	ora Temp_Var9
	sta Temp_Var9
	; bottom-right
	lda Temp_Var8
	asl a
	asl a
	asl a
	asl a
	ora Temp_Var6
	tay
	iny
	jsr PalAt
	asl a
	asl a
	asl a
	asl a
	asl a
	asl a
	ora Temp_Var9
	ldx Temp_Var5
	sta ColAttr,x
	inc Temp_Var5
	lda Temp_Var5
	cmp #8
	bne @att
	lda #1
	sta BuildDone
	rts

; tile palette (upper 2 bits of tile id) at (PtrA),y
PalAt:	lda (PtrA),y
	asl a
	rol a
	rol a
	and #3
	rts

; ---------------------------------------------------------------------------
; UploadColumn: write the buffered column to the nametables (vblank / blanked)
; ---------------------------------------------------------------------------
UploadColumn:
	lda CtrlShadow			; +32 increment (never changes the NMI bit)
	ora #$04
	sta PPU_CTL1
	lda ColAddrHi
	sta PPU_VADDR
	lda ColAddrLo
	sta PPU_VADDR
	ldx #0
@l:	lda ColBufL,x
	sta PPU_VDATA
	inx
	cpx #MAP_ROWS*2
	bne @l
	lda ColAddrHi
	sta PPU_VADDR
	lda ColAddrLo
	clc
	adc #1
	sta PPU_VADDR
	ldx #0
@r:	lda ColBufR,x
	sta PPU_VDATA
	inx
	cpx #MAP_ROWS*2
	bne @r
	lda CtrlShadow			; back to +1 increment
	sta PPU_CTL1
	ldx #0
@a:	lda ColAddrHi
	clc
	adc #3
	sta PPU_VADDR
	txa
	asl a
	asl a
	asl a
	clc
	adc #$C0
	clc
	adc ColAttrLo
	sta PPU_VADDR
	lda ColAttr,x
	sta PPU_VDATA
	inx
	cpx #8
	bne @a
	rts

; ===========================================================================
; GAME FRAME
; ===========================================================================
GameFrame:
	inc Counter_1
	; Counter_Wiggly = (Counter_Wiggly & $F0) - $90   (PRG008 Player_DoGameplay)
	lda Counter_Wiggly
	and #$F0
	sec
	sbc #$90
	sta Counter_Wiggly

	lda Dead
	beq @alive
	jsr DeadUpdate
	jmp @draw
@alive:
	jsr PlayerUpdate
	jsr ObjectsUpdate
	jsr CheckHits
	jsr UpdateCamera
	jsr StreamColumn
	jsr CheckEnd
@draw:	jsr SelectFrame
	jsr DrawAll
	rts

; ---------------------------------------------------------------------------
; Player: order follows Player_Control / GndMov_Small in prg008:
;   apply X vel -> |XVel|,MoveLR -> apply Y vel (if airborne) ->
;   GroundHControl -> JumpFlyFlutter      (collision resolution added between)
; ---------------------------------------------------------------------------
PlayerUpdate:
	; facing follows d-pad (Player_FlipBits: $40 = facing right)
	lda Pad_Holding
	and #PAD_RIGHT
	beq @nr
	lda #SPR_HFLIP
	sta Player_FlipBits
@nr:	lda Pad_Holding
	and #PAD_LEFT
	beq @nl
	lda #0
	sta Player_FlipBits
@nl:
	jsr Player_ApplyXVelocity	; (original)
	jsr Player_ResolveX
	jsr Player_ClampWorld

	lda #0
	sta Player_SlideRate
	ldy #$02			; Y = 2 (moving right)
	lda Player_XVel
	bpl @pos
	jsr Negate
	dey				; Y = 1 (moving left)
@pos:	bne @nz
	tay				; velocity 0 -> Y = 0
@nz:	sta Temp_Var3			; |XVel|
	sty Player_MoveLR

	lda Player_InAir
	beq @ground
	jsr Player_ApplyYVelocity	; (original)
	jsr Player_ResolveY
@ground:
	jsr Player_GroundHControl	; (original)
	jsr Player_JumpFlyFlutter	; (original)
	jsr Player_GroundCheck

	; fell into a pit?
	lda Player_YHi
	cmp #2
	bcc @ok
	jsr StartDeath
@ok:	rts

Player_ClampWorld:
	; left edge of screen is a wall (SMB3 does not let you leave the camera)
	lda Player_XHi
	cmp ScrollXHi
	bcc @fixl
	bne @chkr
	lda Player_X
	cmp ScrollXLo
	bcs @chkr
@fixl:	lda ScrollXLo
	sta Player_X
	lda ScrollXHi
	sta Player_XHi
	lda Player_XVel
	bpl @chkr
	lda #0
	sta Player_XVel
@chkr:	lda Player_XHi
	cmp #SCREENS-1
	bcc @r
	lda Player_X
	cmp #$F0
	bcc @r
	lda #$EF
	sta Player_X
@r:	rts

; ---------------------------------------------------------------------------
; Tile access.  TX_Hi:TX_Lo / TY_Hi:TY_Lo = pixel coordinates -> tile id in A
; ---------------------------------------------------------------------------
TileAt:
	lda TX_Hi
	cmp #SCREENS
	bcs @wall
	lda TY_Lo
	lsr a
	lsr a
	lsr a
	lsr a
	sta TileTmp
	lda TY_Hi
	asl a
	asl a
	asl a
	asl a
	ora TileTmp
	sec
	sbc #MAP_FIRST_ROW
	bcc @sky
	cmp #MAP_ROWS
	bcs @sky
	asl a
	asl a
	asl a
	asl a
	sta TilePtr
	lda TX_Lo
	lsr a
	lsr a
	lsr a
	lsr a
	ora TilePtr
	sta TilePtr
	lda TX_Hi
	clc
	adc #>MapData
	sta TilePtr+1
	ldy #0
	lda (TilePtr),y
	rts
@sky:	lda #$80
	rts
@wall:	lda #$53			; level edges behave like solid ground
	rts

; carry set if the tile at TX,TY is solid
SolidAt:
	jsr TileAt
	tay
	lda SolidLUT,y
	lsr a
	rts

; Player probe helpers --------------------------------------------------------
; Probe the player's body column at TX (rows Y+18 and Y+30); carry = solid
ProbeBodyColumn:
	lda Player_Y
	clc
	adc #18
	sta TY_Lo
	lda Player_YHi
	adc #0
	sta TY_Hi
	jsr SolidAt
	bcs @r
	lda Player_Y
	clc
	adc #30
	sta TY_Lo
	lda Player_YHi
	adc #0
	sta TY_Hi
	jsr SolidAt
@r:	rts

; Probe left/right foot (X+3, X+12) at row TY; carry = solid
ProbeFeet:
	lda Player_X
	clc
	adc #3
	sta TX_Lo
	lda Player_XHi
	adc #0
	sta TX_Hi
	jsr SolidAt
	bcs @r
	lda Player_X
	clc
	adc #12
	sta TX_Lo
	lda Player_XHi
	adc #0
	sta TX_Hi
	jsr SolidAt
@r:	rts

Player_ResolveX:
	lda Player_XVel
	beq @done
	bmi @left
	lda Player_X			; moving right: right edge = X+12
	clc
	adc #12
	sta TX_Lo
	lda Player_XHi
	adc #0
	sta TX_Hi
	jsr ProbeBodyColumn
	bcc @done
	lda TX_Lo
	and #$F0
	sec
	sbc #13				; X = tileLeft - 13
	sta Player_X
	lda TX_Hi
	sbc #0
	sta Player_XHi
	lda #0
	sta Player_XVel
	sta Player_XVelFrac
@done:	rts
@left:	lda Player_X			; moving left: left edge = X+3
	clc
	adc #3
	sta TX_Lo
	lda Player_XHi
	adc #0
	sta TX_Hi
	jsr ProbeBodyColumn
	bcc @done
	lda TX_Lo
	and #$F0
	clc
	adc #13				; X = tileRight - 3
	sta Player_X
	lda TX_Hi
	sta Player_XHi
	lda #0
	sta Player_XVel
	sta Player_XVelFrac
	rts

Player_ResolveY:
	lda Player_YVel
	bmi @up
	lda Player_Y			; feet row = Y+32
	clc
	adc #32
	sta TY_Lo
	lda Player_YHi
	adc #0
	sta TY_Hi
	jsr ProbeFeet
	bcc @done
	lda TY_Lo			; land on top of the tile
	and #$F0
	sec
	sbc #32
	sta Player_Y
	lda TY_Hi
	sbc #0
	sta Player_YHi
	lda #0
	sta Player_YVel
	sta Player_YVelFrac
	sta Player_InAir
@done:	rts
@up:	lda Player_Y			; head row = Y+16 (small Mario)
	clc
	adc #16
	sta TY_Lo
	lda Player_YHi
	adc #0
	sta TY_Hi
	jsr ProbeFeet
	bcc @done
	lda TY_Lo			; bonk: head just below the tile
	and #$F0
	sta Player_Y
	lda TY_Hi
	sta Player_YHi
	lda #0
	sta Player_YVel
	sta Player_YVelFrac
	rts

Player_GroundCheck:
	lda Player_InAir
	bne @done
	lda Player_Y
	clc
	adc #32
	sta TY_Lo
	lda Player_YHi
	adc #0
	sta TY_Hi
	jsr ProbeFeet
	bcs @done
	lda #1				; walked off a ledge
	sta Player_InAir
@done:	rts

; ---------------------------------------------------------------------------
; Camera: follow the player, never scroll back left
; ---------------------------------------------------------------------------
UpdateCamera:
	lda Player_X
	sec
	sbc #$80
	sta Temp_Var1
	lda Player_XHi
	sbc #0
	bcc @done			; target < 0
	sta Temp_Var2
	cmp ScrollXHi
	bcc @done
	bne @set
	lda Temp_Var1
	cmp ScrollXLo
	bcc @done
@set:	lda Temp_Var1
	sta ScrollXLo
	lda Temp_Var2
	sta ScrollXHi
	cmp #MAX_SCROLL_HI
	bcc @done
	lda #MAX_SCROLL_HI
	sta ScrollXHi
	lda #0
	sta ScrollXLo
@done:	rts

; Stream one new world column per frame into the off-screen nametable half
StreamColumn:
	lda ColPending
	bne @done
	lda ScrollXLo
	lsr a
	lsr a
	lsr a
	lsr a
	sta Temp_Var1
	lda ScrollXHi
	asl a
	asl a
	asl a
	asl a
	ora Temp_Var1
	clc
	adc #16
	sta Temp_Var2			; rightmost column that must be on screen
	lda NextCol
	cmp #LAST_COL+1
	bcs @done
	cmp Temp_Var2
	beq @do
	bcs @done
@do:	jsr BuildColumn
	lda #1
	sta ColPending
	inc NextCol
@done:	rts

CheckEnd:
	lda Player_XHi
	cmp #SCREENS-1
	bcc @r
	lda Player_X
	cmp #$E0
	bcc @r
	jmp Reset			; reached the end card: loop the demo
@r:	rts

; ---------------------------------------------------------------------------
; Objects
; ---------------------------------------------------------------------------
ObjectsUpdate:
	ldx #0
@next:	cpx #NUM_OBJS
	beq @done
	stx CurSlot
	stx SlotIndexBackup
	lda Objects_State,x
	beq @skip
	cmp #OBJSTATE_WAITING
	beq @wait
	cmp #OBJSTATE_SQUASHED
	beq @squash
	jsr Obj_Goomba
	jmp @skip
@wait:	jsr Obj_Wake
	jmp @skip
@squash:
	dec Objects_Timer,x
	bne @skip
	lda #OBJSTATE_EMPTY
	sta Objects_State,x
@skip:	ldx CurSlot
	inx
	jmp @next
@done:	rts

; wake an object once it is within 16px of the right screen edge
Obj_Wake:
	lda Objects_X,x
	sec
	sbc ScrollXLo
	sta Temp_Var1
	lda Objects_XHi,x
	sbc ScrollXHi
	bmi @go				; already behind the camera edge
	bne @no
	lda Temp_Var1
	cmp #$F0
	bcc @go
@no:	rts
@go:	lda #OBJSTATE_NORMAL
	sta Objects_State,x
	lda #0
	sta Objects_FlipBits,x		; ObjInit_GroundTroop: face the Player (to the left)
	rts

; Goomba: normal-state path of ObjNorm_GroundTroop (prg004)
Obj_Goomba:
	; Object_DeleteOffScreen: gone when far left of the camera or fallen out
	lda Objects_YHi,x
	cmp #2
	bcs @kill
	lda Objects_X,x
	sec
	sbc ScrollXLo
	lda Objects_XHi,x
	sbc ScrollXHi
	bpl @live
	lda Objects_X,x
	sec
	sbc ScrollXLo
	cmp #$C0			; more than 64px left of the camera?
	bcs @live
@kill:	lda #OBJSTATE_EMPTY
	sta Objects_State,x
	rts
@live:
	lda Objects_FlipBits,x
	asl a
	asl a
	rol a
	and #$01
	tay				; Y = 1 if flipped (walking right)
	lda GroundTroop_XVel,y
	sta Objects_XVel,x
	lda Objects_Var5,x
	lsr a
	lsr a
	and #$01
	sta Objects_Frame,x

	jsr Object_Move			; (original) standard object movements

	ldy #$02			; LRBounce_Vel = 0 -> index 2
	lda Objects_Var7,x
	clc
	adc PRG004_B353,y
	sta Objects_Var7,x
	bcc @nc
	inc Objects_Var5,x
@nc:
	lda Objects_DetStat,x
	and #$04
	bne @gnd
	lda Objects_DetStat,x
	and #$08
	beq @air
	lda #$01
	sta Objects_YVel,x
@air:	sta Objects_Var5,x		; (as in the original: freeze animation in air)
	jmp @wall
@gnd:	jsr Object_HitGround		; (original) align to floor
@wall:	lda Objects_DetStat,x
	and #$03
	beq @done
	jsr Object_FlipFace		; (original) turn around
@done:	rts

; Replacement for Object_WorldDetect4: sets Objects_DetStat
;   bit0 hit wall moving right, bit1 hit wall moving left, bit2 ground, bit3 ceiling
Object_WorldDetect4:
	lda #0
	sta Objects_DetStat,x
	lda Objects_XVel,x
	beq @vert
	bmi @left
	lda Objects_X,x			; right edge = X+13, mid height
	clc
	adc #13
	sta TX_Lo
	lda Objects_XHi,x
	adc #0
	sta TX_Hi
	jsr @midY
	jsr SolidAt
	bcc @vert
	lda TX_Lo
	and #$F0
	sec
	sbc #14
	sta Objects_X,x
	lda TX_Hi
	sbc #0
	sta Objects_XHi,x
	lda #1
	sta Objects_DetStat,x
	bne @vert
@left:	lda Objects_X,x			; left edge = X+2
	clc
	adc #2
	sta TX_Lo
	lda Objects_XHi,x
	adc #0
	sta TX_Hi
	jsr @midY
	jsr SolidAt
	bcc @vert
	lda TX_Lo
	and #$F0
	clc
	adc #14
	sta Objects_X,x
	lda TX_Hi
	sta Objects_XHi,x
	lda #2
	sta Objects_DetStat,x
@vert:	lda Objects_YVel,x
	bmi @done			; rising: ignore ceiling
	lda Objects_Y,x			; feet row = Y+16
	clc
	adc #16
	sta TY_Lo
	lda Objects_YHi,x
	adc #0
	sta TY_Hi
	lda Objects_X,x
	clc
	adc #3
	sta TX_Lo
	lda Objects_XHi,x
	adc #0
	sta TX_Hi
	jsr SolidAt
	bcs @ground
	lda Objects_X,x
	clc
	adc #12
	sta TX_Lo
	lda Objects_XHi,x
	adc #0
	sta TX_Hi
	jsr SolidAt
	bcc @done
@ground:
	lda Objects_DetStat,x
	ora #$04
	sta Objects_DetStat,x
@done:	ldx SlotIndexBackup
	rts
@midY:	lda Objects_Y,x
	clc
	adc #8
	sta TY_Lo
	lda Objects_YHi,x
	adc #0
	sta TY_Hi
	rts

; original code indexes this table for OA2_USE16BITX (vertical levels only)
ObjectGroup_Attributes2:
	.byte 0

; ---------------------------------------------------------------------------
; Player <-> Goomba interaction (simplified; the original is Player_HitEnemy)
; ---------------------------------------------------------------------------
CheckHits:
	ldx #0
@n:	cpx #NUM_OBJS
	bne @go
	rts
@go:	lda Objects_State,x
	cmp #OBJSTATE_NORMAL
	bne @next
	; dx = obj.X - player.X must be in [-10, 10]
	lda Objects_X,x
	sec
	sbc Player_X
	sta Temp_Var1
	lda Objects_XHi,x
	sbc Player_XHi
	beq @xpos
	cmp #$FF
	bne @next
	lda Temp_Var1
	cmp #$F6
	bcc @next
	bcs @ychk
@xpos:	lda Temp_Var1
	cmp #11
	bcs @next
@ychk:	; dy = obj.Y - player.Y must be in [1, 31]
	lda Objects_Y,x
	sec
	sbc Player_Y
	sta Temp_Var2
	lda Objects_YHi,x
	sbc Player_YHi
	bne @next
	lda Temp_Var2
	beq @next
	cmp #32
	bcs @next
	; overlap: stomp if falling onto the top half of the Goomba
	lda Player_YVel
	bmi @hurt
	lda Temp_Var2
	cmp #24
	bcc @hurt
	lda #OBJSTATE_SQUASHED
	sta Objects_State,x
	lda #30
	sta Objects_Timer,x
	lda #3
	sta Objects_Frame,x
	lda #0
	sta Objects_XVel,x
	lda #$D0
	sta Player_YVel			; bounce
	lda #1
	sta Player_InAir
@next:	inx
	jmp @n
@hurt:	jmp StartDeath

; ---------------------------------------------------------------------------
; Death: small hop, then fall out of the level, then restart
; ---------------------------------------------------------------------------
StartDeath:
	lda #1
	sta Dead
	lda #$C0
	sta Player_YVel
	lda #0
	sta Player_XVel
	sta Player_SquashTimer
	rts

DeadUpdate:
	inc Player_SquashTimer
	lda Player_SquashTimer
	cmp #20
	bcc @hold
	lda Player_YVel
	clc
	adc #4
	sta Player_YVel
	jsr Player_ApplyYVelocity	; (original)
@hold:	lda Player_SquashTimer
	cmp #150
	bcc @r
	jmp Reset
@r:	rts

; ---------------------------------------------------------------------------
; Mario animation frame (indices into MarioFrameL/R; see assets.inc)
;   0 stand/walk A ($3E)  1 walk B ($3F)  2 jump ($40)  3 skid ($41)
;   4 fast jump ($4E)     5 dying ($4B)
; ---------------------------------------------------------------------------
SelectFrame:
	lda Dead
	beq @a
	lda #5
	sta Player_Frame
	rts
@a:	lda Player_InAir
	beq @gnd
	lda Player_XVel
	bpl @p
	jsr Negate
@p:	cmp #PLAYER_TOPRUNSPEED
	lda #2
	bcc @s
	lda #4
@s:	sta Player_Frame
	rts
@gnd:	lda Player_XVel
	beq @stand
	; skid: holding the opposite direction
	bmi @movl
	lda Pad_Holding
	and #PAD_LEFT
	bne @skid
	beq @walk
@movl:	lda Pad_Holding
	and #PAD_RIGHT
	beq @walk
@skid:	lda #3
	sta Player_Frame
	rts
@walk:	lda Player_XVel
	bpl @abs
	jsr Negate
@abs:	lsr a
	lsr a
	lsr a
	tay
	inc Player_WalkAnimTicks
	lda Player_WalkAnimTicks
	cmp Player_WalkAnimTickMax,y
	bcc @keep
	lda #0
	sta Player_WalkAnimTicks
	lda WalkToggle
	eor #1
	sta WalkToggle
@keep:	lda WalkToggle
	sta Player_Frame
	rts
@stand:	lda #0
	sta WalkToggle
	sta Player_WalkAnimTicks
	sta Player_Frame
	rts

; ---------------------------------------------------------------------------
; Sprites
; ---------------------------------------------------------------------------
DrawAll:
	lda #0
	sta SprIdx
	jsr DrawMario
	ldx #0
@o:	cpx #NUM_OBJS
	beq @hide
	stx CurSlot
	lda Objects_State,x
	cmp #OBJSTATE_NORMAL
	beq @d
	cmp #OBJSTATE_SQUASHED
	bne @nx
@d:	jsr DrawGoomba
@nx:	ldx CurSlot
	inx
	bne @o
@hide:	ldx SprIdx
	lda #$FF
@h:	sta Sprite_RAM,x
	inx
	inx
	inx
	inx
	bne @h
	rts

; push one sprite: Temp_Var1 = x, Temp_Var2 = y(oam), Temp_Var3 = tile, Temp_Var4 = attr
PutSprite:
	ldy SprIdx
	lda Temp_Var2
	sta Sprite_RAM,y
	lda Temp_Var3
	sta Sprite_RAM+1,y
	lda Temp_Var4
	sta Sprite_RAM+2,y
	lda Temp_Var1
	sta Sprite_RAM+3,y
	iny
	iny
	iny
	iny
	sty SprIdx
	rts

DrawMario:
	lda Player_X
	sec
	sbc ScrollXLo
	sta Temp_Var5			; screen x
	; oam y = (Y + 16) - 192 - 1 = Y - 177
	lda Player_Y
	sec
	sbc #<(LEVEL_TOP_PX-16+1)
	sta Temp_Var6
	lda Player_YHi
	sbc #>(LEVEL_TOP_PX-16+1)
	bne @off
	ldx Player_Frame
	lda MarioFrameL,x
	sta Temp_Var7
	lda MarioFrameR,x
	sta Temp_Var8
	lda Player_FlipBits
	and #SPR_HFLIP
	sta Temp_Var9			; attr (palette 0 + flip)
	beq @noswap
	lda Temp_Var7			; facing right: swap halves
	ldy Temp_Var8
	sty Temp_Var7
	sta Temp_Var8
@noswap:
	lda Temp_Var5
	sta Temp_Var1
	lda Temp_Var6
	sta Temp_Var2
	lda Temp_Var7
	sta Temp_Var3
	lda Temp_Var9
	sta Temp_Var4
	jsr PutSprite
	lda Temp_Var5
	clc
	adc #8
	sta Temp_Var1
	lda Temp_Var8
	sta Temp_Var3
	lda Temp_Var9
	ldx Player_Frame
	cpx #5
	bne @a
	lda #SPR_HFLIP			; dying frame is mirrored
@a:	sta Temp_Var4
	jsr PutSprite
@off:	rts

DrawGoomba:
	lda Objects_X,x
	sec
	sbc ScrollXLo
	sta Temp_Var5
	lda Objects_XHi,x
	sbc ScrollXHi
	bne @off			; off screen
	lda Objects_Y,x
	sec
	sbc #<(LEVEL_TOP_PX+1)
	sta Temp_Var6
	lda Objects_YHi,x
	sbc #>(LEVEL_TOP_PX+1)
	bne @off
	lda Objects_Frame,x
	cmp #3
	beq @sq
	cmp #1
	beq @f1
	lda #GOOMBA_A
	sta Temp_Var7
	lda #GOOMBA_B
	sta Temp_Var8
	jmp @put
@f1:	lda #GOOMBA_B
	sta Temp_Var7
	lda #GOOMBA_A
	sta Temp_Var8
	jmp @put
@sq:	lda #GOOMBA_SQ
	sta Temp_Var7
	sta Temp_Var8
@put:	lda Temp_Var5
	sta Temp_Var1
	lda Temp_Var6
	sta Temp_Var2
	lda Temp_Var7
	sta Temp_Var3
	lda #$03			; sprite palette 3
	sta Temp_Var4
	jsr PutSprite
	lda Temp_Var5
	clc
	adc #8
	bcs @off			; right half would wrap
	sta Temp_Var1
	lda Temp_Var8
	sta Temp_Var3
	lda #$03
	ldy Objects_Frame,x
	cpy #3
	bne @b
	ora #SPR_HFLIP
@b:	sta Temp_Var4
	jsr PutSprite
@off:	rts

; ===========================================================================
; DATA
; ===========================================================================
.segment "RODATA"
	.align 256
MapData:	.incbin "../build/map.bin"
TileUL:		.incbin "../build/tl_ul.bin"
TileUR:		.incbin "../build/tl_ur.bin"
TileLL:		.incbin "../build/tl_ll.bin"
TileLR:		.incbin "../build/tl_lr.bin"
SolidLUT:	.incbin "../build/solid.bin"
PaletteData:	.incbin "../build/pal.bin"
	MARIO_FRAME_TABLE
	GOOMBA_TABLE

; ===========================================================================
; Original SMB3 physics (generated from the disassembly)
; ===========================================================================
.segment "CODE"
.include "smb3_physics.s"

.segment "VECTORS"
	.word NMI, NMI, NMI		; FDS NMI vectors #1-#3 ($DFF6/$DFF8/$DFFA)
	.word Reset			; reset ($DFFC), entered by the BIOS after loading
	.word IRQ			; IRQ ($DFFE)
