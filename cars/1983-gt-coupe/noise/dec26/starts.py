"""What is heard at a start and after it: the clunk of the starter, a clatter low on the battery side, and a fast ticking on the
driver's side.

The clatter begins with the starter and goes on for 3 to 6 s after the engine has caught. Its bursts are too ragged to
time one by one. Instead, the sudden rises in loudness are compared between every two microphones for each delay,
averaged over all bursts, and added up at every point of the car, with the way that the sound has to go round the parts.
The clunk goes through the same mill. It is known where that comes from, so it shows how exact the method is.
The ticking comes twice per turn between 1,200 and 1,600 rpm, and only in videos 1 and 2.
"""
from itertools import combinations

import numpy as np
from scipy import signal
from scipy.ndimage import gaussian_filter1d, median_filter

from day import RATE
from listen import STANDS, STARTS, channels, stand
from paths import look, walls, ways
from snaps import view
from sound import band
from ticks import onset

# Video, clunk of the starter, and the seconds from there until the engine catches and until the clatter stops.
# The other attempts did not keep running long enough.
STARTED = [(1,55.924,1.6,5.),(1,81.856,1.6,5.5),(1,144.591,2.,4.8),(2,87.352,2.6,6.),(3,38.329,1.8,5.2),(3,230.296,1.2,4.6),
           (3,241.716,1.4,4.8),(4,31.079,.5,4.2),(4,117.33,1.2,5.),(4,200.944,.5,4.2),(4,356.996,1.45,5.9),(4,370.092,2.2,8.1)]
TICKING = [(57,79,72),(83,112,125),(112,141,125),(145,175,153)]    # video 1, while the engine runs, and when it idles
STEP = 12
REACH = 230         # the longest delay looked at, in samples
PAIRS = list(combinations(range(4),2))


def loudness(m):
    return np.array([10*np.log10(gaussian_filter1d(band(q.samples.astype(float),2000,14000,RATE,6)**2,STEP)+1e-20)[::STEP] for q in m])


def sudden(m,a,b,least=7):
    """When either ledge microphone gets louder by so many dB, the 3 ms after against the 3 ms before."""
    loud = loudness(m[:2])
    w = int(.003*RATE/STEP)
    total = np.c_[np.zeros(2),np.cumsum(loud,1)]
    k = np.arange(w,loud.shape[1]-w)
    jump = ((total[:,k+w]-2*total[:,k]+total[:,k-w])/w).max(0)
    t = m[0].origin+(w+signal.find_peaks(jump,height=least,distance=int(.015*RATE/STEP))[0])*STEP/RATE
    return t[(t>a)&(t<b)]


def rises(mic):
    """How fast the loudness grows, and nothing where it falls. So the first sound counts and not its echoes."""
    y = band(mic.samples.astype(float),1500,14000 if mic.name in ('fixed','moving') else 13000,RATE,6)
    return np.maximum(gaussian_filter1d(np.log(gaussian_filter1d(y*y,8)+1e-13),8,order=1),0)


def alike(x,y):
    """Likeness for every delay of y behind x. Both reach beyond the 1040 samples that are compared."""
    x = x[REACH:-REACH]-x[REACH:-REACH].mean()
    y = y-y.mean()
    return signal.correlate(y,x,'valid',method='fft')/(np.linalg.norm(x)*np.linalg.norm(y))


def likeness(sol,spans):
    """One row for each burst and pair, sorted by the place of the moving microphone and the pose of the phone."""
    out = {}
    for video,a,b in spans:
        m = channels(sol,video,a-.4,b+.4)
        change = [rises(q) for q in m]
        for t in sudden(m,a,b):
            i = round((t-m[0].origin)*RATE)
            cut = [x[i-REACH-420:i+REACH+620] for x in change]
            out.setdefault((STANDS[stand(video,t)],view(video,t)),[]).append([alike(cut[p],cut[q]) for p,q in PAIRS])
    return {key:np.array(rows) for key,rows in out.items()}


def travel(sol,points,groups):
    """Samples that sound takes from every point to the four channels of each group, round the parts in between."""
    out = {}
    for fitted in (True,False):                         # the air filter was on in the first two videos
        some = [key for key in groups if (key[1]<'v3')==fitted]
        if not some:
            continue
        solid,known = walls(fitted),{}
        for place,pose in some:
            mics = [tuple(sol['places'][p]['capsule']) for p in ('fixed',place)]+[tuple(p) for p in sol['phone'][pose]]
            for mic in mics:
                if mic not in known:
                    known[mic] = look(ways(solid,np.array(mic)),points)*RATE/sol['speed']
            out[place,pose] = [known[mic] for mic in mics]
    return out


