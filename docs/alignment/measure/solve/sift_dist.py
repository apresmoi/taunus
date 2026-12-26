"""Keeps the guided matches of pairs that share something for certain, and only those whose descriptors are close."""
import numpy as np, sys, json
import scipy.sparse as sp
src, cams, dst = sys.argv[1:4]
z=np.load(src); c=np.load(cams); T=[str(t) for t in c['names']]; at={t:i for i,t in enumerate(T)}
A=sp.csr_matrix((np.ones(len(c['o_photo']),np.float32),(c['o_photo'],c['o_point'])),shape=(len(T),len(c['X']))); S=(A@A.T).toarray()
D={}
def desc(t):
    if t not in D:
        if len(D)>30: D.pop(next(iter(D)))
        d=np.load(f'feat/{t}.npz')['d'].astype(np.float32); D[t]=d/np.linalg.norm(d,axis=1,keepdims=True)
    return D[t]
h={}; out={}
for key in sorted(z.files):
    a,b=key[:6],key[6:12]; n=S[at[a],at[b]]; m=z[key].astype(int)
    d=np.arccos(np.clip((desc(a)[m[:,0]]*desc(b)[m[:,1]]).sum(1),-1,1))
    h.setdefault('shared >60' if n>60 else 'shared 8-60' if n>=8 else 'none' if n==0 else 'few',[]).append(d)
    if n>=8: out[key]=m[d<(.27 if n>60 else .235)].astype(np.uint16)
for k,v in h.items(): v=np.concatenate(v); print(k,len(v),'distance percentiles',np.percentile(v,[5,25,50,75,95]).round(2),'below .5',(v<.5).mean().round(3),'below .62',(v<.62).mean().round(3))
np.savez(dst,**{k:v for k,v in out.items() if len(v)>=8}); print('kept pairs',len(out),'matches',sum(len(v) for v in out.values()))
