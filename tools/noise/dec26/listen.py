"""Find idle signatures, speed and independent lags with changing stands."""
import numpy as np
import soundfile as sf
from scipy import signal

from day import OUT, WORK, RATE, FILES, Mic, files, to_shared_clock, json
from snaps import view, stand, STANDS
import events
from rhythm import engine_speed

# Avoid handling and calibration. Learn zero on the battery channel like Dec 24.
SPANS = [(3,257,325,275),(3,41,111,98),(3,111,172,162),(3,176,227,200),
         (3,230.6,240,236),(3,242.1,257,247),(3,325,364.5,341),
         (1,48.5,53.2,50),(1,56.6,79.7,72),(1,82.5,142,125),(1,145,176,153),
         (2,90.2,161.7,106),(4,31.5,78,43),(4,92,113,102),(4,119.5,146,129),
         (4,174,195.3,187),(4,201.4,234,220),(4,246,271,256),
         (4,278,305,301),(4,314,354.6,324),(4,357.4,366.6,362),(4,372.2,392,383)]


def channels(sol,i,a,b):
    phone,dji=files(i)
    stamp=list(FILES)[i-1]
    clocks=sol['videos'][stamp]['clocks']
    t=(a+b)/2
    out=[]
    for (path,_),key,place in zip(dji,['fixed','moving'],['fixed',STANDS[stand(i,t)]]):
        r=clocks[key]
        scale=1/(1+r['drift'])
        first=round((a-r['start'])*RATE*scale)-128
        raw=sf.read(path,start=first,frames=round((b-a)*RATE*scale)+256,dtype='float32')[0]
        y=to_shared_clock(raw,RATE,(a-r['start'])*RATE*scale-first,(scale-1)*RATE,0,0,b-a)
        out.append(Mic(key,key,np.array(sol['places'][place]['capsule']),y,RATE,a))
    y=sf.read(phone,start=round(a*RATE),frames=round((b-a)*RATE),dtype='float32')[0]
    for key,pos,x in zip(['L','R'],sol['phone'][view(i,t)],y.T):
        out.append(Mic(key,'phone',np.array(pos),x,RATE,a))
    return out


def quiet(i,t):
    # The owner snaps during the last three idles. Exclude the whole walk
    # for waveform matching and firing levels, with a full cycle at each end.
    keep=np.ones_like(t,dtype=bool)
    if i==4:
        for a,b in [(251.8,253.7),(283.2,290.5),(334.6,341)]:
            keep&=(t<a)|(t>b)
    return keep


def fold(sol):
    template=None
    for i,a,b,c in SPANS:
        key=f'{i}-{a}'
        m=channels(sol,i,a-.5,b+.5)
        pair=m[:2] if template is not None else m[1::-1]
        try:
            info,pattern,ts,profile,fast,power=events.idle_cycles(pair,a,b,(c,c+2),template)
        except ValueError as e:
            t,h=engine_speed(pair,a,b,(c,c+2),(500,1800))
            info=dict(fromSeconds=t[0],step=.1,rpm=(30*h[::5]).round().astype(int).tolist(),warning=str(e))
            ts=profile=fast=np.array([])
        else:
            if template is None:
                profile=profile[::-1]
                template=profile[0,1:]-np.median(profile[0,1:],axis=1,keepdims=True)
                # Recompute the fixed-channel firing comparison in this first interval.
                idx=np.clip(np.rint((ts-a)*1000).astype(int),0,power.shape[2]-1)
                info['firings']=events.firings(events.db(events.gaussian_filter1d(power[1,0],1)[idx]))
            good=quiet(i,ts[:,0])
            if not good.all():
                info['excludedCycles']=int((~good).sum())
                ts=ts[good]
                idx=np.clip(np.rint((ts-a)*1000).astype(int),0,power.shape[2]-1)
                folded=events.db(events.gaussian_filter1d(power,1,axis=2)[:,:,idx])
                profile=np.median(folded,axis=2)
                info['firings']=events.firings(folded[0,0])
            del power
        print(key,info.get('idleRpm'),info.get('idleSeconds'),info.get('patternMatch'),flush=True)
        np.savez(WORK/f'fold-{key}.npz',info=json.dumps(info),ts=ts,profile=profile,fast=fast)


if __name__=='__main__':
    fold(json.loads((OUT/'places.json').read_text()))

# Slower isolated clicks and starter attacks read to the nearest ms.
STARTS = [[45.600,55.924,81.856,144.591],[87.352],[38.329,230.296,241.716],
          [28.322,31.079,114.39,117.33,197.446,200.944,356.996,367.382,370.092]]
STOPS = [[53.3,79.8,142.1,176.5],[161.9],[227.3,240.1,364.6],
         [30.8,113.4,115.9,195.5,199.9,354.8,366.8,369.8,392.2]]
CLICKS = [[53.93,54.15,54.32,80.25,80.41,80.58,80.75,143.4,143.58,177.26,177.71,177.96],
          [161.98,162.24,162.75],[227.74,227.92,228.07,229.41,240.81,241.29,364.74],
          [195.62,196.09,355.13,355.29,355.45,366.92,392.37,392.60,392.75,393.20]]