def steer(curves,counts,far):
    """How well each point explains the delays. Every curve counts in units of its own scatter."""
    total = 0
    for key,rows in curves.items():
        z = gaussian_filter1d(rows,7,axis=1)
        z -= np.median(z,1,keepdims=True)
        z /= 1.4826*np.median(abs(z),1,keepdims=True)
        for curve,(p,q) in zip(z,PAIRS):
            with np.errstate(invalid='ignore'):         # where no sound gets out
                at = np.nan_to_num(far[key][q]-far[key][p],nan=1e6,posinf=1e6,neginf=1e6)+REACH
            at = np.rint(at).astype(int)
            inside = (at>=0)&(at<len(curve))
            total = total+np.sqrt(counts[key])*np.where(inside,curve[at*inside],0)
    return total


def nudge(far,rng):
    """The same ways with the errors that every sound shares: 4 samples for each clock, 2.5 cm for each microphone. The phone's two
    openings have one clock and a known gap."""
    drawn = {}
    off = lambda size,*what: drawn.setdefault(what,rng.normal(0,size))
    out = {}
    for (place,pose),known in far.items():
        shift = [off(4,'clock',pose[:2],'fixed')+off(3.5,'fixed'),off(4,'clock',pose[:2],'moving')+off(3.5,place),off(2,pose,'L'),off(2,pose,'R')]
        out[place,pose] = [way+by for way,by in zip(known,shift)]
    return out


def settle(sol,points,parts,spans):
    """The best point for a hundred draws of the sudden sounds in these spans and of the errors. And how often each part, given by the
    numbers of its points, fits better than all the others."""
    groups = likeness(sol,spans)
    far = travel(sol,points,groups)
    counts = {key:len(rows) for key,rows in groups.items()}
    rng = np.random.default_rng(1983)
    best,first = [],dict.fromkeys(parts,0)
    for _ in range(100):
        curves = {key:rows[rng.integers(0,len(rows),len(rows))].mean(0) for key,rows in groups.items()}
        score = steer(curves,counts,nudge(far,rng))
        best.append(points[score.argmax()])
        first[max(parts,key=lambda name:score[parts[name]].max())] += 1
    return dict(sounds=sum(counts.values()),draws=np.round(best,3).tolist(),fitsBest=first)


def clatter(sol,points,parts):
    """Video 1 is left out: the fast ticking lies over its clatter."""
    return settle(sol,points,parts,[(video,clunk+caught+.6,clunk+quiet) for video,clunk,caught,quiet in STARTED if video>1])


def clunk(sol,points,parts):
    """The starter's gear jumps forward, and 30 ms later it is in."""
    return settle(sol,points,parts,[(video,t-.02,t+.06) for video,times in enumerate(STARTS,1) for t in times])


def density(points,draws):
    """Log likelihood of each point, from the middle and the scatter of the draws."""
    gap = points-np.mean(draws,0)
    return -.5*((gap@np.linalg.inv(np.cov(np.transpose(draws))))*gap).sum(1)


def usual(values):
    """The most common value and its error. Echoes scatter the rest, so a median would be drawn to them."""
    grid = np.arange(-170,171)
    peak = lambda some: grid[np.exp(-.5*((grid[:,None]-some)/14)**2).sum(1).argmax()]
    rng = np.random.default_rng(1983)
    return float(peak(values)),float(np.std([peak(rng.choice(values,len(values))) for _ in range(60)]))


def ticking(sol):
    """Usual delays of the sharp sounds in video 1 that are at least 6 dB louder on the driver's ledge than on the battery ledge."""
    rows = []
    for a,b,_ in TICKING:
        m = channels(sol,1,a-.3,b+.3)
        x = [band(q.samples.astype(float),2000,13500,RATE,6) for q in m]
        loud = loudness(m)
        up = loud[0]-median_filter(loud[0],int(.12*RATE/STEP)|1)
        for p in signal.find_peaks(up,height=9,distance=int(.012*RATE/STEP))[0]:
            near = slice(max(0,p-8),p+16)
            if a<m[0].origin+p*STEP/RATE<b and loud[1,near].max()<loud[0,near].max()-6:
                at = [onset(y[p*STEP-190:p*STEP+190]) for y in x]           # first arrivals about the peak
                rows.append(np.subtract(at[1:],at[0]))
    out = {}
    for name,values,mic in zip(['battery','La','Ra'],np.array(rows).T,m[1:]):
        lag,error = usual(values)
        out[name] = dict(samples=lag,count=len(values),mad=float(np.median(abs(values-lag))),position=mic.position.tolist(),
                         sigma=float(np.hypot(14 if name=='battery' else 19,error)))
    return out
