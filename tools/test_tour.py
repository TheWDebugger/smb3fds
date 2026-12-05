import sys; sys.path.insert(0,'tools')
from emu import *
from PIL import Image
m=Machine('build/smb3_1-1.fds','build/main.dbg'); S=m.syms; b=m.b
for f in range(12): m.run_frame(0)
for i in range(8): m.wr(S['Objects_State']+i,0)
mp=open('build/map.bin','rb').read()
T=[open('build/tl_%s.bin'%k,'rb').read() for k in ('ul','ur','ll','lr')]
tile=lambda w,r: mp[(w>>4)*256+r*16+(w&15)]
def nt_bad():
    bad=0; sx=b(S['ScrollXHi'])*256+b(S['ScrollXLo']); c0=sx>>4
    pend=b(S['ColPending']); nxt=b(S['NextCol'])
    for w in range(c0,min(c0+17,176)):
        if pend and w==nxt-1: continue
        nt=(w>>4)&1; cx=(w&15)*2
        for r in range(15):
            t=tile(w,r); exp=(T[0][t],T[1][t],T[2][t],T[3][t])
            got=(m.nt[nt][2*r*32+cx],m.nt[nt][2*r*32+cx+1],m.nt[nt][(2*r+1)*32+cx],m.nt[nt][(2*r+1)*32+cx+1])
            bad+= exp!=got
    return bad
prev_nc=0; x=24; shots={}; badchecks=0; reset=False; last_scroll=0; scroll_back=0
for f in range(2000):
    x+=3
    m.wr(S['Player_XHi'],x>>8); m.wr(S['Player_X'],x&255); m.wr(S['Player_YHi'],1); m.wr(S['Player_Y'],0x80)
    m.wr(S['Player_YVel'],0); m.wr(S['Player_InAir'],0)
    m.run_frame(0x01)
    sc=b(S['ScrollXHi'])*256+b(S['ScrollXLo'])
    if b(S['NextCol'])<prev_nc:
        reset=True; print('restart detected at X=%d (frame %d)'%(x,f)); break
    scroll_back+= sc<last_scroll; last_scroll=sc
    badchecks+= nt_bad()>0
    for k in (2,5,8,9,10):
        if (x>>8)==k and k not in shots and (x&255)>0x90: shots[k]=m.render()
    nc=b(S['NextCol'])
    if nc<prev_nc:
        reset=True; print('restart detected at X=%d (frame %d)'%(x,f)); break
    prev_nc=nc
    if x>2900: break
print('walked to X=%d  final scroll=%d (max 2560)  NextCol=%d (176 = whole level drawn)  nametable-bad frames=%d  scroll went backwards=%d  restarted at end=%s'%(x,sc,b(S['NextCol']),badchecks,scroll_back,reset))
sheet=Image.new('RGB',(256*3,240*2))
for i,k in enumerate((2,5,8,9,10)):
    if k in shots: sheet.paste(shots[k],((i%3)*256,(i//3)*240))
sheet.save('t5_tour.png')
