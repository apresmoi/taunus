"""Check the snap clocks on the independent pattern of engine echoes."""
import numpy as np
import soundfile as sf
from day import FILES, RATE, WORK, files

WINDOWS = [[(48,78),(82,141),(146,176)],[(90,120),(120,161)],
           [(41,94),(95,160),(180,220),(260,323),(325,364)],
           [(35,77),(90,145),(175,233),(247,270),(280,305),(314,390)]]


def tracks(i):
    """One partially whitened correlation per second. The two DJI files stay on rough time."""
    path,dji=files(i)
    p=sf.SoundFile(path)
    raw=[sf.SoundFile(f) for f,r in dji]
    rows=[]
    for t in range(int(p.frames/RATE)-1):
        channels=list(p.read(RATE,dtype='float32').T)
        for f,(_,r) in zip(raw,dji):
            pos=round(((t-r['start'])-.5*r['drift'])*RATE/(1+r['drift']))
            if 0<pos<f.frames-RATE:
                f.seek(pos)
                channels.append(f.read(RATE,dtype='float32'))
            else:
                channels.append(np.zeros(RATE))
        s=np.fft.rfft(np.array(channels).reshape(4,24,2000)*np.hanning(2000),2048)
        s/=np.maximum(abs(s),.0001)**.85
        s[:,:,:35]=s[:,:,600:]=0
        c=(s[[1,2,3,3]]*s[[0,0,0,2]].conj()).mean(1)
        rows.append(np.fft.irfft(c)[:,np.arange(-350,350)])
    p.close()
    for f in raw:
        f.close()
    return np.asarray(rows)


def compare(sol):
    rows=[]
    for i,(stamp,rough) in enumerate(FILES.items()):
        clocks=sol['videos'][stamp]['clocks']
        path=WORK/f'track{i+1}.npy'
        if not path.exists():
            np.save(path,tracks(i+1))
        x=np.load(path)[:,1:]
        t=np.arange(len(x))+.5
        delta=[]
        for key,r in rough.items():
            k=clocks[key]
            delta.append(((t-r['start'])/(1+r['drift'])*(1+k['drift'])+k['start']-t)*RATE)
        a,b=delta
        phase=np.stack([a,b,b-a],1)[:,:,None]*np.fft.rfftfreq(700)
        z=np.fft.irfft(np.fft.rfft(x)*np.exp(-2j*np.pi*phase))
        for l,h in WINDOWS[i]:
            y=z[l:h]
            r=(y/(np.std(y,axis=2)[:,:,None]+1e-9)).mean(0)
            rows.append((i+1,l,h,r))
    for v,l,h,r in rows:
        shifts=[]
        # Match to early v3 only for comparable poses. After the tilt in
        # v4 use its first full interval and only the stationary channel.
        ref=rows[12][3] if v==4 and l>=175 else rows[5][3]
        for j,(y,f) in enumerate(zip(r,ref)):
            if v==4 and l>=90 and j>0:
                continue
            corr=np.fft.irfft(np.fft.rfft(y)*np.fft.rfft(f).conj())/np.linalg.norm(y)/np.linalg.norm(f)
            k=int(np.argmax(corr[np.arange(-38,39)]))-38
            shifts.append([k,round(float(corr[k]),3)])
        sol['videos'][list(FILES)[v-1]].setdefault('engineCheck',[]).append(dict(span=[l,h],shifts=shifts))
