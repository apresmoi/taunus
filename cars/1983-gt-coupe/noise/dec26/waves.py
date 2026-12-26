"""Look for the leading wave after averaging over repetitions. Also keep null results."""
import json
import numpy as np
from scipy import signal
from day import WORK, OUT, RATE
from rhythm import repeated_sound, burst_onsets, hissing_burst
from listen import channels, SPANS, STARTS, CLICKS


def stack(sol):
    waves={}
    for i,a,b,c in SPANS:
        key=f'{i}-{a}'
        data=np.load(WORK/f'fold-{key}.npz')
        ts=data['ts']
        if len(ts)<35:
            continue
        m=channels(sol,i,a-.5,b+.5)
        row={}
        for angle,band in [(375,[1200,5000]),(505,[3000,6500]),(220,[1200,5000])]:
            times=ts[:,angle//5]
            times=times[np.linspace(0,len(times)-1,min(len(times),100),dtype=int)]
            d,av,q=repeated_sound(m,times,band,{},slack=.005)
            row[angle]=dict(first=d,likeness=q,times=times.round(5).tolist())
            if angle==375:
                # Changing the support of the stack can select another oscillation.
                row[angle]['second']=repeated_sound(m,times,band,{},window=(-.005,.006),slack=.005)[0]
        if i!=4 or a<80 or 278<=a<306:
            ons=burst_onsets(m[1],ts[:,3],[6000,19000],0)
            if len(ons)>6:
                row[30]=dict(first=hissing_burst(m,m[1],ons[:100,0],{}),times=ons[:,0].round(5).tolist())
        waves[key]=row
        print(key,flush=True)
    (WORK/'waves.json').write_text(json.dumps(waves,allow_nan=False))
    return waves


def transient(m,t,kind):
    # Trace the first step before cranking overwhelms it. Vary threshold
    # and band to expose precursor noise and split attacks.
    x=np.stack([p.cut(t-.1,t+.025) for p in m])
    at=[]
    for low in [800,1800,2800]:
        y=abs(signal.sosfilt(signal.butter(2,low,'highpass',fs=RATE,output='sos'),x))
        a,b=(3450,4480) if kind=='start' else (4280,5240)
        peak=y[:,a:b].max(1)
        for depth in [10,12,14,16]:
            threshold=np.maximum(peak*10**(-depth/20),6*y[:,200:3300].std(1))
            cross=y[:,a:b]>threshold[:,None]
            ok=cross.any(1)
            at.append(np.where(ok,a+cross.argmax(1),np.nan))
    at=np.array(at)
    gap=at[:,1:]-at[:,:1]
    return gap,20*np.log10(np.std(x[:,a:b],axis=1)+1e-10)


if __name__=='__main__':
    stack(json.loads((OUT/'places.json').read_text()))
