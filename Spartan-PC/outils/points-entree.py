"""Entry points the static pass cannot see: the constructor table and function pointers kept in data. This made entries.txt:

  python3 points-entree.py "<disc image>.iso" > entries.txt"""
import os,sys,struct
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'textures'))
from disque import walk
at=next(p for n,p,_ in walk(sys.argv[1]) if n=='SLES_533.93'); base,off,size=0x200000,0x100,0x37c780
with open(sys.argv[1],'rb') as f: f.seek(at); d=f.read(off+size)
W=struct.unpack('<%dI'%(size//4),d[off:off+size]); w=lambda a:W[(a-base)>>2]
inr=lambda a: base<=a<base+size and not a&3
JR=0x03E00008
def startlike(a):
    """a function start: after 'jr ra'+delay slot (and nops), or 'j x'+slot, or zeros; and it decodes as something plausible"""
    if not inr(a) or a<base+16: return False
    if w(a)==0: return False
    p=a-4; n=0
    while p>=base and w(p)==0 and n<16: p-=4; n+=1
    if w(p)==JR or w(p-4)==JR: return True          # jr ra ; slot ; [nops]
    if (w(p-4)>>26)==2: return True                 # tail call: j target ; slot
    if n>=2 and (w(a)>>16)==0x27BD and w(a)&0x8000: return True
    return False
def body_ok(a,limit=6000):
    """reaches a return without an impossible opcode"""
    for i in range(limit):
        if not inr(a+4*i): return False
        x=w(a+4*i); op=x>>26
        if x==JR: return True
        if op in (0x13,0x1d) or (op==0x3b) : return False
        if op==2: return True
    return False
# 1. the constructor loop's table
tab=[w(a) for a in range(0x568C10,0x569074,4)]
ct=[t for t in tab if inr(t) and t]
print('table',len(tab),'constructors',len(ct),'min',hex(min(ct)),'max',hex(max(ct)),file=sys.stderr)
# 2. aligned words in data that look like function pointers
ptr=set()
for a in range(0x500000,base+size,4):
    t=w(a)
    if inr(t) and startlike(t) and body_ok(t): ptr.add(t)
ptrc=set()
for a in range(base,0x500000,4):
    t=w(a)
    if inr(t) and startlike(t) and body_ok(t): ptrc.add(t)
print('pointers from data',len(ptr),'from the code range',len(ptrc),file=sys.stderr)
for t in sorted(set(ct)|ptr|ptrc): print('%x'%t)
