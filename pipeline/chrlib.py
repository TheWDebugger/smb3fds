import re
from PIL import Image
CHR='/home/claude/smb3/CHR/chr%03d.pcx'
_cache={}
def page_tiles(n):
    """Return list of 64 tiles (each 8x8 list of 0..3 palette indices) for 1KB CHR page n"""
    if n in _cache: return _cache[n]
    im=Image.open(CHR%n); px=im.load(); out=[]
    for t in range(64):
        tx=(t%16)*8; ty=(t//16)*8
        out.append([[px[tx+x,ty+y] for x in range(8)] for y in range(8)])
    _cache[n]=out; return out

def tile_to_bytes(t):
    lo=[];hi=[]
    for y in range(8):
        a=b=0
        for x in range(8):
            v=t[y][x]; a=(a<<1)|(v&1); b=(b<<1)|((v>>1)&1)
        lo.append(a);hi.append(b)
    return bytes(lo+hi)

def parse_sppf():
    src=open('/home/claude/smb3/PRG/prg029.asm').read()
    tab={}
    for m in re.finditer(r'^PF([0-9A-F]{2}):?\s*\.byte\s+([^;\n]+)',src,re.M):
        tab[int(m.group(1),16)]=[int(x.strip().lstrip('$'),16) for x in m.group(2).split(',')]
    # frame page offsets
    i=src.index('Player_FramePageOff:'); seg=src[i:src.index('PRG029_CE88',i)]
    offs=[]
    for l in seg.splitlines()[1:]:
        l=l.split(';')[0]
        if '.byte' in l: offs+=[int(x) for x in l.replace('.byte','').split(',') if x.strip()]
    return tab,offs
