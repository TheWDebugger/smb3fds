import sys,json; sys.path.insert(0,'/home/claude/port')
from runloader import *
m,n=run_loader(syms['W101L'],15)
cpu=MPU(memory=m); SENT=0x07F0; cpu.sp=0xFF
for b in ((SENT-1)>>8,(SENT-1)&0xFF): m.ram[0x100+cpu.sp]=b; cpu.sp-=1
cpu.pc=syms['Fill_Tile_AttrTable_ByTileset']; k=0
while cpu.pc!=SENT: cpu.step(); k+=1
a=syms['Tile_AttrTable']-0x6000
print('attr',[hex(x) for x in m.sram[a:a+8]])
d=json.load(open('level11.json'))
from collections import Counter
c=Counter(d['tilemem']); at=list(m.sram[a:a+4])
print(sorted((hex(t),n,t>=at[t>>6]) for t,n in c.items()))
json.dump(at,open('attr11.json','w'))
