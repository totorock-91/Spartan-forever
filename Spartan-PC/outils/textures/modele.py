"""Upscaling model (ncnn RRDB, .param and .bin) -> ONNX, same layers and weights:  modele.py <model> <model.onnx>

<model>: Real-ESRGAN's release .zip, whose realesrgan-x4plus-anime is what Upscayl calls "Digital Art", or the path of another model without .param"""
import sys,struct,zipfile,numpy as np,onnx
from onnx import helper as H,TensorProto as T,numpy_helper as N
p,dst=sys.argv[1:3]; o=0; nodes=[]; init=[]; al={}
if p.lower().endswith('.zip'):
    with zipfile.ZipFile(p) as z: par,b=(z.read('models/realesrgan-x4plus-anime'+e) for e in ('.param','.bin'))
else: par,b=(open(p+e,'rb').read() for e in ('.param','.bin'))
r=lambda x:al.get(x,x)
for l in par.decode().split('\n')[2:]:
    f=l.split()
    if not f: continue
    t,name,ni,no=f[0],f[1],int(f[2]),int(f[3]); i=[r(x) for x in f[4:4+ni]]; ou=f[4+ni:4+ni+no]; a=dict(x.split('=') for x in f[4+ni+no:])
    if t=='Input': inp=ou[0]
    elif t=='Split':
        for x in ou: al[x]=i[0]
    elif t=='Convolution':
        n,k,pad,cnt=int(a['0']),int(a['1']),int(a['4']),int(a['6']); tag=struct.unpack('<I',b[o:o+4])[0]; o+=4
        if tag==0x01306B47: w=np.frombuffer(b,'<f2',cnt,o).astype(np.float32); o+=(cnt*2+3)//4*4
        elif tag==0: w=np.frombuffer(b,'<f4',cnt,o).copy(); o+=cnt*4
        else: raise ValueError(hex(tag))
        bias=np.frombuffer(b,'<f4',n,o).copy(); o+=n*4
        init+=[N.from_array(w.reshape(n,-1,k,k),name+'.w'),N.from_array(bias,name+'.b')]; act=a.get('9')
        nodes.append(H.make_node('Conv',[i[0],name+'.w',name+'.b'],[ou[0]+('_c' if act else '')],kernel_shape=[k,k],pads=[pad]*4))
        if act: assert act=='2'; nodes.append(H.make_node('LeakyRelu',[ou[0]+'_c'],ou,alpha=float(a['-23310'].split(',')[1])))
    elif t=='Concat': nodes.append(H.make_node('Concat',i,ou,axis=1))
    elif t=='Interp':
        assert a['0']=='1'; init.append(N.from_array(np.array([1,1,2,2],np.float32),name+'.s')); nodes.append(H.make_node('Resize',[i[0],'',name+'.s'],ou,mode='nearest',nearest_mode='floor',coordinate_transformation_mode='asymmetric'))
    elif t=='BinaryOp': assert a.get('0','0')=='0'; nodes.append(H.make_node('Add',i,ou))
    elif t=='Eltwise':
        assert a['0']=='1'; c=[float(x) for x in a['-23301'].split(',')[1:]]; ts=[]
        for j,(x,k) in enumerate(zip(i,c)):
            if k==1: ts.append(x); continue
            init.append(N.from_array(np.array(k,np.float32),'%s.k%d'%(name,j))); nodes.append(H.make_node('Mul',[x,'%s.k%d'%(name,j)],['%s_m%d'%(name,j)])); ts.append('%s_m%d'%(name,j))
        nodes.append(H.make_node('Add',ts,ou))
    else: raise ValueError(t)
assert o==len(b),(o,len(b))
g=H.make_graph(nodes,'digital-art-4x',[H.make_tensor_value_info(inp,T.FLOAT,['n',3,'h','w'])],[H.make_tensor_value_info('output',T.FLOAT,['n',3,'H','W'])],init)
m=H.make_model(g,opset_imports=[H.make_opsetid('',17)]); m.ir_version=9; onnx.checker.check_model(m); onnx.save(m,dst); print('all weights used',o,'bytes; nodes',len(nodes))
