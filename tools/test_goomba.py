import sys; sys.path.insert(0,'tools')
from emu import *
def boot():
    m=Machine('build/smb3_1-1.fds','build/main.dbg')
    for f in range(12): m.run_frame(0)
    return m
m=boot(); S=m.syms; b=m.b
def g(i,n):
    v=b(S[n]+i); return v
def gx(i): return b(S['Objects_XHi']+i)*256+b(S['Objects_X']+i)
def gy(i): return b(S['Objects_YHi']+i)*256+b(S['Objects_Y']+i)
def sv(i,n):
    v=g(i,n); return v-256 if v>127 else v
# --- 1: Goomba 0 on its own (park Mario far away from it by killing nothing: keep Mario still at X=24)
print('[spawn] goomba0 start (%d,%d) state=%d (1=waiting, 2=normal)'%(gx(0),gy(0),g(0,'Objects_State')))
trace=[]
for f in range(160):
    m.run_frame(0)
    if g(0,'Objects_State')==0: break
    trace.append((f,gx(0),gy(0),sv(0,'Objects_XVel'),g(0,'Objects_Frame'),g(0,'Objects_State')))
for t in trace[:3]+trace[40:42]+trace[-2:]: print('  frame %3d x=%d y=%d xvel=%d animframe=%d state=%d'%t)
dead=b(S['Dead'])
print('[side hit] Mario stood still; Goomba walked left into him -> Dead flag =',dead,'(frame',m.frame,')')
# --- 2: wall turning + stomp, on a fresh machine
m=boot(); S=m.syms; b=m.b
# put Mario high above goomba 0, falling
gxp=gx(0); gyp=gy(0)
for n,v in (('Player_X',(gxp-4)&255),('Player_XHi',(gxp-4)>>8),('Player_Y',(gyp-40)&255),('Player_YHi',(gyp-40)>>8),('Player_YVel',0x18),('Player_InAir',1)):
    m.wr(S[n],v)
res=[]
for f in range(40):
    m.run_frame(0)
    res.append((f,b(S['Player_Y'])+256*b(S['Player_YHi']),b(S['Player_YVel']),g(0,'Objects_State')))
sq=[r for r in res if r[3]==3]
print('[stomp] goomba squashed at frame',sq[0][0] if sq else None,' Mario bounced (YVel after =',(res[sq[0][0]+1][2] if sq else None),'-> $D0=-48 expected); Dead =',b(S['Dead']))
for f in range(40): m.run_frame(0)
print('        squashed goomba removed after timer:',g(0,'Objects_State')==0)
# --- 3: goomba vs wall: place goomba 1 (x=528) and watch it over time with Mario out of the way
m=boot(); S=m.syms; b=m.b
for n,v in (('Player_X',24),):
    pass
# scroll the camera there by poking so goombas wake, and keep Mario safe on high ground: just observe goomba 2 & 3 (on the big-block ledge) 
m.wr(S['ScrollXLo'],0x00); m.wr(S['ScrollXHi'],2)       # camera at x=512
m.wr(S['Player_XHi'],2); m.wr(S['Player_X'],0x40); m.wr(S['Player_YHi'],0); m.wr(S['Player_Y'],0x20)  # Mario parked up high
m.wr(S['Player_InAir'],1)
xs=[]
for f in range(300):
    m.run_frame(0)
    if g(1,'Objects_State')==2: xs.append((gx(1),g(1,'Objects_FlipBits'),gy(1)))
turns=sum(1 for a,c in zip(xs,xs[1:]) if a[1]!=c[1])
print('[goomba 1] observed %d frames walking; direction flips =%d; x range %d..%d; y range %d..%d'%(len(xs),turns,min(x[0] for x in xs),max(x[0] for x in xs),min(x[2] for x in xs),max(x[2] for x in xs)))
m.render().save('t4_goomba.png')
