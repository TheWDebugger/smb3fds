import sys, random
sys.path.insert(0,'tools'); sys.path.insert(0,'/home/claude/port')
import runloader as RL
from emu import Machine
from py65.devices.mpu6502 import MPU
O=RL.syms
RL.banks[0]=bytearray(RL.banks[0])             # patchable copy of bank 0
mine=Machine('build/smb3_1-1.fds','build/main.dbg'); M=mine.syms
for f in range(12): mine.run_frame(0)
# neutralise world detection in BOTH (RTS) -> only velocity integration + gravity are compared
RL.banks[0][O['Object_WorldDetect4']-0xC000]=0x60
mine.fdsram[M['Object_WorldDetect4']-0x6000]=0x60
om=RL.Mem(); om.reg[6]=0; om.reg[7]=0
omu=MPU(memory=om); SENT=0x07F0
def call_orig(addr,x):
    omu.sp=0xFF
    for b in ((SENT-1)>>8,(SENT-1)&0xFF): om.ram[0x100+omu.sp]=b; omu.sp-=1
    omu.pc=addr; omu.x=x; n=0
    while omu.pc!=SENT: omu.step(); n+=1; assert n<100000
def call_mine(addr,x):
    mp=mine.mpu; save=(mp.pc,mp.a,mp.x,mp.y,mp.sp,mp.p)
    mine.push((0x7FF0-1)>>8); mine.push((0x7FF0-1)&0xFF); mp.pc=addr; mp.x=x; n=0
    while mp.pc!=0x7FF0: mp.step(); n+=1; assert n<100000
    mp.pc,mp.a,mp.x,mp.y,mp.sp,mp.p=save
def setarr(name,i,v): om.wr(O[name]+i,v); mine.wr(M[name]+i,v)
def getarr(name,i): return om.rd(O[name]+i), mine.rd(M[name]+i)
random.seed(7); bad=0; N=30000
ARR=['Objects_X','Objects_XHi','Objects_Y','Objects_YHi','Objects_XVel','Objects_YVel','Objects_XVelFrac','Objects_YVelFrac']
moved=0
for t in range(N):
    i=random.randint(0,4)
    st={'Objects_X':random.randint(0,255),'Objects_XHi':random.randint(0,10),'Objects_Y':random.randint(0,255),'Objects_YHi':random.randint(0,1),
        'Objects_XVel':random.randint(-0x30,0x30)&255,'Objects_YVel':random.randint(-0x50,0x50)&255,
        'Objects_XVelFrac':random.randint(0,255),'Objects_YVelFrac':random.randint(0,255),'Objects_InWater':random.choice([0,0,0,1]),
        'Objects_State':2}
    for k,v in st.items(): setarr(k,i,v)
    for nm in ('SlotIndexBackup',): om.wr(O[nm],i); mine.wr(M[nm],i)
    om.wr(O['Level_7Vertical'],0); mine.wr(M['Level_7Vertical'],0)
    before=[getarr(n,i)[0] for n in ARR]
    call_orig(O['Object_Move'],i); call_mine(M['Object_Move'],i)
    after=[getarr(n,i)[0] for n in ARR]; moved+= before!=after
    for n in ARR:
        a,b=getarr(n,i)
        if a!=b:
            bad+=1
            if bad<=6: print('MISMATCH',n,'slot',i,'orig=%02X mine=%02X'%(a,b),st)
print('Object_Move: %d random objects (%d actually moved/accelerated), %d mismatches'%(N,moved,bad))
