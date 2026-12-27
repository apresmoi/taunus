"""How strong the ticks and the clatter are where they are made. The owner's finger snaps are the yardstick."""
import numpy as np
from scipy.ndimage import gaussian_filter1d

from day import RATE
from listen import channels
from sound import band
from starts import STARTED, sudden
from ticks import RUNS


def strength(sol,video,t,source):
    """Energy of 15 ms on the driver's ledge from the attack, less the sound before, taken back to 1 m from the source. In dB."""
    mic = channels(sol,video,t-.12,t+.12)[0]
    power = band(mic.samples.astype(float),1000,14000,RATE,6)**2
    smooth = gaussian_filter1d(power,24)
    c = round((t-mic.origin)*RATE)
    a = c-250+smooth[c-250:c+420].argmax()-96
    energy = power[a:a+720].sum()-720*np.median(smooth[a-2400:a-200])
    return 10*np.log10(max(energy,1e-12))+20*np.log10(np.linalg.norm(mic.position-source))


def measure(sol,noises):
    """The hard strikes after stopping and the first 2 s of the clatter, in dB above the middle finger snap."""
    spot = {n['id']:n['position']['bestPoint'] for n in noises if n['position']}
    snaps = [strength(sol,i,s['t'],s['xyz']) for i,v in enumerate(sol['videos'].values(),1) for s in v['snaps']]
    strikes = [strength(sol,video,rest+s,spot['stop-clicks']) for video,rest,strikes,*_ in RUNS for s in strikes]
    bursts = []
    for video,clunk,caught,quiet in STARTED:
        a = clunk+caught+.6
        bursts += [strength(sol,video,t,spot['start-clatter']) for t in sudden(channels(sol,video,a-.3,a+1.7),a,a+1.4,9)]
    found = {k:round(float(np.median(v)-np.median(snaps)),1) for k,v in {'stop-clicks':strikes,'start-clatter':bursts}.items()}
    print('against a finger snap, dB',found)
    return found
