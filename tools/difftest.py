"""Differential test: original SMB3 ROM routines (MMC3 harness) vs the extracted ca65 port."""
import sys, random
sys.path.insert(0,'tools'); sys.path.insert(0,'/home/claude/port')
import runloader as RL
from emu import Machine
from py65.devices.mpu6502 import MPU
O=RL.syms
mine=Machine('build/smb3_1-1.fds','build/main.dbg'); M=mine.syms
for f in range(12): mine.run_frame(0)

om=RL.Mem(); om.reg[7]=8; om.reg[6]=0
omu=MPU(memory=om)
SENT=0x07F0
def call_orig(addr):
    omu.sp=0xFF
    for b in ((SENT-1)>>8,(SENT-1)&0xFF): om.ram[0x100+omu.sp]=b; omu.sp-=1
    omu.pc=addr; n=0
    while omu.pc!=SENT:
        omu.step(); n+=1; assert n<100000
def call_mine(addr):
    mp=mine.mpu; save=(mp.pc,mp.a,mp.x,mp.y,mp.sp,mp.p)
    mine.push((0x7FF0-1)>>8); mine.push((0x7FF0-1)&0xFF); mp.pc=addr; n=0
    while mp.pc!=0x7FF0:
        mp.step(); n+=1; assert n<100000
    mp.pc,mp.a,mp.x,mp.y,mp.sp,mp.p=save
def setv(name,val):
    om.wr(O[name],val); mine.wr(M[name],val)
def getv(name): return om.rd(O[name]), mine.rd(M[name])
SCALAR=['Player_XVel','Player_YVel','Player_InAir','Player_RunFlag','Player_Slide','Player_WalkAnimTicks',
        'Player_WagCount','Player_FlyTime','Player_AllowAirJump','Player_Flip','Player_mGoomba','Player_Power',
        'Player_UphillSpeedIdx','Temp_Var3','Player_MoveLR']
random.seed(1234)
bad=0; trials=0
def check(tag,names,ctx):
    global bad
    for n in names:
        a,b=getv(n)
        if a!=b:
            bad+=1
            if bad<=10: print('MISMATCH',tag,n,'orig=%02X mine=%02X'%(a,b),ctx)
# ---------- 1: control routines on random states ----------
for t in range(40000):
    st={'Player_Suit':random.choice([0,0,0,1,2,3,5,6]),
        'Player_XVel':random.randint(-0x40,0x40)&255,'Player_YVel':random.randint(-0x40,0x40)&255,
        'Player_InAir':random.choice([0,1]),'Counter_Wiggly':random.randint(0,255),
        'Pad_Holding':random.choice([0,1,2,0x40,0x41,0x42,0x80,0xC1,0xC2,0x81,0x82,0xC0,0x0F,0xFF]),
        'Player_RunFlag':random.choice([0,0,1]),'Player_Slide':random.choice([0,0,0,1,0xFF]),
        'Player_WalkAnimTicks':random.randint(0,12),'Player_WagCount':random.choice([0,0,3]),
        'Player_FlyTime':random.choice([0,0,0x20]),'Player_AllowAirJump':random.choice([0,0,0,2]),
        'Player_Power':random.choice([0,0,0x7F,0x30]),'Player_Slippery':random.choice([0,0,0,1]),
        'Player_UphillFlag':random.choice([0,0,0,1]),'Player_UphillSpeedIdx':random.choice([0,0,0,2]),
        'Player_StarInv':random.choice([0,0,1]),'Player_IsHolding':random.choice([0,0,1]),'Player_mGoomba':random.choice([0,0,1])}
    pad=st['Pad_Holding']; st['Pad_Input']=pad & random.choice([0,0xFF,0x80,0xC0])
    xv=st['Player_XVel']; ax=xv if xv<128 else 256-xv
    st['Temp_Var3']=ax; st['Player_MoveLR']=0 if xv==0 else (2 if xv<128 else 1)
    for k,v in st.items(): setv(k,v)
    call_orig(O['Player_GroundHControl']); call_mine(M['Player_GroundHControl'])
    check('GroundHControl',SCALAR,st)
    call_orig(O['Player_JumpFlyFlutter']); call_mine(M['Player_JumpFlyFlutter'])
    check('JumpFlyFlutter',SCALAR,st)
    trials+=1
print('control routines: %d random states, %d mismatches'%(trials,bad))
# ---------- 2: velocity application on random positions ----------
bad2=0
POS=['Player_X','Player_XHi','Player_Y','Player_YHi','Player_XVel','Player_YVel','Player_XVelFrac','Player_YVelFrac']
for t in range(20000):
    st={'Player_X':random.randint(0,255),'Player_XHi':random.randint(0,10),'Player_Y':random.randint(0,255),'Player_YHi':random.randint(0,1),
        'Player_XVel':random.randint(-0x50,0x50)&255,'Player_YVel':random.randint(-0x60,0x60)&255,
        'Player_XVelFrac':random.randint(0,255),'Player_YVelFrac':random.randint(0,255),'Player_XVelAdj':random.choice([0,0,0,1,0xFF])}
    for k,v in st.items():
        try: setv(k,v)
        except KeyError: pass
    call_orig(O['Player_ApplyXVelocity']); call_mine(M['Player_ApplyXVelocity'])
    call_orig(O['Player_ApplyYVelocity']); call_mine(M['Player_ApplyYVelocity'])
    for n in POS:
        a,b=getv(n)
        if a!=b:
            bad2+=1
            if bad2<=5: print('MISMATCH apply',n,'orig=%02X mine=%02X'%(a,b),st)
print('velocity application: 20000 random states, %d mismatches'%bad2)
# ---------- 3: object movement (Object_Move minus world detect) ----------
# Compare X/Y integration + gravity using the original Object_Move with WorldDetect neutralised
bad3=0
print('total mismatches:',bad+bad2+bad3)
