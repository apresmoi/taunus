"""How often a noise comes per turn of the engine, which tells what can make it.

What is tied to the crankshaft comes once, twice or every other turn. The belts turn everything else at speeds of
its own. The firing beat gives the speed, and its phase in the low sound of all four channels keeps the count of
the turns exact.
"""
import numpy as np
from scipy import signal
from scipy.ndimage import gaussian_filter1d

from day import RATE
from events import db
from listen import channels
from rhythm import engine_speed
from sound import band

# Turns per turn of the crankshaft, from the radii of the belts on the pulleys in models/accessories/measurements.py
TURNS = {'steering pump':53.5/68.4,'fan':78.5/75.5,'compressor':78.5/70.3}
BEATS = np.arange(.3,2.5,.005)


def crankshaft(m,a,b,calm):
    """Every millisecond between two times, and the turns until then. The speed must be plain in the calm stretch."""
    t,firing = engine_speed(m,a,b,calm,(600,2400))
    at = np.arange(t[0],t[-1],.001)
    phase = 2*np.pi*.001*np.cumsum(np.interp(at,t,gaussian_filter1d(firing,2)))
    low = []
    for mic in m:
        x = signal.resample_poly(band(mic.samples.astype(float),18,320,RATE,3),1,48)
        x = np.interp(at,mic.origin+np.arange(len(x))/1000,x)
        low.append(x/(np.sqrt(gaussian_filter1d(x*x,250))+1e-9))
    for width in (110,70):
        found = [gaussian_filter1d(x*np.cos(phase),width)-1j*gaussian_filter1d(x*np.sin(phase),width) for x in low]
        own = [z[at>calm[0]].mean() for z in found]                 # what the way to each microphone adds
        phase += np.unwrap(np.angle(sum(np.conj(c)*z for c,z in zip(own,found))))
    return at,phase/(4*np.pi)


def beats(mic,at,turns,span):
    """How strongly each number of beats per turn shows in the loudness of a span, against the middle one. About 50 turns at a time."""
    loud = db(gaussian_filter1d(band(mic.samples.astype(float),2000,14000,RATE,6)**2,.0012*RATE))
    even = np.arange(*np.interp(span,at,turns),1/90)
    loud = np.interp(np.interp(even,turns,at),mic.origin+np.arange(len(loud))/RATE,loud)
    out = []
    for i in np.array_split(np.arange(len(even)),max(1,round(np.ptp(even)/50))):
        x = np.clip(loud[i]-np.quantile(loud[i],.25),0,20)
        x = (x-gaussian_filter1d(x,1.5*90))*np.hanning(len(x))
        found = abs(np.exp(-2j*np.pi*np.outer(BEATS,even[i]))@x)
        out.append(found/np.median(found))
    return out


def measure(sol,started,ticking):
    """Mean of both ledges and all starts, while the clatter lasts and in the three seconds after it, and the same for the fast ticking."""
    found = {'start-clatter':[],'after':[],'fast-ticks':[]}
    spans = [(video,clunk+caught+.25,clunk+quiet) for video,clunk,caught,quiet in started]
    for video,a,b,calm,names in [(v,a,b,b+.8,('start-clatter','after')) for v,a,b in spans]+[(1,a,b,c,('fast-ticks',)) for a,b,c in ticking]:
        first,last = min(a,calm-.3),max(b,calm+2)+.2
        m = channels(sol,video,first-.4,last+.4)
        at,turns = crankshaft(m,first,last,(calm,calm+2))
        for name,span in zip(names,[(a,b),(b+.3,last)]):
            for mic in m[:2]:
                found[name] += beats(mic,at,turns,span)
    mean = {name:np.mean(rows,0) for name,rows in found.items()}
    strongest = {name:round(float(BEATS[y.argmax()]),3) for name,y in mean.items()}
    for name,y in mean.items():
        print(name,'comes',strongest[name],'times per turn, at',y.max().round(1),{k:round(float(np.interp(v,BEATS,y)),1) for k,v in TURNS.items()})
    return dict(turns=TURNS,strongest=strongest,perTurn=BEATS.round(3).tolist(),curves={name:y.round(2).tolist() for name,y in mean.items()})
