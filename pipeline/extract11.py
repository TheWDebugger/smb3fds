import sys, json
sys.path.insert(0,'/home/claude/port')
from runloader import *
from chrlib import page_tiles
from PIL import Image
m,n=run_loader(syms['W101L'],15)
# palette
def call(m,addr,bank_a):
    m.reg[7]=bank_a
    cpu=MPU(memory=m); SENT=0x07F0; cpu.sp=0xFF
    for b in ((SENT-1)>>8,(SENT-1)&0xFF): m.ram[0x100+cpu.sp]=b; cpu.sp-=1
    cpu.pc=addr
    k=0
    while cpu.pc!=SENT:
        cpu.step(); k+=1
        assert k<1_000_000
call(m,syms['Setup_PalData'],27)
pal=list(m.sram[syms['Pal_Data']-0x6000:syms['Pal_Data']-0x6000+32])
print('Pal_Data',[hex(x) for x in pal])
print('PalSel', m.ram[syms['PalSel_Tile_Colors']], m.ram[syms['PalSel_Obj_Colors']])
W=m.ram[syms['Level_Width']]+1
print('screens',W)
tm=bytes(m.sram[:0x1B0*W])
lay=banks[15][0:1024]   # Tile_Layout_TS1 at $A000 in bank 15
UL,LL,UR,LR=lay[0:256],lay[256:512],lay[512:768],lay[768:1024]
json.dump(dict(pal=pal,width=W,tilemem=list(tm),UL=list(UL),LL=list(LL),UR=list(UR),LR=list(LR)),open('level11.json','w'))
NES=[0x666666,0x002A88,0x1412A7,0x3B00A4,0x5C007E,0x6E0040,0x6C0600,0x561D00,0x333500,0x0B4800,0x005200,0x004F08,0x00404D,0,0,0,
0xADADAD,0x155FD9,0x4240FF,0x7527FE,0xA01ACC,0xB71E7B,0xB53120,0x994E00,0x6B6D00,0x388700,0x0D9300,0x008F32,0x007C8D,0,0,0,
0xFFFEFF,0x64B0FF,0x9290FF,0xC676FF,0xF36AFF,0xFE6ECC,0xFE8170,0xEA9E22,0xBCBE00,0x88D800,0x5CE430,0x45E082,0x48CDDE,0x4F4F4F,0,0,
0xFFFEFF,0xC0DFFF,0xD3D2FF,0xE8C8FF,0xFBC2FF,0xFEC4EA,0xFECCC5,0xF7D8A5,0xE4E594,0xCFEF96,0xBDF4AB,0xB3F3CC,0xB5EBF2,0xB8B8B8,0,0]
def rgb(c): v=NES[c&0x3F]; return ((v>>16)&255,(v>>8)&255,v&255)
def pat(p):
    return page_tiles([8,9,0x60,0x61][p>>6])[p&63]
def render(x0screens=range(W)):
    img=Image.new('RGB',(16*16*W,27*16))
    px=img.load()
    for s in range(W):
        for r in range(27):
            for c in range(16):
                t=tm[s*0x1B0+r*16+c]; palidx=t>>6
                for q,tab in enumerate((UL,UR,LL,LR)):  # q: 0 UL,1 UR,2 LL,3 LR
                    p=tab[t]; tile=pat(p)
                    ox=(q&1)*8; oy=(q>>1)*8
                    for y in range(8):
                        for x in range(8):
                            v=tile[y][x]
                            col=pal[0] if v==0 else pal[palidx*4+v]
                            px[s*256+c*16+ox+x, r*16+oy+y]=rgb(col)
    return img
img=render()
img.crop((0,27*16-240,256*5,27*16)).save('level11_a.png')
img.crop((256*5,27*16-240,256*W,27*16)).save('level11_b.png')
