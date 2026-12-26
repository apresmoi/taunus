"""Adds a session as a block: its photos keep the places they had to each other in an earlier solution, are set down roughly, and then everything
is adjusted together. Across sessions only what lies on the car counts, once the block stands about right.
stage5.py start.npz earlier.npz out.npz session anchor,anchor,... matches..."""
import sys
from solve import *
from cam import Cam
from tension import tension
import solid
src, old, dst, ses, anchors = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5].split(',')
s=Solution(*load_matches(sys.argv[6:])); s.start(src); s.unit=1.0; s.paint=mirrors(s.T,s.photo,s.uv)
z=np.load(old); o={str(t):(z['R'][i],z['C'][i],z['f'][i],z['c'][i]) for i,t in enumerate(z['names'])}
anchors=[t for t in anchors if t in o and s.known[s.T.index(t)]]
A=np.array([o[t][1] for t in anchors]); B=np.array([s.C[s.T.index(t)] for t in anchors]); ca,cb=A.mean(0),B.mean(0); u,d,vt=np.linalg.svd((B-cb).T@(A-ca)); g=np.diag([1,1,np.sign(np.linalg.det(u@vt))]); Q=u@g@vt; k0=(d*np.diag(g)).sum()/((A-ca)**2).sum()
print('anchors',anchors,'scale',k0,'miss mm',(np.linalg.norm(k0*(A-ca)@Q.T+cb-B,axis=1)*1000).round(0))
block=[t for t in s.T if session(t)==ses and t in o]
for t in block:
    k=s.T.index(t); s.R[k]=o[t][0]@Q.T; s.C[k]=k0*Q@(o[t][1]-ca)+cb; s.f[k],s.c[k]=o[t][2],o[t][3]; s.known[k]=True
s.refocus()
glossy=[t for t in block if '162510'<=t<='162531' or t=='162156' or '162234'<=t<='162251']
def cams(ts): return {t:Cam(s.R[k],s.C[k],s.f[k],s.c[k],s.lens,s.main[k],s.focus[k]) for t in ts for k in [s.T.index(t)]}
def far(tag):
    ok=s.known[s.photo[s.a]]&s.known[s.photo[s.b]]&s.allowed; a,b=s.a[ok],s.b[ok]; e=s.epipolar(a,b); key=s.photo[a].astype(int)*1000+s.photo[b]
    u,i,n=np.unique(key,return_inverse=True,return_counts=True); g=np.bincount(i,weights=e<3)/n; big=n>=30
    S=np.array([session(t) for t in s.T]); cr=(S[s.photo[a]]==ses)!=(S[s.photo[b]]==ses)
    print(tag,'photos',s.known.sum(),'links',len(a),'<3px',(e<3).mean().round(3),'pairs with 30+ links',big.sum(),'agreeing',(g[big]>.6).sum(),'not at all',(g[big]<.2).sum(),'| across to this session',cr.sum(),'median miss px',np.median(e[cr]).round(2) if cr.any() else None,'<4px',(e[cr]<4).sum(),flush=True)
    return [(s.T[x//1000],s.T[x%1000],int(c),round(float(v),2)) for x,c,v in zip(u[big],n[big],g[big]) if v<.35]
def repaint():
    if glossy: m=solid.maps(cams(glossy),glossy,1.0); np.savez(f'sfm/solid{ses}.npz',**m); p=mirrors(s.T,s.photo,s.uv,f'sfm/solid{ses}.npz')
    for t in glossy: q=s.photo==s.T.index(t); s.paint[q]=p[q]
def world_too():
    """While the block is being set down, links on the road and houses count across sessions as well."""
    s.sort_links(); ok=s.known[s.photo[s.a]]&s.known[s.photo[s.b]]&~s.paint[s.a]&~s.paint[s.b]; s.allowed=ok
repaint()
for f in (80,40,20,12,8,6,6):
    world_too(); s.tracks(limit=max(4,f/4),floor=f); s.adjust(10,scale=max(3,f/6)); repaint()
far('with road and houses'); s.save(dst.replace('.npz','w.npz')); k=[s.T.index(t) for t in block]; before=s.C[k].copy(),s.R[k].copy()
for f in (25,12,8,6,6,6): s.sort_links(); s.tracks(limit=max(4,f/4),floor=f); s.adjust(12,scale=max(3,f/6)); repaint()
bad=far('only the car across sessions'); print(bad); tension(s,show=30); s.save(dst)
# how the car moved against the road between the sessions, as the two joins see it
dC=(s.C[k]-before[0])*1000; from scipy.spatial.transform import Rotation as Ro
dR=Ro.from_matrix(np.einsum('nji,njk->nik',s.R[k],before[1])).as_rotvec(degrees=True); print('the block moved when road and houses were left out: mm',np.median(dC,0).round(1),'deg',np.median(dR,0).round(3))
