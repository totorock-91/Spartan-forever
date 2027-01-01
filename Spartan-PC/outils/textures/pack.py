#!/usr/bin/env python3
"""<work>/raw (x4 pictures) -> a texture pack with PCSX2 names, for the recompiled game and for PCSX2.

  pack.py <work folder> <pack folder> <masters folder> <processes>

Opaque textures: DDS BC7, checked so that no opaque pixel falls under the PS2's 128 (the game tests for it) and that the
colours stay within 36 dB; the few that do not are stored without loss.
Textures with transparency: DDS without loss when the game uses levels of detail, else PNG.
A texture whose levels the game asks for from level n on gets the picture of that level x4, as the console would pick it.
Several names of one picture are hard links to one file."""
import sys,os,json,struct,numpy as np
from multiprocessing import Pool
from PIL import Image
import etcpak,texture2ddecoder as td
t,out,mas,procs=sys.argv[1],sys.argv[2],sys.argv[3],int(sys.argv[4])
def half(a):
    """one level down: colours weighted by opacity, so that hidden colours do not bleed into edges"""
    h,w=a.shape[:2]; a=a.reshape(h//2,2,w//2,2,4) if h>1 and w>1 else None
    if a is None: return None
    al=a[...,3:4]; s=al.sum((1,3)); m=a[...,:3].mean((1,3)); c=np.where(s>0,(a[...,:3]*al).sum((1,3))/np.maximum(s,1e-6),m); return np.concatenate([c,s/4],-1)
def dds(levels,fourcc_bc7,w,h):
    n=len(levels); pitch=len(levels[0]) if fourcc_bc7 else w*4
    hd=struct.pack('<4s7I44x',b'DDS ',124,0x1|0x2|0x4|0x1000|(0x80000 if fourcc_bc7 else 0x8)|(0x20000 if n>1 else 0),h,w,pitch,0,n)
    # PCSX2's loader takes BC7 with the DX10 header only, and uncompressed RGBA with the old header only (red in the lowest byte)
    hd+=struct.pack('<2I4s5I',32,4,b'DX10',0,0,0,0,0) if fourcc_bc7 else struct.pack('<8I',32,0x41,0,32,0xff,0xff00,0xff0000,0xff000000)
    hd+=struct.pack('<4I4x',0x1000|(0x400008 if n>1 else 0),0,0,0)+(struct.pack('<5I',98,3,0,1,0) if fourcc_bc7 else b'')
    return hd+b''.join(levels)
def bc7(a):
    """BC7 where no pixel loses opacity: blocks that did are encoded again in mode 5, whose opacity has 8 bits of its own"""
    h,w=a.shape[:2]; q=etcpak.BC7CompressBlockParams(); q.m_weights=[1,1,1,64]; q.m_uber_level=1
    dec=lambda d,w,h:np.frombuffer(td.decode_bc7(d,w,h),np.uint8).reshape(h,w,4)[...,[2,1,0,3]]
    d=bytearray(etcpak.compress_bc7(np.ascontiguousarray(a).tobytes(),w,h,q)); o=dec(bytes(d),w,h)
    if w>=4 and h>=4:
        bad=(o[...,3]<a[...,3]).reshape(h//4,4,w//4,4).any((1,3)); by,bx=np.nonzero(bad)
        if len(by):
            strip=np.concatenate([a[y*4:y*4+4,x*4:x*4+4] for y,x in zip(by,bx)],1); q5=etcpak.BC7CompressBlockParams(); q5.m_weights=[1,1,1,64]; q5.m_uber_level=1; q5.m_mode_mask=1<<5
            e=etcpak.compress_bc7(np.ascontiguousarray(strip).tobytes(),strip.shape[1],4,q5)
            for k,(y,x) in enumerate(zip(by,bx)): i=(y*(w//4)+x)*16; d[i:i+16]=e[k*16:k*16+16]
            o=dec(bytes(d),w,h)
    return bytes(d),int((a[...,3].astype(int)-o[...,3]).max()),float(((o[...,:3].astype(float)-a[...,:3])**2).mean())
def blur(x,r,wy,wx):
    """box blur three times (nearly a Gaussian), borders repeated where the texture repeats"""
    for ax,wr in ((0,wy),(1,wx)):
        for _ in range(3):
            q=np.pad(x,[(r+1,r) if i==ax else (0,0) for i in range(x.ndim)],mode='wrap' if wr else 'symmetric'); c=np.cumsum(q,ax,dtype=np.float64); n=x.shape[ax]
            x=((np.take(c,range(2*r+1,2*r+1+n),ax)-np.take(c,range(0,n),ax))/(2*r+1)).astype(np.float32)
    return x
def recolour(rgb,s,wy,wx):
    """the model changes the brightness of grainy textures by up to 25 of 255: put the original's colours back over areas of about 8 pixels, keep the model's drawing"""
    h,w=s.shape[:2]; vis=(s[...,3]>0).astype(np.float32)[...,None]
    if not vis.any(): return rgb
    d=(s[...,:3].astype(np.float32)-rgb.reshape(h,4,w,4,3).mean((1,3)))*vis; r=min(2,(min(h,w)-1)//2)
    if r<1: return rgb
    lo=blur(d,r,wy,wx)/np.maximum(blur(vis,r,wy,wx),1e-3); lo=np.where(blur(vis,r,wy,wx)>1e-3,lo,0); P=np.pad(np.pad(lo,((1,1),(0,0),(0,0)),mode='wrap' if wy else 'edge'),((0,0),(1,1),(0,0)),mode='wrap' if wx else 'edge')
    y=(np.arange(4*h)+.5)/4+.5; x=(np.arange(4*w)+.5)/4+.5; y0=np.floor(y).astype(int); x0=np.floor(x).astype(int); fy=(y-y0)[:,None,None].astype(np.float32); fx=(x-x0)[None,:,None].astype(np.float32)
    return (rgb+(P[y0][:,x0]*(1-fy)*(1-fx)+P[y0+1][:,x0]*fy*(1-fx)+P[y0][:,x0+1]*(1-fy)*fx+P[y0+1][:,x0+1]*fy*fx)).clip(0,255)
def work(m):
    i=m['id']; s=np.asarray(Image.open(f'{t}/src/{i}.png')); rgb=np.asarray(Image.open(f'{t}/raw/{i}.rgb.png').convert('RGB')); h,w=s.shape[:2]
    if rgb.shape!=(4*h,4*w,3): return i,'wrong size %s'%(rgb.shape,),0,0,0
    wy,wx=m['seam_y']<1.6,m['seam_x']<1.6; rgb=recolour(rgb.astype(np.float32),s,wy,wx); vis=s[...,3]>0
    if vis.any() and not vis.all():   # pixels far under full transparency keep the original's hidden colour, should the game ever draw them opaque
        n=vis.copy()
        for _ in range(2): q=np.pad(n,1,mode='edge'); n=np.logical_or.reduce([q[1+y:h+1+y,1+x:w+1+x] for y in(-1,0,1) for x in(-1,0,1)])
        far=np.repeat(np.repeat(~n,4,0),4,1); rgb[far]=np.repeat(np.repeat(s[...,:3],4,0),4,1)[far]
    var=m['alpha'][2]>1
    if var:
        a=np.asarray(Image.open(f'{t}/raw/{i}.a.png')).astype(np.float32)/255*128; p=np.pad(s[...,3].astype(np.float32),1,mode='edge')
        nb=np.stack([p[1+dy:h+1+dy,1+dx:w+1+dx] for dy in(-1,0,1) for dx in(-1,0,1)]); lo,hi=(np.repeat(np.repeat(x,4,0),4,1) for x in (nb.min(0),nb.max(0)))
        a=np.clip(a,lo,hi)      # never more or less than around it in the original: solid stays exactly 128, empty exactly 0
    else: a=np.full((4*h,4*w),float(s[0,0,3]),np.float32)
    im=np.dstack([rgb.astype(np.float32),a]); u8=lambda x:(x+.5).clip(0,255).astype(np.uint8)
    Image.fromarray(u8(im),'RGBA').save(f'{mas}/{i}.png',compress_level=4)
    last=max(n[0] for n in m['names']); err=0; mse=0; kept=0
    lossless=False
    if var and last==0: blobs={0:('png',None)}
    else:
        lv=[im]
        while last and min(lv[-1].shape[:2])>4: lv.append(half(lv[-1]))
        enc=[]; lossless=var
        for x in lv:
            x=u8(x)
            if var: enc.append(x.tobytes())
            else: d,e,q=bc7(x); enc.append(d); err=max(err,e); mse=max(mse,q) if len(enc)<=4 else mse   # the game uses four levels at most
        if not var and (err>0 or mse>16): lossless=True; enc=[u8(x).tobytes() for x in lv]   # a pixel fell under the opaque value, or the colours suffer (under 36 dB): keep it exact
        kept=0 if lossless else mse
        blobs={k:('dds',dds(enc[k:],not lossless,4*w>>k,4*h>>k)) for k in range(last+1)}
    first={}; size=0
    for k,n in m['names']:
        ext,b=blobs[k]; f=f'{out}/{n}.{ext}'
        if k in first: os.link(first[k],f); continue
        if ext=='png': Image.fromarray(u8(im),'RGBA').save(f,compress_level=6)
        else: open(f,'wb').write(b)
        first[k]=f; size+=os.path.getsize(f)
    return i,'png' if blobs[0][0]=='png' else 'dds rgba' if lossless else 'dds bc7',size,0 if lossless else err,kept
if __name__=='__main__':
    man=json.load(open(t+'/manifest.json')); os.makedirs(out,exist_ok=True); os.makedirs(mas,exist_ok=True)
    if os.listdir(out): sys.exit('the pack folder is not empty: '+out)
    miss=[m['id'] for m in man if not os.path.exists(f"{t}/raw/{m['id']}.rgb.png") or (m['alpha'][2]>1 and not os.path.exists(f"{t}/raw/{m['id']}.a.png"))]
    if miss: print('not upscaled yet, left out:',len(miss)); man=[m for m in man if m['id'] not in set(miss)]
    with Pool(procs) as p: R=p.map(work,man,4)
    import collections; print(collections.Counter(r[1] for r in R)); print('pictures',len(R),'files',len(os.listdir(out)),'MB on disk',sum(r[2] for r in R)>>20)
    print('largest loss of opacity in BC7:',max(r[3] for r in R),'| worst colour quality in BC7: %.1f dB'%(10*np.log10(65025/max(max(r[4] for r in R),1e-9))))
