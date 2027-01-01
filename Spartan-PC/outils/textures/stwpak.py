"""PAK1 reader for Spartan: Total Warrior (PS2)."""
import struct, os
class Pak:
    def __init__(self, path, base=0, size=None):
        self.path=path; self.f=open(path,'rb'); self.base=base
        self.size=size if size is not None else os.path.getsize(path)-base
        self.f.seek(base); magic,n,count,align=struct.unpack('<4sIII',self.f.read(16))
        if magic!=b'PAK1': raise ValueError('not PAK1: %r'%magic)
        self.count,self.align=count,align
        raw=self.f.read(2*n); ends=struct.unpack('<%dI'%count,self.f.read(4*count))
        self.entries=[]; o=0; prev=16+2*n+4*count
        for i in range(count):
            e=o
            while raw[e:e+2]!=b'\0\0': e+=2
            name=raw[o:e].decode('utf-16le'); o=e+2
            start=(prev+align-1)//align*align
            self.entries.append((name,start,ends[i]-start)); prev=ends[i]
        self.end=prev
    def read(self,i):
        n,s,l=self.entries[i]; self.f.seek(self.base+s); return self.f.read(l)
