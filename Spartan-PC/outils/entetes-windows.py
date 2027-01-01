"""Windows headers under the spelling the sources use (Windows.h ...), for a case-sensitive host: one-line forwarders in <out>."""
import os,re,sys
tree,inc,out=sys.argv[1:4]; os.makedirs(out,exist_ok=True)
have={}
for r,_,fs in os.walk(inc):
    for f in fs: have.setdefault(os.path.relpath(os.path.join(r,f),inc).lower(),os.path.relpath(os.path.join(r,f),inc))
want=set()
for top in ('pcsx2-gs','runtime','host','recomp'):
    for r,_,fs in os.walk(os.path.join(tree,top)):
        for f in fs:
            if f.endswith(('.h','.hpp','.cpp','.c','.inl','.cc')):
                for m in re.finditer(r'^\s*#\s*include\s*[<"]([^>"]+)[>"]',open(os.path.join(r,f),errors='replace').read(),re.M): want.add(m.group(1).replace('\\','/'))
n=0
for w in sorted(want):
    h=have.get(w.lower())
    if h and h!=w and not os.path.exists(os.path.join(inc,w)):
        p=os.path.join(out,w); os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'w').write('#pragma once\n#include <%s>\n'%h); n+=1; print(w,'->',h)
print(n,'forwarders')
