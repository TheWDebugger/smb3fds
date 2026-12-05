#!/usr/bin/env python3
"""Pack the built binaries into a single-sided .fds disk image.

Disk layout (all files load at boot; boot-read code = last file id):
  id 0  'SM3PRG'  PRG  -> $6000   code, level map, tables
  id 1  'SM3CHR'  CHR  -> PPU $0000 (8 KB: BG pages + compacted sprite pairs)
  id 2  'SM3VECT' PRG  -> $DFF6   NMI/NMI/NMI/RESET/IRQ vectors
"""
import struct, sys
SIDE=65500
def fileblock(num,fid,name,addr,data,ftype):
    name=name.encode('ascii')[:8].ljust(8,b' ')
    hdr=b'\x03'+bytes([num,fid])+name+struct.pack('<HH',addr,len(data))+bytes([ftype])
    return hdr+b'\x04'+data
prg=open('build/prg.bin','rb').read()
chr_=open('build/chr.bin','rb').read()
vec=open('build/vect.bin','rb').read()
assert len(vec)==10 and len(chr_)==8192 and 0x6000+len(prg)<=0xDFF6
# The FDS BIOS compares PPU $2800-$28DF against its built-in approval
# screen. This exact 224-byte SMB/Zelda-encoded nametable data must be the
# first file, named KYODAKU-, with file type 2 (nametable/VRAM).
KYODAKU = bytes.fromhex("""
24 24 24 24 24 24 24 24 24 24 24 17 12 17 1D 0E
17 0D 18 24 28 24 24 24 24 24 24 24 24 24 24 24
24 24 24 24 24 24 24 0F 0A 16 12 15 22 24 0C 18
16 19 1E 1D 0E 1B 24 1D 16 24 24 24 24 24 24 24
24 24 24 24 24 24 24 24 24 24 24 24 24 24 24 24
24 24 24 24 24 24 24 24 24 24 24 24 24 24 24 24
24 24 1D 11 12 1C 24 19 1B 18 0D 1E 0C 1D 24 12
1C 24 16 0A 17 1E 0F 0A 0C 1D 1E 1B 0E 0D 24 24
24 24 0A 17 0D 24 1C 18 15 0D 24 0B 22 24 17 12
17 1D 0E 17 0D 18 24 0C 18 27 15 1D 0D 26 24 24
24 24 18 1B 24 0B 22 24 18 1D 11 0E 1B 24 0C 18
16 19 0A 17 22 24 1E 17 0D 0E 1B 24 24 24 24 24
24 24 15 12 0C 0E 17 1C 0E 24 18 0F 24 17 12 17
1D 0E 17 0D 18 24 0C 18 27 15 1D 0D 26 26 24 24
""")
assert len(KYODAKU) == 224

# File IDs <= the disk-info boot-read limit are loaded before the BIOS
# performs the approval-screen check and jumps through the reset vector.
files=[
    ('KYODAKU-',0x2800,KYODAKU,2),
    ('SM3PRG',  0x6000,prg,0),
    ('SM3CHR',  0x0000,chr_,1),
    ('SM3VECT', 0xDFF6,vec,0),
]
info=bytearray(56)
info[0]=1
info[1:15]=b'*NINTENDO-HVC*'
info[15]=0x00                 # manufacturer
info[16:19]=b'SM3'            # game name
info[19]=0x20                 # game type (normal disk)
info[20]=0                    # version
info[21]=0; info[22]=0        # side, disk
info[23]=0; info[24]=0        # disk type, unknown
info[25]=3                    # boot read file code: load file IDs 0..3 at boot
info[26:31]=b'\xff'*5
info[31:34]=bytes([0x92,0x12,0x05])  # manufacturing date (BCD, nominal)
info[34]=0x49                 # country
info[35]=0x61
info[37:39]=b'\x00\x02'
info[44:47]=bytes([0x92,0x12,0x05])  # rewrite date
info[48]=0x80
info[51]=0x07
amount=bytes([2,len(files)])
side=bytes(info)+amount
for i,(n,a,d,t) in enumerate(files): side+=fileblock(i,i,n,a,d,t)
assert len(side)<=SIDE,len(side)
side=side.ljust(SIDE,b'\x00')
img=b'FDS\x1a'+bytes([1])+b'\x00'*11+side
out='build/smb3_1-1.fds'
open(out,'wb').write(img)
print('wrote',out,len(img),'bytes;  used on disk:',56+2+sum(16+1+1+len(d) for _,_,d,_ in files))
