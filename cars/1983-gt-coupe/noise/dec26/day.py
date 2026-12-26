"""26 December. All times are seconds on the decoded phone track.

The others import this before anything of tools/noise, which it puts on the path.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

tools = Path(__file__).resolve().parents[4] / "tools"
sys.path.extend([str(tools / "noise"), str(tools)])
from places import AUDIO, RESULTS  # noqa: E402
from sound import Mic, to_shared_clock  # noqa: E402

OUT = RESULTS / 'noise-runs/20261226'
FIRST = OUT / 'first-look'
WORK = OUT / 'work'
RAW = AUDIO / '2026-12-26'
RATE = 48000
FILES = json.loads((FIRST / 'align.json').read_text())
NAMES = ['L','R','fixed','moving']


def files(i):
    stamp = list(FILES)[i-1]
    rows = FILES[stamp]
    phone = WORK / f'ph{i}.wav'
    if not phone.exists():
        WORK.mkdir(exist_ok=True)
        subprocess.run(['ffmpeg','-v','error','-i',RAW / f'phone/20261226_{stamp}.mp4',
                        '-vn','-c:a','pcm_f32le',phone],check=True)
    return phone, [(RAW / (r['file']+'.WAV'), r) for r in rows.values()]


def attack(z):
    # The sliding fingers can make a faint precursor hundreds of samples early.
    # Find the sharp step into the main snap, then trace its first wave back.
    e = np.r_[0.,np.cumsum(z*z)]
    k = np.arange(4230,5340)
    power = (e[k+24]-e[k])/24
    before = (e[k]-e[k-48])/48
    floor = max(np.mean(z[500:4100]**2),power.max()*.001)
    j = k[np.argmax(power**1.55/(before+floor))]
    local = abs(z[j-6:j+30])
    return j-6+np.argmax(local>local.max()*.23), power.max()/floor


def pick(i, times):
    """Pick near the shared jump, retaining sub-sample rounding of the rough clock."""
    phone, dji = files(i)
    for t in times:
        a = round((t-.1)*RATE)
        x = list(sf.read(phone,start=a,frames=6000)[0].T)
        shift = [0.,0.]
        for path, r in dji:
            pos = (a-RATE*r['start'])/(1+r['drift'])
            x.append(sf.read(path,start=round(pos),frames=6000)[0])
            shift.append(round(pos)-pos)
        y = signal.sosfilt(signal.butter(2,1800,'highpass',fs=RATE,output='sos'),x)
        hits = [attack(z) for z in y]
        at = np.array([np.nan if p is None else p for p,s in hits])+shift
        yield t, at-at[0], np.round(20*np.log10(np.std(y[:,4320:5360],axis=1)+1e-12)).astype(int)


def candidates(i):
    bounds = [[(23,33)],[(11,22),(73,78)],[(8,16.5)],
              [(8,15),(87,89),(167,173),(252,254),(283,291),(335,341)]][i-1]
    lines = (FIRST/'snaps2.txt').read_text().split('==')[i].splitlines()[1:]
    return [float(l.split()[0]) for l in lines if l and any(a<float(l.split()[0])<b for a,b in bounds)]


if __name__=='__main__':
    for i in range(1,5):
        print(i)
        for t,d,l in pick(i,candidates(i)):
            print(t, *np.rint(d[1:]),'   ',*l)
