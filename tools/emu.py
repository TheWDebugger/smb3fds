#!/usr/bin/env python3
"""Headless FDS test harness: parses the .fds image like the BIOS would (loads
PRG/CHR files, vectors), runs the 6502 (py65), models just enough PPU to render
frames, and lets tests script controller input and inspect RAM."""
import sys, struct, re
from py65.devices.mpu6502 import MPU
from PIL import Image

NES=[0x666666,0x002A88,0x1412A7,0x3B00A4,0x5C007E,0x6E0040,0x6C0600,0x561D00,0x333500,0x0B4800,0x005200,0x004F08,0x00404D,0,0,0,
0xADADAD,0x155FD9,0x4240FF,0x7527FE,0xA01ACC,0xB71E7B,0xB53120,0x994E00,0x6B6D00,0x388700,0x0D9300,0x008F32,0x007C8D,0,0,0,
0xFFFEFF,0x64B0FF,0x9290FF,0xC676FF,0xF36AFF,0xFE6ECC,0xFE8170,0xEA9E22,0xBCBE00,0x88D800,0x5CE430,0x45E082,0x48CDDE,0x4F4F4F,0,0,
0xFFFEFF,0xC0DFFF,0xD3D2FF,0xE8C8FF,0xFBC2FF,0xFEC4EA,0xFECCC5,0xF7D8A5,0xE4E594,0xCFEF96,0xBDF4AB,0xB3F3CC,0xB5EBF2,0xB8B8B8,0,0]
def rgb(c): v=NES[c&0x3F]; return ((v>>16)&255,(v>>8)&255,v&255)

