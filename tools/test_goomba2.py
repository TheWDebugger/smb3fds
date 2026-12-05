import sys; sys.path.insert(0,'tools')
from emu import *
m=Machine('build/smb3_1-1.fds','build/main.dbg')
for f in range(12): m.run_frame(0)
S=m.syms; b=m.b
def gx(i): return b(S['Objects_XHi']+i)*256+b(S['Objects_X']+i)
def gy(i): return b(S['Objects_YHi']+i)*256+b(S['Objects_Y']+i)
# park Mario high above and scroll the camera ahead so every goomba wakes
m.wr(S['ScrollXHi'],3); m.wr(S['ScrollXLo'],0)
events={i:[] for i in range(4)}; last={i:None for i in range(4)}
for f in range(1500):
    for n,v in (('Player_XHi',3),('Player_X',0x80),('Player_YHi',0),('Player_Y',0x10),('Player_YVel',0),('Player_InAir',1)): m.wr(S[n],v)
    m.run_frame(0)
    for i in range(4):
        st=b(S['Objects_State']+i)
        fl=b(S['Objects_FlipBits']+i)
        if st==2:
            if last[i] is not None and last[i][0]!=fl: events[i].append(('turn',f,gx(i),'now '+('right' if fl else 'left')))
            last[i]=(fl,gx(i),gy(i))
        elif last[i] is not None and last[i]!='gone':
            events[i].append(('removed',f,last[i][1],last[i][2])); last[i]='gone'
for i in range(4): print('goomba',i,events[i][:6])
