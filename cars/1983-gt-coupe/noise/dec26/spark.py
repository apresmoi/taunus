"""Hear the ignition and time the other noises against it.

Every spark makes a click of a few milliseconds on the driver's side, most of it above 16 kHz. At idle it is
buried and only shows in the average over many cycles, always at the same angle. Single clicks stand out when
the engine comes to rest and at its first compression on the starter.
"""
import json

import numpy as np
from scipy import signal
from scipy.ndimage import gaussian_filter1d, median_filter

from day import OUT, RATE, WORK
from listen import SPANS, STANDS, channels, stand

STEP = 2            # bins per degree in the average cycle
SHOWN = '4-278'     # its cycle is kept for the drawing: the microphone beside the exhaust
# When the crank comes to rest after every stop that ended a run, read off the last rush of air to 10 ms.
REST = [[53.40,79.88,142.16,176.63],[162.05],[227.25,239.95,364.80],[113.65,195.63,354.92,366.75,392.19]]
# Clicks with little else to hear: the last turns before rest, then the first compression of quick restarts.
SINGLE = [(1,53.344),(1,79.803),(1,142.067),(1,176.551),(2,162.017),(3,227.163),(3,239.875),(3,364.714),
          (1,56.072),(1,81.993),(1,144.735),(3,230.457)]
BANDS = [(10,12),(12,14),(14,16),(16,18),(18,20),(20,22),(22,23.8)]  # kHz


def power(mic,low,high=None):
    bounds=[low,high] if high else low
    sos=signal.butter(6,bounds,'bandpass' if high else 'highpass',fs=RATE,output='sos')
    return signal.sosfiltfilt(sos,mic.samples.astype(float))**2


def cycles(ts):
    """Start and end of each cycle that the next one follows without a gap."""
    a=np.sort(ts[:,0])
    gap=np.diff(a)
    ok=abs(gap/np.median(gap)-1)<.27
    return a[:-1][ok],a[1:][ok]


def fold(x,origin,starts,ends):
    """Mean of x in every bin of every cycle."""
    total=np.r_[0,np.cumsum(x)]
    out=[]
    for a,b in zip(starts,ends):
        edge=np.rint((np.linspace(a,b,720*STEP+1)-origin)*RATE).astype(int)
        if edge[0]>=0 and edge[-1]<len(total):
            out.append((total[edge[1:]]-total[edge[:-1]])/np.diff(edge))
    return np.array(out)


