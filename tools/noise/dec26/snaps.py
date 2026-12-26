"""Fit rays, first waves, four pairs of clocks and the common phone body."""
import cv2
import numpy as np
from scipy.optimize import least_squares

from day import FIRST, OUT, FILES, RATE, candidates, pick, json

# Position of the striking finger in a 256 x 144 frame and rough optical
# depth in cm from apparent hand size. None = no reliable direction.
HANDS = [
 [(256,51,62),(239,47,63),(227,44,61),(208,33,40),None,
  (211,46,8),(91,84,10),(98,87,16),(89,73,25),(47,73,37),None,
  (32,58,51),(22,52,61),(20,53,64),(17,45,58),(112,49,34),
  (260,49,31),None,(247,56,58),(182,76,19),None,None,None,None],
 [(249,66,61),(239,52,62),(243,46,61),(202,52,39),(184,42,20),
  (165,55,12),(172,98,10),(173,96,10),(98,82,20),(60,72,42),None,
  (21,53,59),(10,54,67),(10,53,63),(16,51,55),(118,61,35),
  (240,74,32),None,(247,39,49),(160,41,40),(115,57,37),
  (41,50,49),(51,89,40),(232,79,11),None,(238,50,61),(174,50,33),
  (156,62,15),(55,55,40),(32,56,54),(145,71,17),(240,64,12),None,(250,46,51),None],
 [None,None,None,None,None,None,(243,45,19),(198,50,17),
  (145,77,20),(110,89,23),(69,79,38),None,(19,61,55),(16,58,55),None,
  (166,54,23),(223,63,19),None,None,None,(207,52,40),(131,39,26),None,
  (84,74,46),(59,79,46)],
 [None,(141,111,12),(155,80,13),(174,85,17),(196,91,19),None,None,
  (151,52,36),(74,63,43),(53,70,46),(138,54,28),(237,54,30),(208,91,40),(115,125,34),
  (143,17,62),(144,16,62),(254,47,65),(253,49,65),
  (73,119,45),(73,119,46),(82,117,46),(87,116,45),(235,73,53),(236,71,54),
  (237,79,54),(190,32,20),(192,39,13),(151,132,61),(231,79,56),(232,78,56),
  (228,75,55),(222,75,55),(77,11,55),(70,2,56),(68,2,57),
  (167,52,18),(154,64,12),(105,53,16),(69,6,55),(78,7,53),(75,4,53),
  None,None,None,(156,141,19),(244,90,55),(244,93,54),(137,109,41),(146,91,46),
  (165,81,53),(164,83,52),(151,70,52)]]

CAMS = json.loads((FIRST/'cams.json').read_text())
CAMS['v1'] = CAMS['v3']
STANDS = ['fixed','battery','cowl','crossbar','corner','exhaust','bumper']
PRIOR = np.array([[.596,.833,1.17],[-.585,.836,1.175],[.012,.93,.885],
                  [-.055,.778,1.80],[.388,.48,1.70],[-.39,.49,1.29],[0,.40,2.046]])
SD = np.array([[.018]*3,[.018]*3,[.02]*3,[.02]*3,[.04,.09,.03],
               [.06,.055,.12],[.05,.06,.05]])
# Apparent slopes (samples per second) left after first-look alignment.
SLOPE = np.array([[.714,-.162],[1.001,.805],[.178,.438],[.031,.007]])
START = np.array([[r['start'] for r in rows.values()] for rows in FILES.values()])
SKIP = [26.83,31.3,31.76,14.88,77.69,8.02,9.05,11.33,12.22,13.28,15.43,8.32]


def view(i,t):
    if i==2:
        return 'v2a' if t<40 else 'v2b'
    if i==4:
        return 'v4a' if t<160 else 'v4b'
    return f'v{i}'


def stand(i,t):
    return 1 if i!=4 else 1+int(np.searchsorted([82,150,240,277,308],t))


def read():
    rows=[]
    for i in range(1,5):
        for (t,d,levels),h in zip(pick(i,candidates(i)),HANDS[i-1],strict=True):
            if t in SKIP:
                continue
            c=CAMS[view(i,t)]
            u,v,z=h or (128,72,50)
            ray=cv2.undistortPoints(np.array([[[u,v]]])*7.5,np.array(c['K']),np.array(c['D']))
            direction=np.r_[ray.ravel(),1]@c['R']
            rows.append((i-1,t,stand(i,t),d[1:],c['C'],c['R'],direction,z/100,
                         .034 if h else .75,levels))
    return [np.array(y) for y in zip(*rows)]


