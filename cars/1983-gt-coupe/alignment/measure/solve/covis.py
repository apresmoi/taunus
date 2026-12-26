"""Pairs of photos worth matching again: they share tracks, or look at the same region from not too different places."""
import numpy as np, json, sys
from links import grp
z=np.load(sys.argv[1]); T=[str(t) for t in z['names']]; n=len(T)
X,R,C,f,c=z['X'],z['R'],z['C'],z['f'],z['c']; op,og=z['o_photo'],z['o_point']
import scipy.sparse as sp
A=sp.csr_matrix((np.ones(len(op),np.float32),(op,og)),shape=(n,len(X))); S=(A@A.T).toarray(); np.fill_diagonal(S,0)
rng=np.random.default_rng(0); P=X[rng.permutation(len(X))[:15000]]
seen=np.zeros((n,len(P)),bool); D=np.zeros((n,len(P))); W=np.zeros((n,len(P),3),np.float32)
for i in range(n):
    q=(P-C[i])@R[i].T; d=q[:,2]; uv=q[:,:2]/np.where(np.abs(d)<1e-9,1e-9,d)[:,None]*f[i]+c[i]; med=np.median(np.linalg.norm(X[og[op==i]]-C[i],axis=1)) if (op==i).any() else 1
    v=P-C[i]; r=np.linalg.norm(v,axis=1); D[i]=r; W[i]=v/r[:,None]
    seen[i]=(d>0)&(uv>0).all(1)&(uv[:,0]<4000)&(uv[:,1]<1868)&(r<6*med)
pairs=set()
for i in range(n):
    for j in range(i+1,n):
        b=seen[i]&seen[j]; ok=0
        if b.sum()>25:
            ca=(W[i][b]*W[j][b]).sum(1); s=D[i][b]/D[j][b]; ok=int(((ca>.6)&(s<4)&(s>.25)).sum())
        if S[i,j]>=6 or ok>80: pairs.add((T[i],T[j]))
print(len(pairs),'pairs; sharing tracks',int((S>=6).sum()//2)); json.dump(sorted(pairs),open(sys.argv[2],'w'))