def rise(curve,low,high,share):
    """Where the largest pulse between two angles passes a share of its height, and its peak."""
    k=np.arange(low*STEP,high*STEP)
    v=gaussian_filter1d(curve,2.5*STEP,mode='wrap')[k%len(curve)]
    top=v.argmax()
    floor=np.median(v[:len(v)//4])
    i=top-np.argmax(v[top::-1]<floor+share*(v[top]-floor))
    return float(k[i]/STEP),float(k[top]/STEP)


def last_turns(sol,video,rest):
    """Clicks in the last 0.75 s before rest that only the driver's side hears, and only above 18 kHz."""
    m=channels(sol,video,rest-1.05,rest+.35)
    def stands_out(mic,low,high=None):
        loud=10*np.log10(gaussian_filter1d(power(mic,low,high),.0006*RATE)+1e-18)[::12]
        return loud-median_filter(loud,int(.03*RATE/12)|1)
    click,below,other=stands_out(m[0],18000),stands_out(m[0],6000,14000),stands_out(m[1],18000)
    t=m[0].origin+np.arange(len(click))*12/RATE-rest
    found=[]
    for k in signal.find_peaks(click,height=6.5,distance=int(.012*RATE/12))[0]:
        near=slice(max(0,k-14),k+15)
        if -.75<t[k]<.02 and below[near].max()<.62*click[k] and other[near].max()<.75*click[k]:
            found.append(round(float(t[k]),3))
    return found


def energy(mic,times,low,high):
    """Of 8 ms about each click, less the sound around it."""
    total=np.r_[0,np.cumsum(power(mic,low*1000,high*1000))]
    def mean(a,b):
        i,j=(np.rint((times+s-mic.origin)*RATE).astype(int) for s in (a,b))
        return (total[j]-total[i])/(j-i)
    return .008*(mean(-.0025,.0055)-(mean(-.012,-.004)+mean(.009,.015))/2)


def single_clicks(sol):
    rows=[]
    for video,t in SINGLE:
        mic=channels(sol,video,t-.4,t+.4)[0]
        near=round((t-mic.origin)*RATE)+np.arange(-600,600)
        t=mic.origin+near[gaussian_filter1d(power(mic,18000)[near],48).argmax()]/RATE
        rows.append([energy(mic,np.array([t]),*b)[0] for b in BANDS])
    return np.median(rows,0)


def measure(sol):
    runs,average={},[]
    for video,a,b,_ in SPANS:
        key=f'{video}-{a}'
        data=np.load(WORK/f'fold-{key}.npz')
        if len(data['ts'])<35:
            continue
        starts,ends=cycles(data['ts'])
        m=channels(sol,video,a-.5,b+.5)
        def average_cycle(mic,low,high=None,how=np.median):
            x=power(mic,low,high)
            return how(fold(np.minimum(x,np.quantile(x,.999)),mic.origin,starts,ends),0)
        click=average_cycle(m[0],18000,how=np.mean)
        # The hiss covers one of the four sparks. The other three share their angle.
        quarter=np.tile(click.reshape(4,-1)[1:].mean(0),4)
        spark,spark_peak=rise(quarter,130,215,.5)
        hiss=average_cycle(m[1],9000,20000)
        start,peak=rise(hiss,-35,60,.3)
        row=dict(place=STANDS[stand(video,a)],cycles=len(starts),msPerDegree=round(float(np.median(ends-starts)/.72),4),
                 spark=spark-180,sparkPeak=spark_peak-180,hiss=start,hissPeak=peak,
                 knock=rise(average_cycle(m[0],1300,4500),325,420,.3)[0])
        if key==SHOWN:
            row['cycle']=np.round(10*np.log10(gaussian_filter1d(hiss,3*STEP,mode='wrap')[::2*STEP]/np.median(hiss)),2).tolist()
        runs[key]=row
        # Away from the hiss, for the comparison with single clicks
        if len(starts)>60 and row['place']!='cowl':
            t=np.concatenate([starts+(ends-starts)*(quarter_turn*180+176)/720 for quarter_turn in (0,1,2)])
            average.append(([np.clip(e,*np.quantile(e,[.01,.99])).mean() for e in (energy(m[0],t,*b) for b in BANDS)],len(t)))
        print(key,{k:v for k,v in row.items() if k!='cycle'},flush=True)
    idle=np.average([e for e,_ in average],axis=0,weights=[n for _,n in average])
    level=lambda e: np.round(10*np.log10(np.maximum(e,1e-14)),1).tolist()
    steady=[r for r in runs.values() if r['place']=='battery' and r['cycles']>60]
    after=lambda key: float(np.median([(r[key]-r['spark'])%360*r['msPerDegree'] for r in steady]))
    return dict(runs=runs,hissAfterMs=round(after('hiss'),1),knockAfterMs=round(after('knock'),1),
                lastTurns=[dict(video=i,rest=t,clicks=last_turns(sol,i,t)) for i,row in enumerate(REST,1) for t in row],
                clickEnergyDb=dict(kHz=BANDS,single=level(single_clicks(sol)),idle=level(idle)),
                notes='Angles as heard, from the rise of the hiss in the first interval. Sound needs 1 to 2 ms to a microphone.')


if __name__=='__main__':
    found=measure(json.loads((OUT/'places.json').read_text()))
    print({k:v for k,v in found.items() if k!='runs'})
