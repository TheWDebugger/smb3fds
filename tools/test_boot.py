import sys; sys.path.insert(0,'tools')
from emu import *
m=Machine('build/smb3_1-1.fds','build/main.dbg')
print('files loaded:',[(f[0].decode().strip(),hex(f[1]),f[2],f[3]) for f in m.files])
print('NMI vec %04X  RESET vec %04X'%(m.nmi,m.reset))
# run reset code until it enables NMI
n=0
while not (m.ctrl&0x80) and n<5_000_000:
    m.mpu.step(); n+=1
print('reset init took',n,'instructions; ctrl=%02X mask=%02X mirror_vertical=%s'%(m.ctrl,m.mask,m.mirror_vertical))
for f in range(8): m.run_frame(0)
S=m.sym
for name in ('Player_X','Player_XHi','Player_Y','Player_YHi','Player_InAir','NextCol','ScrollXLo'):
    print(name, m.b(S(name)),end='  ')
print()
m.render().save('shot_boot.png')
print('frames run',m.frame)
