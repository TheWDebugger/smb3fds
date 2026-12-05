import re, sys, json
from py65.devices.mpu6502 import MPU
syms={}
for l in open('/home/claude/smb3/smb3.fns'):
    m=re.match(r'^(\S+)\s*=\s*\$([0-9A-Fa-f]+)',l)
    if m: syms[m.group(1)]=int(m.group(2),16)
rom=open('/home/claude/smb3/smb3.nes','rb').read()
prg=rom[16:16+0x40000]
banks=[prg[i*0x2000:(i+1)*0x2000] for i in range(32)]

class Mem:
    def __init__(s):
        s.ram=bytearray(0x800); s.sram=bytearray(0x2000)
        s.cmd=0; s.reg={6:0,7:0}
    def rd(s,a):
        a&=0xFFFF
        if a<0x2000: return s.ram[a&0x7FF]
        if a<0x6000: return 0
        if a<0x8000: return s.sram[a-0x6000]
        if a<0xA000: return banks[30][a-0x8000]
        if a<0xC000: return banks[s.reg[7]][a-0xA000]
        if a<0xE000: return banks[s.reg[6]][a-0xC000]
        return banks[31][a-0xE000]
    def wr(s,a,v):
        a&=0xFFFF; v&=0xFF
        if a<0x2000: s.ram[a&0x7FF]=v
        elif 0x6000<=a<0x8000: s.sram[a-0x6000]=v
        elif a==0x8000: s.cmd=v&7
        elif a==0x8001:
            if s.cmd in (6,7): s.reg[s.cmd]=v&0x1F
    __getitem__=rd; __setitem__=wr
    def __len__(s): return 0x10000
    def __iter__(s): return iter(range(0x10000))

def run_loader(layout_label_addr, bank_a, tileset=1, c000=14, maxcyc=20_000_000):
    m=Mem(); m.reg[7]=bank_a; m.reg[6]=c000
    cpu=MPU(memory=m)
    m.ram[syms['Level_Tileset']]=tileset
    m.ram[syms['Level_LayPtr_AddrL']]=layout_label_addr&0xFF
    m.ram[syms['Level_LayPtr_AddrH']]=layout_label_addr>>8
    m.ram[syms['Level_JctCtl']&0x7FF]=0
    SENT=0x07F0
    # push return address (SENT-1)
    cpu.sp=0xFF
    for b in ((SENT-1)>>8,(SENT-1)&0xFF):
        m.ram[0x100+cpu.sp]=b; cpu.sp-=1
    cpu.pc=syms['LevelLoad_TS1']
    n=0
    while cpu.pc!=SENT:
        cpu.step(); n+=1
        if n>maxcyc: raise RuntimeError('loader did not finish, pc=%04X'%cpu.pc)
    return m,n
if __name__=='__main__':
    lab=syms['W101L']; print('W101L at %04X'%lab, 'steps')
    m,n=run_loader(lab,15)
    print('done in',n,'instr')
    print('Level_Width', m.ram[syms['Level_Width']])
    json.dump(list(m.sram[:0x1B0*10+0x100]),open('tilemem_11.json','w'))
