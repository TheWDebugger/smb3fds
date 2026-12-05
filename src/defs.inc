.ifndef DEFS_INC
DEFS_INC = 1
; ---------------------------------------------------------------------------
; defs.inc - constants + RAM map for the SMB3 1-1 FDS port
; Names match the Southbird SMB3 disassembly so extracted routines assemble
; unchanged.  All variables are equates (no linker symbols needed).
; ---------------------------------------------------------------------------

; ---- hardware ----
PPU_CTL1   = $2000
PPU_CTL2   = $2001
PPU_STAT   = $2002
PPU_OAMADR = $2003
PPU_SCROLL = $2005
PPU_VADDR  = $2006
PPU_VDATA  = $2007
OAM_DMA    = $4014
JOY1       = $4016
FDS_IRQ_TIMER_CTL = $4022
FDS_SHADOW_4025   = $FA      ; BIOS keeps a copy of $4025 here
FDS_PPUCTL_SHADOW = $0100    ; BIOS NMI selects the game NMI vector from bits 7-6

; ---- controller / sprite bits (from smb3.asm) ----
PAD_A      = $80
PAD_B      = $40
PAD_SELECT = $20
PAD_START  = $10
PAD_UP     = $08
PAD_DOWN   = $04
PAD_LEFT   = $02
PAD_RIGHT  = $01
SPR_HFLIP  = %01000000
SPR_VFLIP  = %10000000

; ---- physics constants (from smb3.asm / prg024.asm) ----
PLAYER_TOPWALKSPEED  = $18
PLAYER_TOPRUNSPEED   = $28
PLAYER_TOPPOWERSPEED = $38
PLAYER_MAXSPEED      = $40
PLAYER_JUMP          = $C8      ; -$38
PLAYER_TAILWAG_YVEL  = $10
PLAYER_FLY_YVEL      = $E8      ; -$18
FALLRATE_MAX         = $40
OBJECT_MAXFALL           = $40
OBJECT_MAXFALLINWATER    = $10
OBJECT_MAXWATERUPWARD    = $E8   ; -$18
OBJECT_FALLRATE          = $03
OBJECT_FALLRATEINWATER   = $01
OBJSTATE_NORMAL      = 2
OA2_USE16BITX        = %00001000
PLAYERSUIT_FROG      = 4
SND_PLAYERJUMP       = $01

; ---- game-specific state values (this port) ----
OBJSTATE_EMPTY    = 0
OBJSTATE_WAITING  = 1      ; not yet scrolled into range
OBJSTATE_SQUASHED = 3
NUM_OBJS          = 8

; Player frames (smb3.asm)
PF_WALKSMALL_BASE    = $3E
PF_JUMPFALLSMALL     = $40
PF_SKID_SMALL        = $41
PF_FASTJUMPFALLSMALL = $4E
PF_DIE               = $4B

; ---------------------------------------------------------------------------
; ZERO PAGE
; NOTE: like the original, every X/Y pair of per-entity arrays is separated by
; the same stride (9 = Player + 8 objects), because Player_ApplyVelocity /
; Object_AddVelFrac index the Y variant by adding (Player_YVel - Player_XVel).
; ---------------------------------------------------------------------------
Temp_Var1  = $00
Temp_Var2  = $01
Temp_Var3  = $02
Temp_Var4  = $03
Temp_Var5  = $04
Temp_Var6  = $05
Temp_Var7  = $06
Temp_Var8  = $07
Temp_Var9  = $08
Temp_Var10 = $09
Temp_Var11 = $0A
Temp_Var12 = $0B
Temp_Var13 = $0C
Temp_Var14 = $0D
Temp_Var15 = $0E
Temp_Var16 = $0F

