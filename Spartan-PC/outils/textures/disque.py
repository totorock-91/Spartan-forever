"""Files of an ISO 9660 disc image, read in place: walk(path) gives (name, position, size)."""
import struct
def walk(path):
    with open(path,'rb') as f:
        f.seek(16*2048); v=f.read(2048)
        if v[1:6]!=b'CD001': raise ValueError('not an ISO 9660 image: '+path)
        todo=[('',)+struct.unpack('<I4xI',v[158:170])]
        while todo:
            base,lba,size=todo.pop(); f.seek(lba*2048); d=f.read(size); o=0
            while o<size:
                n=d[o]
                if n==0: o=(o//2048+1)*2048; continue
                l,s=struct.unpack('<I4xI',d[o+2:o+14]); name=d[o+33:o+33+d[o+32]]
                if name not in (b'\0',b'\1'):
                    name=base+name.decode('latin-1').split(';')[0]
                    if d[o+25]&2: todo.append((name+'/',l,s))
                    else: yield name,l*2048,s
                o+=n
