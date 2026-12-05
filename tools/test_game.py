import sys; sys.path.insert(0,'tools')
from emu import *
PAD_A,PAD_B,PAD_L,PAD_R=0x80,0x40,0x02,0x01
def fresh(kill_goombas=True):
    m=Machine('build/smb3_1-1.fds','build/main.dbg')
    for f in range(12): m.run_frame(0)       # init takes ~5 frames with NMI off
    if kill_goombas:
        for i in range(8): m.wr(m.syms['Objects_State']+i,0)
    return m
m=fresh(); S=m.sym; b=m.b
def px(): return b(S('Player_XHi'))*256+b(S('Player_X'))
def py(): return b(S('Player_YHi'))*256+b(S('Player_Y'))
def sg(n):
    v=b(S(n)); return v-256 if v>127 else v
mp=open('build/map.bin','rb').read()
def tile(w,r): return mp[(w>>4)*256+r*16+(w&15)]
T=[open('build/tl_%s.bin'%k,'rb').read() for k in ('ul','ur','ll','lr')]
def nt_bad():
    bad=0; sx=b(S('ScrollXHi'))*256+b(S('ScrollXLo')); c0=sx>>4
    for w in range(c0,min(c0+17,176)):
        nt=(w>>4)&1; cx=(w&15)*2
        for r in range(15):
            t=tile(w,r); exp=(T[0][t],T[1][t],T[2][t],T[3][t])
            got=(m.nt[nt][2*r*32+cx],m.nt[nt][2*r*32+cx+1],m.nt[nt][(2*r+1)*32+cx],m.nt[nt][(2*r+1)*32+cx+1])
            bad+= exp!=got
    return bad
def attr_bad(wmax=32):
    bad=0
    for w0 in range(0,wmax,2):
        nt=(w0>>4)&1; ax=(w0&15)>>1
        for ay in range(8):
            r0=ay*2; r1=min(r0+1,14); P=lambda w,r:(tile(w,r)>>6)&3
            exp=P(w0,r0)|P(w0+1,r0)<<2|P(w0,r1)<<4|P(w0+1,r1)<<6
            bad+= exp!=m.nt[nt][0x3C0+ay*8+ax]
    return bad
print('[boot] X=%d Y=%d inair=%d  nametable mismatches=%d  attribute mismatches=%d'%(px(),py(),b(S('Player_InAir')),nt_bad(),attr_bad()))
m.render().save('t1_start.png')
maxc=0
# ---- walk, no B ----
xv=[]
for f in range(60):
    m.run_frame(PAD_R); maxc=max(maxc,m.work_cycles or 0); xv.append(sg('Player_XVel'))
print('[walk]  XVel by frame:',xv[:14],'... top',max(xv),' (TOPWALKSPEED=$18=24)')
# release: friction
xv=[]
for f in range(40):
    m.run_frame(0); xv.append(sg('Player_XVel'))
print('[stop]  XVel decays:',xv[:16])
# ---- run, B held ----
m=fresh(); S=m.sym; b=m.b
xv=[]
for f in range(150):
    m.run_frame(PAD_R|PAD_B); maxc=max(maxc,m.work_cycles or 0); xv.append(sg('Player_XVel'))
print('[run]   top XVel',max(xv),' (TOPRUNSPEED=$28=40; P-speed needs Player_Power, not ported)  X=%d scroll=%d'%(px(),b(S('ScrollXHi'))*256+b(S('ScrollXLo'))))
print('[scroll] nametable mismatches at scroll position:',nt_bad(),' NextCol',b(S('NextCol')))
m.render().save('t2_running.png')
# ---- jumps (standing, tap vs hold) ----
def jump(hold,run=False):
    mm=fresh(); 
    global m,S,b
    m,S,b=mm,mm.sym,mm.b
    y0=py(); ys=[]; air=0
    for f in range(90):
        pad=(PAD_A if f<hold else 0)|((PAD_R|PAD_B) if run else 0)
        if f==0 and run: pass
        m.run_frame(pad); ys.append(py()); 
    return y0-min(ys), ys
h1,_=jump(1); h2,_=jump(30); h3,_=jump(30,run=True)
print('[jump]  rise: tap A = %d px, hold A = %d px, running+hold A = %d px'%(h1,h2,h3))
print('[cpu]   worst-case main-thread work in a frame:',maxc,'cycles (budget ~29780 per frame)')
