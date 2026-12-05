import sys; sys.path.insert(0,'tools')
from emu import *
from PIL import Image
PAD_A,PAD_B,PAD_L,PAD_R=0x80,0x40,0x02,0x01
m=Machine('build/smb3_1-1.fds','build/main.dbg'); S=m.syms; b=m.b
for f in range(12): m.run_frame(0)
for i in range(8): m.wr(S['Objects_State']+i,0)            # no Goombas: this run tests the level
mp=open('build/map.bin','rb').read(); sol=open('build/solid.bin','rb').read()
T=[open('build/tl_%s.bin'%k,'rb').read() for k in ('ul','ur','ll','lr')]
def tile(w,r): return mp[(w>>4)*256+r*16+(w&15)] if 0<=r<15 and w<176 else 0x80
def solid(px,py):
    return sol[tile(px>>4,(py>>4)-12)]
px=lambda: b(S['Player_XHi'])*256+b(S['Player_X'])
py=lambda: b(S['Player_YHi'])*256+b(S['Player_Y'])
def nt_bad():
    bad=0; sx=b(S['ScrollXHi'])*256+b(S['ScrollXLo']); c0=sx>>4
    pend=b(S['ColPending']); nxt=b(S['NextCol'])
    for w in range(c0,min(c0+17,176)):
        if pend and w==nxt-1: continue   # built, not yet uploaded by the next NMI
        nt=(w>>4)&1; cx=(w&15)*2
        for r in range(15):
            t=tile(w,r); exp=(T[0][t],T[1][t],T[2][t],T[3][t])
            got=(m.nt[nt][2*r*32+cx],m.nt[nt][2*r*32+cx+1],m.nt[nt][(2*r+1)*32+cx],m.nt[nt][(2*r+1)*32+cx+1])
            bad+= exp!=got
    return bad
shots={}; worst=0; badframes=0; deaths=0; restarts=0
holdA=0; lastx=0; stuck=0; maxscroll=0; maxcyc=0
for f in range(9000):
    x,y=px(),py()
    ahead=lambda dx,dy=0: solid(x+8+dx,y+31+dy)      # tile in front of the feet
    wall = solid(x+14+6,y+24) or solid(x+14+10,y+24)
    pit  = not (solid(x+8+14,y+34) or solid(x+8+26,y+34))
    pad=PAD_R|PAD_B
    air=b(S['Player_InAir'])
    if holdA>0: holdA-=1; pad|=PAD_A
    elif not air and (wall or pit): holdA=34; pad|=PAD_A
    m.run_frame(pad)
    maxcyc=max(maxcyc,m.work_cycles or 0)
    if b(S['Dead']):
        deaths+=1; print('died at X',px(),'Y',py()); break
    sc=b(S['ScrollXHi'])*256+b(S['ScrollXLo']); maxscroll=max(maxscroll,sc)
    if f%7==0:
        nb=nt_bad(); badframes+= nb>0; worst=max(worst,nb)
    for k in (0,1,3,6,8,9):
        if (px()>>8)==k and k not in shots: shots[k]=m.render()
    if px()>=2700 and 'end' not in shots: shots['end']=m.render()
    if m.mpu.pc==S['Reset']: restarts+=1; break
print('frames run',f+1,' final X',px(),' max scroll',maxscroll,' deaths',deaths,' nametable-bad checks',badframes,'worst',worst,' max cycles/frame',maxcyc,' NextCol',b(S['NextCol']))
sheet=Image.new('RGB',(256*3,240*2),(0,0,0))
for i,k in enumerate((1,3,6,8,9,'end')):
    if k in shots: sheet.paste(shots[k],((i%3)*256,(i//3)*240))
sheet.save('t5_tour.png')
print('screens captured:',list(shots))
