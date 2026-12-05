import sys; sys.path.insert(0,'tools')
from emu import *
m=Machine('build/smb3_1-1.fds','build/main.dbg')
for f in range(12): m.run_frame(0)
S=m.syms; b=m.b
gx=lambda i: b(S['Objects_XHi']+i)*256+b(S['Objects_X']+i)
m.wr(S['Objects_X'],0x40); m.wr(S['Objects_XHi'],1); m.wr(S['ScrollXHi'],1); m.wr(S['ScrollXLo'],0); m.wr(S['Objects_FlipBits'],0x40)     # walk right toward the pink block
log=[]
for f in range(220):
    for n,v in (('Player_XHi',1),('Player_X',0xA0),('Player_YHi',0),('Player_Y',0x10),('Player_YVel',0),('Player_InAir',1)): m.wr(S[n],v)
    m.run_frame(0)
    log.append((f,gx(0),b(S['Objects_FlipBits']),b(S['Objects_DetStat'])))
turn=[l for a,l in zip(log,log[1:]) if a[2]!=l[2]]
print('turn events (frame, x, flip, detstat):',turn[:3])
print('x trajectory every 15 frames:',[l[1] for l in log[::15]])
