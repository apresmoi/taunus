"""Everything with all matches. full.py start.npz out.npz floors matches...  [--keep-sessions 0,1]"""
import sys
from solve import *
from cam import Cam
from tension import tension
import solid, body
flag=[a for a in sys.argv if a.startswith('--')]; sys.argv=[a for a in sys.argv if not a.startswith('--')]
src, dst, floors = sys.argv[1], sys.argv[2], [float(v) for v in sys.argv[3].split(',')]
t0=time.time(); s=Solution(*load_matches(sys.argv[4:])); s.sure=load_matches.sure; s.start(src); s.unit=1.0; s.same_stand='--world' in flag; print(s.sure,'sure of',len(s.a),'links',round(time.time()-t0),'s',flush=True)
drop=next((a[7:].split(',') for a in flag if a.startswith('--drop=')),[])
for t in drop: s.known[s.T.index(t)]=False
glossy=[t for t in s.T if s.known[s.T.index(t)] and ('161442'<=t<='161522' or t in('161819','161823','162156') or '162234'<=t<='162251' or '162510'<=t<='162531')]
def repaint():
    c={t:Cam(s.R[k],s.C[k],s.f[k],s.c[k],s.lens,s.main[k],s.focus[k],s.spin[k],s.slide[k]) for t in glossy for k in [s.T.index(t)]}
    m=solid.maps(c,glossy,1.0); np.savez('sfm/solidf.npz',**m); s.paint=mirrors(s.T,s.photo,s.uv,'sfm/solidf.npz')
def far(tag):
    ok=s.known[s.photo[s.a]]&s.known[s.photo[s.b]]&s.allowed; a,b=s.a[ok],s.b[ok]; e=s.epipolar(a,b); key=s.photo[a].astype(int)*1000+s.photo[b]
    u,i,n=np.unique(key,return_inverse=True,return_counts=True); g=np.bincount(i,weights=e<3)/n; big=n>=30
    S=np.array([session(t) for t in s.T]); cr=np.minimum(S[s.photo[a]],1)!=np.minimum(S[s.photo[b]],1); cr=(S[s.photo[a]]!=S[s.photo[b]])
    print(tag,'photos',s.known.sum(),'links',len(a),'<3px',(e<3).mean().round(3),'pairs with 30+ links',big.sum(),'agreeing',(g[big]>.6).sum(),'not at all',(g[big]<.2).sum(),'| across sessions',cr.sum(),'median',np.median(e[cr]).round(2),round(time.time()-t0),'s',flush=True)
if '--pins' in flag: s.controls()
repaint(); B=body.tree() if '--paint' in flag else None
for step,f in enumerate(floors):
    s.pin_sigma=(10,4,2,1.2)[min(step,3)]
    s.sort_links(B); s.tracks(limit=max(4,f/4),floor=f); n0=len(s.X); s.drop_pairs(); s.thin(); print('   points',n0,'kept',len(s.X)); s.adjust(10,scale=max(3,f/6)); repaint(); far(f'floor {f}'); s.save(dst)
tension(s,show=50)