Counter_1       = $10
Pad_Holding     = $11
Pad_Input       = $12
Pad_Last        = $13
Player_Suit     = $14
Player_InAir    = $15
Player_FlipBits = $16
SlotIndexBackup = $17
Player_Frame    = $18
NMI_Ready       = $19
ScrollXLo       = $1A
ScrollXHi       = $1B
NextCol         = $1C     ; next world column (16px) to stream into the nametables
ColPending      = $1D     ; 1 = column buffer ready for the NMI to upload
TilePtr         = $1E     ; 16-bit pointer
TileTmp         = $20
TX_Lo           = $21     ; probe coordinates (16 bit)
TX_Hi           = $22
TY_Lo           = $23
TY_Hi           = $24
WalkToggle      = $25
Dead            = $26
CurSlot         = $27
SprIdx          = $28     ; running OAM offset
PtrA            = $29     ; scratch 16-bit pointer
PtrB            = $2B
MapScreens      = $2D
GroundedProbe   = $2E
CtrlShadow      = $2F     ; PPU_CTL1 value without the nametable bits (bit7 = NMI enable)

Player_XHi      = $30
Objects_XHi     = $31
Player_YHi      = $39
Objects_YHi     = $3A
Player_X        = $42
Objects_X       = $43
Player_Y        = $4B
Objects_Y       = $4C
Player_XVel     = $54
Objects_XVel    = $55
Player_YVel     = $5D
Objects_YVel    = $5E
Objects_DetStat = $66     ; 8 bytes ($66-$6D)

; ---------------------------------------------------------------------------
; RAM ($0200+)
; ---------------------------------------------------------------------------
Sprite_RAM      = $0200   ; 256-byte OAM shadow
Player_XVelFrac = $0300   ; stride 9 from Player_YVelFrac (see note)
Objects_XVelFrac= $0301
Player_YVelFrac = $0309
Objects_YVelFrac= $030A

Player_AllowAirJump   = $0320
Sound_QPlayer         = $0321
Player_StarInv        = $0322
Player_Power          = $0323
Player_IsHolding      = $0324
Player_Flip           = $0325
Player_WagCount       = $0326
Player_FlyTime        = $0327
Player_mGoomba        = $0328
Player_Kuribo         = $0329
Player_UphillFlag     = $032A
Player_UphillSpeedIdx = $032B
Player_WalkAnimTicks  = $032C
Player_Slide          = $032D
Player_RunFlag        = $032E
Player_Slippery       = $032F
Player_MoveLR         = $0330
Player_XVelAdj        = $0331
Counter_Wiggly        = $0332
Player_SlideRate      = $0333
Level_7Vertical       = $0334
ObjGroupRel_Idx       = $0335
Object_SlopeHeight    = $0336
Object_VelCarry       = $0337
Player_WalkFrameIdx   = $0338
Player_SquashTimer    = $0339
BuildDone             = $033A
Level_VertScroll      = $033B

Objects_State         = $0340
Objects_Frame         = $0348
Objects_FlipBits      = $0350
Objects_InWater       = $0358
Objects_TargetingXVal = $0360
Objects_Var5          = $0368
Objects_Var7          = $0370
Objects_Var1          = $0378
Objects_Timer         = $0380

; column streaming buffers (filled by main thread, consumed in NMI)
ColBufL    = $0400        ; 30 bytes: left 8px column  (nametable cells)
ColBufR    = $0420        ; 30 bytes: right 8px column
ColAttr    = $0440        ; 8 attribute bytes
ColAddrHi  = $0448        ; nametable base high byte ($20 or $24)
ColAddrLo  = $0449        ; cell column within nametable (0..30)
ColAttrLo  = $044A        ; attribute-column offset (0..7)

; world / map geometry
MAP_FIRST_ROW  = 12       ; map rows stored: 12..26 (15 rows = 240 px)
MAP_ROWS       = 15
LEVEL_TOP_PX   = 192      ; MAP_FIRST_ROW * 16
SCREENS        = 11
LAST_COL       = SCREENS*16-1
MAX_SCROLL_HI  = SCREENS-1

.endif
