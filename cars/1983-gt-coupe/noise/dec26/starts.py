"""What is heard after a start: the hard bursts of the first seconds, and a fast ticking on the driver's side.

The bursts begin with the starter and go on for 4 to 8 s after the engine has caught, long after the starter's
tones have gone. The ticking comes twice per turn between 1,200 and 1,600 rpm, and only in videos 1 and 2.
"""
import numpy as np
from scipy import signal
from scipy.ndimage import gaussian_filter1d, median_filter

from day import RATE
from listen import STANDS, channels, stand
from ticks import onset

# Video, start, and the seconds after it in which the bursts are loud enough to time.
BURSTS = [(1,55.924,.3,4.5),(1,81.856,.3,4.2),(1,144.591,.3,4.8),(2,87.352,2.6,5.2),(3,38.329,1.9,4.8),(3,230.296,.3,4.2),
          (3,241.716,.3,4.4),(4,28.322,.3,1.2),(4,31.079,.3,3.),(4,114.39,.3,1.),(4,117.33,.3,4.7),(4,197.446,.3,.9),
          (4,200.944,.3,4.1),(4,356.996,.3,5.6),(4,370.092,2.3,5.6)]
TICKING = [(57,79),(83,112),(112,141),(145,175)]    # video 1, while the engine runs
STEP = 12


def loudness(sol,video,a,b):
    m=channels(sol,video,a-.3,b+.3)
    sos=signal.butter(6,[2000,13500],'bandpass',fs=RATE,output='sos')
    x=[signal.sosfiltfilt(sos,q.samples.astype(float)) for q in m]
    n=min(map(len,x))
    return m,np.array([y[:n] for y in x]),np.array([10*np.log10(gaussian_filter1d(y[:n]**2,STEP)+1e-20)[::STEP] for y in x])


def delays(x,k,reach):
    """First arrivals about step k, against the fixed microphone."""
    j=k*STEP
    at=[j-reach+onset(y[j-reach:j+reach]) for y in x]
    return np.subtract(at[1:],at[0])


def bursts(sol,video,a,b):
    """Jumps in loudness on either microphone: the 3 ms after against the 3 ms before."""
    m,x,loud=loudness(sol,video,a,b)
    w=int(.003*RATE/STEP)
    total=np.c_[np.zeros(4),np.cumsum(loud,1)]
    k=np.arange(w,loud.shape[1]-w)
    jump=np.full(loud.shape,-99.)
    jump[:,k]=(total[:,k+w]-2*total[:,k]+total[:,k-w])/w
    peaks=signal.find_peaks(jump[:2].max(0),height=8,distance=int(.018*RATE/STEP))[0]
    return m,[delays(x,p,190) for p in peaks if a<m[0].origin+p*STEP/RATE<b]


def ticking(sol,a,b):
    """Sharp sounds that are at least 6 dB louder on the driver's ledge than on the battery ledge."""
    m,x,loud=loudness(sol,1,a,b)
    up=loud[0]-median_filter(loud[0],int(.12*RATE/STEP)|1)
    out=[]
    for p in signal.find_peaks(up,height=9,distance=int(.012*RATE/STEP))[0]:
        near=slice(max(0,p-8),p+16)
        if a<m[0].origin+p*STEP/RATE<b and loud[1,near].max()<loud[0,near].max()-6:
            out.append(delays(x,p,190))
    return m,out


def usual(values):
    """The most common value and its error. Echoes scatter the rest, so a median would be drawn to them."""
    grid=np.arange(-170,171)
    peak=lambda some: grid[np.exp(-.5*((grid[:,None]-some)/14)**2).sum(1).argmax()]
    rng=np.random.default_rng(1983)
    return float(peak(values)),float(np.std([peak(rng.choice(values,len(values))) for _ in range(60)]))


def table(groups):
    """One row for the moving microphone at each place, and for each channel of the phone at each of its two poses."""
    out={}
    for (place,pose),(m,rows) in groups.items():
        for k,name in enumerate([place,'L'+pose,'R'+pose]):
            values=np.array(rows)[:,k]
            lag,error=usual(values)
            row=dict(samples=lag,count=len(values),mad=float(np.median(abs(values-lag))),position=m[k+1].position.tolist(),
                     sigma=float(np.hypot(19 if k else 14,error)))
            # The phone hung the same way at several places. The one with most bursts counts.
            if name not in out or out[name]['count']<row['count']:
                out[name]=row
    return out


def found(sol):
    groups={}
    for video,start,a,b in BURSTS:
        m,rows=bursts(sol,video,start+a,start+b)
        key=STANDS[stand(video,start+a)],'b' if video==4 and start>160 else 'a'
        groups.setdefault(key,(m,[]))[1].extend(rows)
    yield 'start-clatter','3-230.6',table(groups)
    rows=[]
    for a,b in TICKING:
        m,more=ticking(sol,a,b)
        rows+=more
    yield 'fast-ticks','1-82.5',table({('battery','a'):(m,rows)})
