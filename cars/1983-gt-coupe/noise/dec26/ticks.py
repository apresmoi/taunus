"""The run of light ticks that follows many stops: its rhythm, and when each tick reaches the four channels.

A run has two strikes about 0.2 s apart. After the second the gaps shrink, like those of a small part that
bounces on a stop. The strikes are hard enough for the metal to carry them to the moving microphone about a
millisecond before the air does, so only the lighter ticks give a place.
"""
import numpy as np
from scipy import signal

from day import RATE
from listen import channels

# Seconds from the moment the crank rests: the two strikes, the ticks after the first and those after the second.
RUNS = [(1,53.40,(.528,.742),(.546,.567,.634,.722),(.820,.876,.916,.943)),
        (1,79.88,(.358,.530),(.417,.439),(.551,.591,.653,.693,.718,.741)),
        (1,176.63,(1.074,1.328),(1.091,1.202,1.222),(1.347,1.390,1.446,1.487,1.513)),
        (3,227.25,(.481,.663),(.495,.550,.572),(.682,.723,.779,.820,.847)),
        (4,354.92,(.210,.369),(.226,.263),(.392,.432,.490,.530,.557,.574)),
        (4,392.19,(.179,.408),(.201,.222,.242,.277),(.421,.468,.525,.558,.580,.600))]
BANDS = [(1500,9000),(2500,14000),(4000,15000)]


def onset(x):
    """The sample that best divides quiet from sound, after Akaike."""
    k=np.arange(20,len(x)-20)
    power=np.cumsum(x*x)
    before,after=power[k]/k,(power[-1]-power[k])/(len(x)-k)
    return k[np.argmin(k*np.log(before+1e-20)+(len(x)-k)*np.log(after+1e-20))]


def arrivals(sol,video,t):
    """Samples by which the moving microphone and the phone's two channels hear a tick later than the fixed one."""
    m=channels(sol,video,t-.25,t+.25)
    found=[]
    for bounds in BANDS:
        sos=signal.butter(3,bounds,'bandpass',fs=RATE,output='sos')
        at=[]
        for mic in m:
            c=int((t-mic.origin)*RATE)
            x=signal.sosfilt(sos,mic.samples.astype(float))[c-1100:c+900]
            peak=250+np.convolve(x**2,np.ones(48)/48,'same')[250:].argmax()
            a=max(0,peak-600)
            at.append(a+onset(x[a:peak+30]))
        found.append(np.subtract(at[1:],at[0]))
    middle=np.median(found,0)
    return middle,np.abs(found-middle).max(0),m


def heard(sol):
    """When each light tick reaches the four channels, in samples on a clock of its own, and where these were."""
    out=[]
    for video,rest,_,*ticks in RUNS:
        for after in np.concatenate(ticks):
            gaps,spread,m=arrivals(sol,video,rest+after)
            out.append(dict(video=video,rest=rest,time=round(rest+float(after),3),at=[0.,*gaps.astype(float)],spread=[2.,*spread.astype(float)],
                            position=[q.position.tolist() for q in m]))
    return out


def misfit(points,ticks,speed):
    """How badly each point explains the ticks, and the number of arrivals to spare. Every tick keeps its own moment."""
    total,spare=np.zeros(len(points)),-3
    for tick in ticks:
        spread=np.array(tick['spread'])
        use=spread<=14
        if use.sum()<3:
            continue
        far=np.linalg.norm(points[:,None]-np.array(tick['position'])[None,use],axis=2)*RATE/speed
        weight=1/np.hypot(np.array([5,7,8,8]),spread/1.5)[use]
        gap=np.array(tick['at'])[use]-far
        gap-=(gap*weight**2).sum(1,keepdims=True)/(weight**2).sum()
        # Echoes and the way through the metal make some arrivals far too late or too early.
        total+=(1.44*(np.sqrt(1+(gap*weight/1.2)**2)-1)).sum(1)
        spare+=use.sum()-1
    if spare<10:
        raise ValueError('Too few clear arrivals to place the ticks')
    return total,spare


def score(points,ticks,speed,least=None):
    """Log likelihood of each point. Softened, because the clocks and the phone's place shift all ticks together."""
    total,spare=misfit(points,ticks,speed)
    least=total.min() if least is None else least
    return -(total-least)*spare/(2*least)/3


def rivals(points,ticks,speed,parts):
    """How often each part, given by the numbers of its points, fits better than all the others in a hundred draws of the stops, and of
    the errors that all ticks share: 4 samples for the clocks and 2.5 cm for the places."""
    stops={}
    for tick in ticks:
        stops.setdefault(tick['rest'],[]).append(tick)
    stops=list(stops.values())
    mine=np.unique(np.concatenate(list(parts.values())))
    parts={name:np.isin(mine,part) for name,part in parts.items()}
    rng=np.random.default_rng(1983)
    first=dict.fromkeys(parts,0)
    for _ in range(100):
        off=rng.normal(0,[5.3,5.3,2,2])
        drawn=[dict(tick,at=tick['at']+off) for k in rng.integers(0,len(stops),len(stops)) for tick in stops[k]]
        total,_=misfit(points[mine],drawn,speed)
        first[min(parts,key=lambda name:total[parts[name]].min())]+=1
    return first


def rhythm():
    """Gap between the strikes and the gaps of the last bounces, in ms. Counted back from each run's 27 ms gap."""
    strikes=[b-a for _,_,(a,b),*_ in RUNS]
    gaps=[]
    for *_,ticks in RUNS:
        gap=np.diff(ticks)*1000
        k=int(np.argmin(abs(gap-26)))
        gaps.append(gap[k-2:k+1])
    return dict(betweenStrikesMs=[round(1000*min(strikes)),round(1000*max(strikes))],
                bouncesMs=np.median(gaps,0).round().astype(int).tolist(),runs=len(RUNS),
                afterRest=[min(r[2][0] for r in RUNS),max(r[2][0] for r in RUNS)])
