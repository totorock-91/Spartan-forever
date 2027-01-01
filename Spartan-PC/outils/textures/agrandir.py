#!/usr/bin/env python3
"""Upscayl's "Digital Art" model (digital-art-4x) in x4 on the PROCESSOR, with ONNX Runtime. No graphics card involved.
The model file, the one Upscayl uses, is Real-ESRGAN's own, converted layer by layer by modele.py; the result matches Upscayl's program (55 dB).

  agrandir.py <work folder> <model.onnx> <shard> <shards> <threads>

Reads manifest.json and src/<id>.png of the work folder, writes raw/<id>.rgb.png and, when the transparency varies, raw/<id>.a.png.
Files that are already there are skipped, so an interrupted run goes on where it stopped."""
import sys,os,json,time,numpy as np,onnxruntime as ort
from PIL import Image
out,model=sys.argv[1:3]; shard,shards,threads=map(int,sys.argv[3:6])
raw=os.path.join(out,'raw'); os.makedirs(raw,exist_ok=True)
so=ort.SessionOptions(); so.intra_op_num_threads=threads; so.add_session_config_entry('session.intra_op.allow_spinning','0')
net=ort.InferenceSession(model,so,providers=['CPUExecutionProvider'])
PAD,TILE=16,256   # Upscayl works in tiles of 200 with 10 pixels around them
def run(x): return net.run(None,{'data':np.ascontiguousarray(x)[None]})[0][0]
def up(a,wrap_y,wrap_x):
    """a: float [h,w,3] 0..1 -> [4h,4w,3]; borders repeat where the texture repeats, else they are mirrored like in Upscayl"""
    h,w=a.shape[:2]; p=min(PAD,h-1,w-1)
    x=np.pad(a,((p,p),(0,0),(0,0)),mode='wrap' if wrap_y else 'reflect'); x=np.pad(x,((0,0),(p,p),(0,0)),mode='wrap' if wrap_x else 'reflect').transpose(2,0,1)
    y=np.empty((h*4,w*4,3),np.float32)
    for ty in range(0,h,TILE):
        for tx in range(0,w,TILE):
            th,tw=min(TILE,h-ty),min(TILE,w-tx); o=run(x[:,ty:ty+th+2*p,tx:tx+tw+2*p])
            y[ty*4:(ty+th)*4,tx*4:(tx+tw)*4]=o[:,p*4:(p+th)*4,p*4:(p+tw)*4].transpose(1,2,0)
    return y.clip(0,1)
def bleed(c,vis,wy,wx,rounds=32):
    """colours of the visible pixels carried on under the fully transparent ones, so that the model does not draw their hidden black into the edges"""
    c=np.where(vis[...,None],c,0).astype(np.float32); k=vis.astype(np.float32)
    for _ in range(rounds):
        if k.all(): break
        P=lambda x:np.pad(np.pad(x,[(1,1),(0,0)]+[(0,0)]*(x.ndim-2),mode='wrap' if wy else 'edge'),[(0,0),(1,1)]+[(0,0)]*(x.ndim-2),mode='wrap' if wx else 'edge')
        pc,pk=P(c),P(k); h,w=k.shape; sc=sum(pc[1+y:h+1+y,1+x:w+1+x] for y in(-1,0,1) for x in(-1,0,1)); sk=sum(pk[1+y:h+1+y,1+x:w+1+x] for y in(-1,0,1) for x in(-1,0,1))
        new=(k==0)&(sk>0); c[new]=sc[new]/sk[new][:,None]; k[new]=1
    if not k.all(): c[k==0]=c[vis].mean(0)
    return c
def save(a,path): t=path+'.part'; Image.fromarray((a*255+.5).astype(np.uint8)).save(t,'PNG',compress_level=1); os.replace(t,path)
man=sorted(json.load(open(os.path.join(out,'manifest.json'))),key=lambda m:(-m['w']*m['h'],m['id']))[shard::shards]
t0=time.time(); px=0
for n,m in enumerate(man,1):
    a=np.asarray(Image.open(os.path.join(out,'src',m['id']+'.png'))).astype(np.float32); wy,wx=m['seam_y']<1.6,m['seam_x']<1.6
    f=os.path.join(raw,m['id']+'.rgb.png'); vis=a[...,3]>0; c=a[...,:3][vis] if vis.any() else a[...,:3].reshape(-1,3)
    if not os.path.exists(f):
        if np.ptp(c,axis=0).max()==0: save(np.broadcast_to(c[0]/255,(m['h']*4,m['w']*4,3)).astype(np.float32),f)   # one colour: the shape is in the transparency
        else: save(up((a[...,:3] if vis.all() or not vis.any() else bleed(a[...,:3],vis,wy,wx))/255,wy,wx),f); px+=m['w']*m['h']
    f=os.path.join(raw,m['id']+'.a.png')
    if m['alpha'][2]>1 and not os.path.exists(f):
        g=np.repeat((a[...,3:4]/128).clip(0,1),3,-1); save(up(g,wy,wx).mean(-1),f); px+=m['w']*m['h']
    print('%d/%d %s  %.0f s, %.1f kpx/s'%(n,len(man),m['id'],time.time()-t0,px/1000/max(time.time()-t0,.01)),flush=True)