class Machine:
    def __init__(self, fds_path, symfile=None):
        self.ram=bytearray(0x800); self.fdsram=bytearray(0x8000)   # $6000-$DFFF
        self.chr=bytearray(0x2000); self.nt=[bytearray(0x400),bytearray(0x400)]
        self.pal=bytearray(32); self.oam=bytearray(256)
        self.ctrl=0; self.mask=0; self.vaddr=0; self.tlatch=0; self.wtoggle=0
        self.scroll_x=0; self.scroll_y=0; self.vbl=True; self.rdbuf=0
        self.joy=0; self.joy_shift=0; self.strobe=0
        # FDS BIOS starts with vertical mirroring (PPU $2800 aliases $2000).
        self.mirror_vertical=True; self.reg4025=None
        self.load_disk(fds_path)
        self.mpu=MPU(memory=self)
        self.syms={}
        if symfile:
            for l in open(symfile):
                m=re.match(r'sym\tid=\d+,name="([^"]+)",.*?val=0x([0-9A-Fa-f]+)',l)
                if m: self.syms[m.group(1)]=int(m.group(2),16)
        v=lambda a: self.rd(a)|(self.rd(a+1)<<8)
        self.nmi=v(0xDFFA); self.reset=v(0xDFFC)
        self.mpu.pc=self.reset; self.mpu.sp=0xFD
        self.frame=0
    # ---- BIOS-like loader ----
    def load_disk(self,path):
        d=open(path,'rb').read()[16:]
        assert d[0]==1 and d[1:15]==b'*NINTENDO-HVC*'
        boot=d[25]; n=d[57]; p=58
        self.files=[]
        for _ in range(n):
            assert d[p]==3; num,fid=d[p+1],d[p+2]; name=d[p+3:p+11]
            addr,size=struct.unpack('<HH',d[p+11:p+15]); typ=d[p+15]
            assert d[p+16]==4; data=d[p+17:p+17+size]; p+=17+size
            if fid<=boot:
                if typ==0:
                    self.fdsram[addr-0x6000:addr-0x6000+size]=data
                elif typ==1:
                    self.chr[addr:addr+size]=data
                elif typ==2:
                    # FDS file type 2 is nametable/VRAM data, not CHR RAM.
                    for offset, value in enumerate(data):
                        self.vwrite(addr+offset, value)
            self.files.append((name,addr,size,typ))
    # ---- bus ----
    def rd(self,a):
        a&=0xFFFF
        if a<0x2000: return self.ram[a&0x7FF]
        if a<0x4000:
            r=a&7
            if r==2:
                self.stat_reads=getattr(self,'stat_reads',0)+1
                v=0x80 if (self.vbl or self.stat_reads%4==0) else 0; self.vbl=False; self.wtoggle=0; return v
            if r==7:
                v=self.rdbuf; self.rdbuf=self.vread(self.vaddr); self.vaddr+=32 if self.ctrl&4 else 1; return v
            return 0
        if a==0x4016:
            b=(self.joy_shift>>7)&1; self.joy_shift=(self.joy_shift<<1)&0xFF; return b|0x40
        if a<0x6000: return 0
        if a<0xE000: return self.fdsram[a-0x6000]
        return 0
    def __getitem__(self,a): return self.rd(a)
    def __setitem__(self,a,v): self.wr(a,v)
    def __len__(self): return 0x10000
    def wr(self,a,v):
        a&=0xFFFF; v&=0xFF
        if a<0x2000: self.ram[a&0x7FF]=v; return
        if a<0x4000:
            r=a&7
            if r==0: self.ctrl=v; self.tlatch=(self.tlatch&~0xC00)|((v&3)<<10)
            elif r==1: self.mask=v
            elif r==5:
                if self.wtoggle==0: self.scroll_x=v
                else: self.scroll_y=v
                self.wtoggle^=1
            elif r==6:
                if self.wtoggle==0: self.tlatch=(v&0x3F)<<8|(self.tlatch&0xFF)
                else: self.tlatch=(self.tlatch&0xFF00)|v; self.vaddr=self.tlatch
                self.wtoggle^=1
            elif r==7:
                self.vwrite(self.vaddr,v); self.vaddr=(self.vaddr+(32 if self.ctrl&4 else 1))&0x3FFF
            return
        if a==0x4014:
            base=v<<8
            for i in range(256): self.oam[i]=self.rd(base+i)
            return
        if a==0x4016:
            if v&1: self.joy_shift=self.joy
            return
        if a==0x4025: self.reg4025=v; self.mirror_vertical=not (v&8); return
        if a<0x6000: return
        if a<0xE000: self.fdsram[a-0x6000]=v
    def nt_index(self,a):
        a&=0x2FFF; n=(a>>10)&3
        return (n&1) if self.mirror_vertical else (n>>1)
    def vread(self,a):
        a&=0x3FFF
        if a<0x2000: return self.chr[a]
        if a<0x3F00: return self.nt[self.nt_index(a)][a&0x3FF]
        return self.pal[a&0x1F]
    def vwrite(self,a,v):
        a&=0x3FFF
        if a<0x2000: self.chr[a]=v     # CHR-RAM
        elif a<0x3F00: self.nt[self.nt_index(a)][a&0x3FF]=v
        else:
            i=a&0x1F
            if i&3==0 and i>=16: i-=16
            self.pal[i]=v
            if i&3==0 and i<16: self.pal[i+16]=v
    # ---- execution ----
    def do_nmi(self):
        m=self.mpu
        self.push(m.pc>>8); self.push(m.pc&0xFF); self.push(m.p & ~0x10); m.p|=0x04; m.pc=self.nmi
    def push(self,b): self.ram[0x100+self.mpu.sp & 0x7FF]=b; self.mpu.sp=(self.mpu.sp-1)&0xFF
    def run_frame(self,pad=0,budget=29780):
        self.joy=pad; self.vbl=True
        self.mpu.processorCycles=0
        if self.ctrl&0x80: self.do_nmi()
        self.work_cycles=None
        wn=self.syms.get('WaitNMI')
        while self.mpu.processorCycles<budget:
            if self.work_cycles is None and wn is not None and self.mpu.pc==wn+2:
                self.work_cycles=self.mpu.processorCycles   # main thread idle again
            self.mpu.step()
        self.vbl=False
        self.frame+=1
    def run_until_idle_cycles(self):
        pass
    # ---- render ----
    def pat(self,table,tile,row):
        o=table+tile*16+row
        lo,hi=self.chr[o],self.chr[o+8]
        return [((lo>>(7-x))&1)|(((hi>>(7-x))&1)<<1) for x in range(8)]
    def render(self,scale=1):
        img=Image.new('RGB',(256,240)); px=img.load()
        bgtab=0x1000 if self.ctrl&0x10 else 0
        sx=self.scroll_x+((self.ctrl&1)<<8); 
        # background
        for y in range(240):
            for x in range(256):
                wx=(x+sx)&0x1FF; ntn=(wx>>8)&1; tx=(wx&255)>>3; ty=y>>3
                t=self.nt[ntn][ty*32+tx]
                ab=self.nt[ntn][0x3C0+(ty>>2)*8+(tx>>2)]
                sh=((ty>>1)&1)*4+((tx>>1)&1)*2
                p=(ab>>sh)&3
                v=self.pat(bgtab,t,y&7)[wx&7]
                px[x,y]=rgb(self.pal[0] if v==0 else self.pal[p*4+v])
        # sprites (8x16 or 8x8), lowest index on top
        h16=bool(self.ctrl&0x20)
        for i in range(63,-1,-1):
            sy,t,at,sxp=self.oam[i*4:i*4+4]
            if sy>=0xEF: continue
            hh=16 if h16 else 8
            for yy in range(hh):
                for xx in range(8):
                    fy=yy if not at&0x80 else hh-1-yy
                    fx=xx if not at&0x40 else 7-xx
                    if h16:
                        tab=(t&1)*0x1000; tt=(t&0xFE)+(fy>>3); row=fy&7
                    else:
                        tab=0x1000 if self.ctrl&8 else 0; tt=t; row=fy
                    v=self.pat(tab,tt,row)[fx]
                    X=sxp+xx; Y=sy+1+yy
                    if v and 0<=X<256 and 0<=Y<240:
                        px[X,Y]=rgb(self.pal[16+(at&3)*4+v])
        return img if scale==1 else img.resize((256*scale,240*scale),Image.NEAREST)
    # ---- helpers ----
    def sym(self,n): return self.syms[n]
    def b(self,a): return self.rd(a)
