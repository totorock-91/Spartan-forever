"""PCSX2 texture names (XXH3-64) computed straight from TIM2 files."""
import re, struct, numpy as np, xxhash
def tables(path):
    t=open(path).read(); out={}
    for name,shape in (('columnTable8',(16,16)),('columnTable4',(16,32)),('columnTable32',(8,8))):
        m=re.search(r'constexpr u\d+ '+name+r'\[\d+\]\[\d+\] =\s*\{(.*?)\n\};',t,re.S)
        body=re.sub(r'//[^\n]*','',m.group(1))
        out[name]=np.array([int(x) for x in re.findall(r'\d+',body)]).reshape(shape)
    return out
class Namer:
    def __init__(self, gstables):
        t=tables(gstables)
        # memory position -> linear pixel position inside a block
        self.inv8=np.argsort(t['columnTable8'].reshape(-1)); self.inv4=np.argsort(t['columnTable4'].reshape(-1))
        self.inv32=np.argsort(t['columnTable32'].reshape(-1))
    def blocks(self,idx,bw,bh):
        h,w=idx.shape
        return idx.reshape(h//bh,bh,w//bw,bw).transpose(0,2,1,3).reshape(-1,bw*bh)
    def texhash(self,idx,psm):
        """idx: uint8 [h,w] palette indices (T8/T4) or uint32 [h,w] (CT32)"""
        h,w=idx.shape
        if psm==0x13:
            if w<16 or h<16: return xxhash.xxh3_64_intdigest(idx.tobytes())
            return xxhash.xxh3_64_intdigest(self.blocks(idx,16,16)[:,self.inv8].tobytes())
        if psm==0x14:
            if w<32 or h<16: return xxhash.xxh3_64_intdigest(idx.tobytes())
            b=self.blocks(idx,32,16)[:,self.inv4]
            return xxhash.xxh3_64_intdigest((b[:,0::2]|(b[:,1::2]<<4)).astype(np.uint8).tobytes())
        if psm==0:
            if w<8 or h<8: return xxhash.xxh3_64_intdigest(idx.tobytes())
            return xxhash.xxh3_64_intdigest(self.blocks(idx,8,8)[:,self.inv32].tobytes())
        raise ValueError(psm)
def unswizzle_clut(c):
    """CSM1 order -> index order for 256 colours"""
    o=c.copy()
    for i in range(0,256,32): o[i+8:i+16],o[i+16:i+24]=c[i+16:i+24].copy(),c[i+8:i+16].copy()
    return o
def expand16(c,ta0,ta1,aem):
    c=c.astype(np.uint32)
    a=np.where(c&0x8000,ta1,ta0)
    if aem: a=np.where(c==0,0,a)
    return ((c&0x1f)<<3)|((c&0x3e0)<<6)|((c&0x7c00)<<9)|(a.astype(np.uint32)<<24)
class Tim2:
    def __init__(self,d):
        assert d[:4]==b'TIM2'
        ver,fmt,pics=struct.unpack('<BBH',d[4:8]); o=128 if fmt==1 else 16
        (tot,cs,isz,hs,self.ncol,pf,self.mips,self.ct,self.it,self.w,self.h)=struct.unpack('<IIIHHBBBBHH',d[o:o+24])
        self.tex0,self.tex1,self.texa,self.texc=struct.unpack('<QQII',d[o+24:o+48])
        img=np.frombuffer(d,np.uint8,isz,o+hs); clut=d[o+hs+isz:o+hs+isz+cs]
        self.psm={3:0,2:1,1:2,4:0x14,5:0x13}[self.it]; self.levels=[]; p=0; w,h=self.w,self.h
        for m in range(self.mips):
            if self.psm==0x13: n=w*h; a=img[p:p+n].reshape(h,w)
            elif self.psm==0x14:
                n=w*h//2; b=img[p:p+n]; a=np.empty(w*h,np.uint8); a[0::2]=b&15; a[1::2]=b>>4; a=a.reshape(h,w)
            elif self.psm==0: n=w*h*4; a=img[p:p+n].copy().view(np.uint32).reshape(h,w)
            else: raise ValueError(self.psm)
            self.levels.append(a); p+=n; w=max(w//2,1); h=max(h//2,1)
        self.pal16=self.pal32=None
        if self.ncol:
            t=self.ct&0x3f
            if t==1: c=np.frombuffer(clut,'<u2',self.ncol)
            elif t==3: c=np.frombuffer(clut,'<u4',self.ncol)
            else: raise ValueError('clut type %x'%self.ct)
            if self.ncol==256 and not self.ct&0x80: c=unswizzle_clut(c)
            if t==1: self.pal16=c
            else: self.pal32=c
    def palette(self,ta0=0,ta1=0x80,aem=0):
        return self.pal32 if self.pal32 is not None else expand16(self.pal16,ta0,ta1,aem)
    def rgba(self,level=0,**k):
        a=self.levels[level]
        v=a if self.psm==0 else self.palette(**k)[a]
        return np.stack([v&255,(v>>8)&255,(v>>16)&255,(v>>24)&255],-1).astype(np.uint8)
def bits(psm,w,h): return psm|(w.bit_length()-1)<<6|(h.bit_length()-1)<<10
