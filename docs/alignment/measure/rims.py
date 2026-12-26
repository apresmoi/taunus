"""All rims: outer lip from outside, inner lip from below, both with the same radius. Everything in the solution's coordinates, millimetres."""
import sys
from circle import *
from cam import load
OUT={'fR':((-785,262,1281),(-1,0,0),['161418','161442','161439']),'fL':((790,273,1284),(1,0,0),['161428','161522','161520','161823']),'rR':((-798,281,-1293),(-1,0,0),['161448','161450','161451','161459']),'rL':((790,288,-1290),(1,0,0),['161510','161513'])}
IN={'fR':(['161900','161857'],[(285,360),(0,75)]),'fL':(['161910','161914'],[(105,255)]),'rR':(['162542','162608','162540'],[(110,300)]),'rL':(['162546','162611','162614','162544'],[(250,360),(0,70)])}
R0=180.3; WIDE=159.1
def outer(cams,w,fixed=False,**k):
    c,a,ph=OUT[w]; ph=[t for t in ph if t in cams]
    if len(ph)<2: return None
    return fit(cams,ph,c,a,R0,reaches=(35,20,10,6,4,3),hide=tyre_hides,free_r=not fixed,**k)
def inner(cams,w,axis,guess=None,tilt=.01,reaches=(12,8,5,4,3)):
    s=OUT[w][1][0]; ph,arcs=IN[w]; ph=[t for t in ph if t in cams]; g=np.array(guess if guess is not None else (s*626,275,OUT[w][0][2]),float)
    return fit(cams,ph,g,axis,R0,reaches=reaches,arcs={t:arcs for t in ph},free_r=False,least=3,tilt=tilt)
def inner_tries(cams,w,axis,guess,tilt=.004,reaches=(6,4,3)):
    """From several starts: the one whose edge is found on the most places and fits best counts."""
    s=OUT[w][1][0]; best=None
    for dx in (-6,-2,2,6,10):
        for dy,dz in ((0,0),(-5,0),(5,0),(0,-6),(0,6)):
            r=inner(cams,w,axis,np.array(guess)+[s*dx,dy,dz],tilt,reaches)
            if r is None: continue
            n=sum(v[2] for v in r['miss'].values()); q=np.mean([v[0] for v in r['miss'].values()]); g=n/(q+.35)
            if np.abs(r['c']-guess).max()<16 and (best is None or g>best[0]): best=(g,r)
    return best[1] if best else None
if __name__=='__main__':
    for f in sys.argv[1:]:
        cams=load(f); print(f)
        for w in OUT:
            o=outer(cams,w); s=OUT[w][1][0]
            if o: print(' ',w,'outer',o['c'].round(1),'axis',o['n'].round(4),'r',round(o['r'],1),'sd',o['sd'].round(2)[:3],{t:round(v[0],1) for t,v in o['miss'].items()})
            ax=o['n'] if o else np.array([s,0,0.]); g=o['c']-WIDE*o['n'] if o else None
            for tl in ((.004,) if w[0]=='f' else (.02,)):
                i=inner_tries(cams,w,ax,g if g is not None else np.array([s*626,275,OUT[w][0][2]]),tl)
                if i: print('      inner',i['c'].round(1),'axis',i['n'].round(4),'apart from outer - 164:',(i['c']-g).round(1) if o else None,'sd',i['sd'].round(1)[:3],{t:tuple(round(q,1) for q in v) for t,v in i['miss'].items()})
