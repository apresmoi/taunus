import numpy as np
from solve import *
def tension(s, least=25, show=40):
    """Median miss of the links of each pair of photos, the worst first."""
    ok=s.known[s.photo[s.a]]&s.known[s.photo[s.b]]&s.allowed; a,b=s.a[ok],s.b[ok]; e=s.epipolar(a,b); i,j=np.minimum(s.photo[a],s.photo[b]),np.maximum(s.photo[a],s.photo[b]); key=i.astype(int)*1000+j
    od=np.argsort(key,kind='stable'); key,e=key[od],e[od]; u,st,n=np.unique(key,return_index=True,return_counts=True)
    r=sorted(((float(np.median(e[q:q+c])),s.T[k//1000],s.T[k%1000],int(c)) for k,q,c in zip(u,st,n) if c>=least),reverse=True)
    print('worst pairs:',' | '.join(f'{x[1]} {x[2]} {x[3]}: {x[0]:.1f}' for x in r[:show])); return r