def phone(side):
    return np.array([[-.137,.02,-.008],[.019,.02,-.008]])+[.118 if side else 0,0,0]


def unpack(x):
    return x[0],x[1:9].reshape(4,2),x[9:17].reshape(4,2),x[17:38].reshape(-1,3),x[38:44].reshape(2,3),x[44:].reshape(-1,3)


def model(data,x):
    i,t,j,dt,C,R,ray,z,err,levels=data
    speed,offset,slope,m,p,q=unpack(x)
    pos=np.concatenate([C[:,None,:]+p@R,m[np.zeros(len(i),int),None,:],m[j,None,:]],1)
    flight=np.linalg.norm(q[:,None,:]-pos,axis=2)*RATE/speed
    gap=dt-(flight[:,1:]-flight[:,:1])
    gap[:,1:]-=offset[i]+slope[i]*(t[:,None]-START[i])
    return gap


def fit(data,marks,side=0,start=None,mask=None,swap=False):
    i,t,j,dt,C,R,ray,z,err,levels=data
    axis=ray/np.linalg.norm(ray,axis=1)[:,None]
    centre=C+ray*z[:,None]
    prior=PRIOR.copy()
    sd=SD.copy()
    if marks:
        for name,row in marks.items():
            if name in STANDS:
                k=STANDS.index(name)
                prior[k]=np.asarray(row['at'])+.015*np.array(row['facing'])
                sd[k]=.028
    if swap:
        prior[5:]=prior[[6,5]]
        sd[5:]=sd[[6,5]]
    weight=np.ones_like(dt) if mask is None else mask.copy()
    weight[j>=5,2]*=.45
    def robust(x):
        return x*np.sqrt(2/(1+np.sqrt(1+(x/1.6)**2)))
    def residual(x):
        speed,offset,slope,m,p,q=unpack(x)
        delta=q-centre
        along=(delta*axis).sum(1)
        across=delta-axis*along[:,None]
        return np.r_[(speed-349)/3,((slope-SLOPE)/np.array([[.008],[.014],[.005],[.010]])).ravel(),
                     ((m-prior)/sd).ravel(),((p-phone(side))/.018).ravel(),
                     ((p[1]-p[0]-[.155,0,0])/[.006,.02,.01]),
                     (across/err[:,None]).ravel(),along/np.where(err>.1,.6,.045+.23*z),
                     robust(model(data,x)*weight/[3,4,4]).ravel()]
    if start is None:
        start=np.r_[349,[5,-12,2,-16,59,33,94,106],SLOPE.ravel(),prior.ravel(),phone(side).ravel(),centre.ravel()]
    # All strikes depend on the common parameters but only on their own 3 coordinates.
    n=len(i)
    pattern=np.zeros((len(residual(start)),len(start)),bool)
    pattern[:,:44]=True
    pattern[-7*n:,44:]=np.repeat(np.eye(n,dtype=bool)[np.r_[np.arange(n).repeat(3),np.arange(n),np.arange(n).repeat(3)]],3,1)
    return least_squares(residual,start,x_scale='jac',
                         jac_sparsity=pattern,ftol=1e-6,max_nfev=60)


