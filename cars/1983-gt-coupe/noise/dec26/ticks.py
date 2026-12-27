"""The run of light ticks that follows many stops: its rhythm, and when each tick reaches the four channels.

A run has two strikes about 0.2 s apart. After the second the gaps shrink, like those of a small part that
bounces on a stop. The strikes are hard enough for the metal to carry them to the moving microphone about a
millisecond before the air does, so only the lighter ticks give a place.
"""
import numpy as np
from scipy import signal
from scipy.ndimage import gaussian_filter1d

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


def bounces(sol):
    """One event per tick whose arrival agrees in every band, for the map."""
    for video,rest,_,*ticks in RUNS:
        for after in np.concatenate(ticks):
            t=rest+after
            gaps,spread,m=arrivals(sol,video,t)
            level=[]
            for mic in m:
                x=signal.sosfiltfilt(signal.butter(3,[2000,16000],'bandpass',fs=RATE,output='sos'),mic.samples.astype(float))
                c=int((t-mic.origin)*RATE)
                level.append(10*np.log10(gaussian_filter1d(x**2,38)[c-150:c+250].max()+1e-12))
            sure=spread.max()<=12 and abs(gaps[0])<150
            yield dict(kind='stop',video=video,time=round(t,3),relativeTime=round(float(after),3),db=np.round(level[:2],2).tolist(),
                       bandHz=[2000,16000],count=1,delay=float(gaps[0]) if sure else None,error=float(spread[0]),
                       direct=gaps.astype(float).tolist() if sure else [None]*3,pickMad=spread.astype(float).tolist(),
                       signature=np.round(level,2).tolist())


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
