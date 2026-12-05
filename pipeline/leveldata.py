import re
def read_bytes(path):
    bs=[]
    for l in open(path).read().splitlines():
        l=l.split(';')[0]
        if '.byte' in l and 'LEVEL' not in l:
            bs+=[int(x.strip().lstrip('$'),16) for x in l.replace('.byte','').split(',') if x.strip()]
    return bs

def parse_level(bs):
    i=0; recs=[]
    while bs[i]!=0xFF:
        b0,b1,b2=bs[i:i+3]; i+=3
        grp=b0>>5; row=b0&0x1F; scr=b1>>4; col=b1&15; sh=b2>>4; sz=b2&15
        if grp==7:
            recs.append(dict(t='jct',idx=b0&15,y=b1,x=b2)); continue
        if sh==0:
            recs.append(dict(t='fixed',idx=grp*16+sz,row=row,scr=scr,col=col)); continue
        gi=grp*15+sh-1
        r=dict(t='gen',idx=gi,row=row,scr=scr,col=col,sz=sz)
        if gi in (11,12) or 35<=gi<=42:
            r['w']=bs[i]; i+=1
        recs.append(r)
    return recs

if __name__=='__main__':
    bs=read_bytes('/home/claude/smb3/PRG/levels/Plains/1-1.asm')
    recs=parse_level(bs)
    from collections import Counter
    for r in recs: print(r)
    print(Counter((r['t'],r.get('idx')) for r in recs))
