"""All unique textures of the disc -> <work>/src/<id>.png (PS2 alpha kept: 128 = opaque) and <work>/manifest.json with every PCSX2 name.

  extraire.py <disc image> <GSTables.cpp of PCSX2 or of the kit> <work folder>"""
import sys,os,json,hashlib,collections,numpy as np,xxhash
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from disque import walk; from stwpak import Pak; from gsname import Namer,Tim2,bits
from PIL import Image
iso,gst,out=sys.argv[1:4]
N=Namer(gst); src=os.path.join(out,'src'); os.makedirs(src,exist_ok=True)
paks=[(n,b,s) for n,b,s in walk(iso) if n.upper().endswith('.PAK')]
tex={}; entries=0
for p,base,size in sorted(paks):
    k=Pak(iso,base,size)
    for i,(name,s,l) in enumerate(k.entries):
        if not name.upper().endswith('.TM2'): continue
        entries+=1; d=k.read(i); h=hashlib.sha1(d).hexdigest()
        e=tex.setdefault(h,{'paths':[],'data':d}); e['paths'].append(os.path.basename(p)+':'+name.replace('\\','/'))
print('archives',len(paks),'entries',entries,'unique files',len(tex))
def seam(a,axis):
    """wrap discontinuity / usual neighbour difference (RGB weighted by alpha)"""
    f=a[...,:3].astype(np.float32)*(a[...,3:4].astype(np.float32)/128)
    f=np.moveaxis(f,axis,0); n=np.abs(np.diff(f,axis=0)).mean(); w=np.abs(f[0]-f[-1]).mean()
    return float(w/(n+0.35)), float(n)
man=[]; byimg={}; names_seen=collections.defaultdict(set); mism=0
for h,e in tex.items():
    t=Tim2(e['data']); a=t.rgba(); key=hashlib.sha1(a.tobytes()+bytes(str(a.shape),'ascii')).hexdigest()
    base=os.path.splitext(os.path.basename(e['paths'][0].split(':')[1]))[0]
    cl=None if t.psm==0 else xxhash.xxh3_64_intdigest(t.palette().astype('<u4').tobytes())
    names=[]
    last=t.mips-1
    chains=[(0,0)]+([(s,last) for s in range(0,last+1)] if last>0 else [])
    for a0,b0 in chains:
        x=xxhash.xxh3_64()
        for lv in range(a0,b0+1):
            idx=t.levels[lv]; hh,ww=idx.shape
            if t.psm==0x13: raw=idx.tobytes() if ww<16 or hh<16 else N.blocks(idx,16,16)[:,N.inv8].tobytes()
            elif t.psm==0x14:
                if ww<32 or hh<16: raw=idx.tobytes()
                else:
                    b=N.blocks(idx,32,16)[:,N.inv4]; raw=(b[:,0::2]|(b[:,1::2]<<4)).astype(np.uint8).tobytes()
            else: raw=idx.tobytes() if ww<8 or hh<8 else N.blocks(idx,8,8)[:,N.inv32].tobytes()
            x.update(raw)
        w,hh=t.w>>a0,t.h>>a0; b=bits(t.psm,w,hh)
        names.append([a0,('%x-%x-%08x'%(x.intdigest(),cl,b)) if cl is not None else '%x-%08x'%(x.intdigest(),b)])
    if t.psm==0x13:   # the same picture kept in the upper byte of a 32-bit buffer
        for a0,b0 in chains:
            x=xxhash.xxh3_64()
            for lv in range(a0,b0+1): x.update(t.levels[lv].tobytes())
            names.append([a0,'%x-%x-%08x'%(x.intdigest(),cl,bits(0x1b,t.w>>a0,t.h>>a0))])
    if key in byimg: m=byimg[key]
    else:
        m={'id':'%s_%s'%(base,key[:6]),'w':t.w,'h':t.h,'psm':t.psm,'mips':t.mips,'clut':t.ct&0x3f,'names':[],'paths':[]}
        al=a[...,3]; m['alpha']=[int(al.min()),int(al.max()),int(len(np.unique(al)))]
        m['seam_y'],_=seam(a,0); m['seam_x'],_=seam(a,1)
        m['flat']=bool((a==a[0,0]).all()); byimg[key]=m; man.append(m); Image.fromarray(a,'RGBA').save(os.path.join(src,m['id']+'.png'))
    m['mips']=max(m['mips'],t.mips)
    for n in names:
        if n not in m['names']: m['names'].append(n)
        names_seen[n[1]].add(key)
    m['paths']+=e['paths']
json.dump(man,open(os.path.join(out,'manifest.json'),'w'),indent=1)
print('unique pictures',len(man),'names',len(names_seen),'names shared by two pictures',sum(len(v)>1 for v in names_seen.values()))
print('sizes',collections.Counter('%dx%d'%(m['w'],m['h']) for m in man).most_common(14))
print('levels',collections.Counter(m['mips'] for m in man),'psm',collections.Counter(hex(m['psm']) for m in man))
print('alpha const opaque',sum(m['alpha']==[128,128,1] for m in man),'const other',sum(m['alpha'][2]==1 and m['alpha'][1]!=128 for m in man),'binary',sum(m['alpha'][2]==2 for m in man),'graded',sum(m['alpha'][2]>2 for m in man),'max alpha',collections.Counter(m['alpha'][1] for m in man).most_common(8))
print('flat',sum(m['flat'] for m in man),'pixels total',sum(m['w']*m['h'] for m in man))