def solve():
    data=read()
    i,t,j,dt,C,R,ray,z,err,levels=data
    owner=OUT/'owner-places.json'
    marks=json.loads(owner.read_text())['places'] if owner.exists() else {}
    trial=fit(data,marks)
    costs=dict(exhaustFirst=trial.cost,bumperFirst=fit(data,marks,swap=True).cost,
               cameraAtLeft=fit(data,marks,1).cost)
    mask=np.ones_like(dt)
    # The bumper is screened by the radiator. Reject the entire moving
    # channel there. Do not pull the clock to fit sound round the block.
    mask[j==6,2]=0
    mask[(j==5)&(np.abs(model(data,trial.x)[:,2])>20),2]=0
    mask[(np.abs(model(data,trial.x))*mask).max(1)>12]=0
    result=fit(data,marks,start=trial.x,mask=mask)
    x=result.x
    speed,offset,slope,m,p,q=unpack(x)
    gap=model(data,x)
    # In each fold estimate clocks without these snaps. For the held out
    # sources use just the picture then predict the two independent pairs.
    held=np.zeros_like(dt)
    shifts=[]
    for k in range(5):
        group=np.arange(len(i))%5==k
        train=mask.copy()
        train[group]=0
        other=fit(data,marks,start=x,mask=train)
        # No warm-start leakage from the strike positions into the test.
        unpack(other.x)[-1][group]=C[group]+ray[group]*z[group,None]
        held[group]=model(data,other.x)[group]
        _,o,s,*_=unpack(other.x)
        shifts.append([o-offset,o-offset+(s-slope)*np.array([176,162,365,392])[:,None]])
    shift=np.max(np.abs(shifts),axis=(0,1))
    jac=result.jac.toarray()
    cov=np.linalg.pinv(jac.T@jac)[:17,:17]
    places={}
    for k,(key,pos,n) in enumerate(zip(STANDS,m,[[0,1,0],[0,1,0],[0,0,1],[0,1,0],[-1,0,0],[1,0,0],[0,-1,0]])):
        mark=marks.get(key)
        n=mark['facing'] if mark else n
        at=pos-.015*np.array(n)
        delta=100*np.linalg.norm(at-mark['at']) if mark else None
        places[key]=dict(at=at.round(4).tolist(),facing=n,capsule=pos.round(4).tolist(),
                         prior=PRIOR[k].tolist(),fromPriorCm=round(100*np.linalg.norm(pos-PRIOR[k]),1),
                         ownerDifferenceCm=delta,checkOwner=bool(mark and delta>5))
    video={}
    for a,(stamp,rows) in enumerate(FILES.items()):
        clocks={}
        for b,(key,r) in enumerate(rows.items()):
            clocks[key]=dict(file=r['file']+'.WAV',start=r['start']-offset[a,b]/RATE,
                             drift=r['drift']-(1+r['drift'])*slope[a,b]/RATE)
        keep=(i==a)&(mask[:,2]>0)
        vis=keep&(err<.1)
        def stats(e):
            return dict(medianAbsolute=np.median(abs(e),axis=0).round(2).tolist(),
                        p90Absolute=np.percentile(abs(e),90,axis=0).round(2).tolist(),
                        rms=np.sqrt(np.mean(e**2,axis=0)).round(2).tolist())
        endpoints=[]
        for when in [(45,87,38,28)[a],(176,162,365,392)[a]]:
            B=np.zeros((2,17))
            for b in range(2):
                B[b,1+2*a+b]=1
                B[b,9+2*a+b]=when-START[a,b]
            endpoints.append(np.sqrt(np.diag(B@cov@B.T)))
        video[stamp]=dict(clockSdAtEnds=np.round(endpoints,2).tolist(),clocks=clocks,fit=stats(gap[keep]),visibleHeldOut=stats(held[vis]),
                          counts=[int(keep.sum()),int(vis.sum())],foldClockMaxChange=shift[a].round(2).tolist(),
                          snaps=[dict(t=t[b],place=STANDS[j[b]],visible=bool(err[b]<.1),
                                      xyz=q[b].round(3).tolist(),use=mask[b].astype(int).tolist(),
                                      residual=gap[b].round(1).tolist(),heldOut=held[b].round(1).tolist() if err[b]<.1 else None,
                                      roughDelays=dt[b].round(2).tolist(),db=levels[b].tolist())
                                 for b in np.flatnonzero(i==a)])
    cams={v:(np.array(c['C'])+p@c['R']).round(4).tolist() for v,c in CAMS.items()}
    out=dict(ownerUsed=marks,places=places,phone=cams,phoneLocal=p.tolist(),speed=speed,videos=video,
             firstFitCosts=costs,nonSnaps=SKIP,order=['R-L','fixed-L','moving-L'],
             clock='phone seconds = start + file seconds * (1 + drift)')
    (OUT/'places.json').write_text(json.dumps(out,indent=1,allow_nan=False)+'\n')
    return out

if __name__=='__main__':
    solve()
