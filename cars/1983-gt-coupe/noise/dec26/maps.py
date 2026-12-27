"""Measure six pairs, retain at most a tree per event and combine on car surfaces."""
import json
from itertools import combinations
import numpy as np

from day import RATE, WORK, FILES
import events
import runs
from car import Car
from listen import SPANS, channels, STANDS, stand, quiet, STARTS
import starts
import ticks

PAIRS=list(combinations(range(4),2))
LABELS=['F','M','L','R']
SUSPECTS={'compressor':'accessories/ac-compressor','pump':'front/steering-pump','fan':'systems/heater-blower-motor',
          'servo':'systems/brake-servo'}
# Search all local peaks, plus the weak December events in fixed windows.
WINDOWS=[(30,(5600,18500)),(220,(1000,5400)),(385,(1200,5100)),(505,(3000,6700))]


def measure(m,times,band,kind,speed):
    pairs=[]
    for a,b in PAIRS:
        bounds=band if b<2 else (band[0],min(band[1],10500))
        width=.022 if kind=='idle' else .036
        y=events.measure([m[a],m[b]],times,bounds,kind,speed,width,kind=='idle')
        y['pair']=LABELS[a]+LABELS[b]
        pairs.append(y)
    return pairs


def analyse(sol):
    results=[]
    for i,a,b,c in SPANS:
        key=f'{i}-{a}'
        data=np.load(WORK/f'fold-{key}.npz')
        ts,profile,fast=data['ts'],data['profile'],data['fast']
        info=json.loads(str(data['info']))
        m=channels(sol,i,a-.5,b+.5)
        rows=[]
        if len(ts):
            rel=profile[:,1:]-np.median(profile[:,1:],axis=2,keepdims=True)
            for angle,band in WINDOWS:
                k=angle//5
                peak=np.arange(k-4,k+5)
                curve=events.gaussian_filter1d(rel,1,axis=2).max((0,1))
                peak=peak[curve[peak].argmax()]
                strength=curve[peak]
                pairs=measure(m,ts[:,peak],band,'idle',sol['speed'])
                rows.append(dict(pairs[0],pairs=pairs,angle=int(5*peak),target=angle,
                                 riseDb=round(float(strength),1),signature=rel[0,:,peak].round(2).tolist(),
                                 riseByMic=rel[:,:,peak].max(1).round(2).tolist(),
                                 times=ts[:,peak].round(5).tolist()))
            for tone in events.tones(m[:2],ts,info['idleRpm']):
                tone['times']=ts[np.linspace(0,len(ts)-1,min(len(ts),60),dtype=int),0].round(4).tolist()
                rows.append(tone)
        rpm=np.array(info['rpm'])
        # Rising revs only. An overtone switch is too fast for the engine.
        change=np.gradient(events.gaussian_filter1d(rpm.astype(float),2))/.1
        fast=info['fromSeconds']+np.flatnonzero((rpm>1300)&(change>230)&(change<2600))*.1
        fast=fast[quiet(i,fast)]
        if len(fast)>6:
            pairs=measure(m,fast,(3000,13000),'fast',sol['speed'])
            rows.append(dict(pairs[0],pairs=pairs,times=fast.round(3).tolist()))
        # Retain the boundaries even when a sweep lacked clean delays.
        info['risingRevSeconds']=fast.round(3).tolist()
        pos=STANDS[stand(i,a)]
        info.update(start=a,stop=b)
        results.append(dict(id=key,video=i,place=pos,speed=sol['speed'],engine=info,
                            fixed=m[0].position.tolist(),moving=m[1].position.tolist(),
                            phone=[q.position.tolist() for q in m[2:]],belt_off=None,events=rows,
                            notes='filter fitted' if i<3 else 'filter removed'))
        print(key,flush=True)
    (WORK/'events.json').write_text(json.dumps(results,allow_nan=False))
    return results



def middle(values):
    return float(np.median(values))


def lag_table(group,by_id):
    """Pool repetitions before fitting. All delays here are relative to fixed."""
    table={}
    for e in group:
        r=by_id[e['run']]
        for k,lag in enumerate(e.get('direct',[])):
            if lag is None or (k==0 and r['place']=='bumper'):
                continue
            pos=([r['moving']]+r['phone'])[k]
            name=r['place'] if k==0 else LABELS[k+1]+('b' if r['video']==4 and e.get('time',r['engine']['start'])>160 else 'a')
            table.setdefault(name,[]).append((lag,pos))
    out={}
    for name,vals in table.items():
        lags,pos=zip(*vals)
        med=middle(lags)
        mad=middle(abs(np.array(lags)-med))
        phone=name[0] in 'LR'
        if (len(lags)<2 and group[0]['kind']!='idle') or mad>32:
            continue
        out[name]=dict(samples=med,count=len(lags),mad=mad,position=np.median(pos,0).tolist(),
                       sigma=float(np.hypot(19 if phone else 14,mad*1.48)))
    return out


def surface_score(pts,table,levels,by_id,base):
    """Log likelihood before weighting by area, on either the full car or the visible scan."""
    fixed=np.linalg.norm(pts-base['fixed'],axis=1)
    speed=base['speed']
    # Allow the fixed arrival to be late, or all picks to share a small error.
    bias=np.array([-14,-7,0,7,14,30])[:,None]
    score=np.zeros((len(bias),len(fixed)))
    for name,d in table.items():
        pred=(np.linalg.norm(pts-d['position'],axis=1)-fixed)*RATE/speed
        sigma=np.hypot(d['sigma'],{'exhaust':17,'corner':11}.get(name,5))
        gap=d['samples']-pred+bias
        term=.8*np.exp(-.5*(gap/sigma)**2)+.15*sigma/60*np.exp(-.5*((gap-18)/60)**2)+.05*sigma/150
        score+=np.log(term)*(.55 if name[0] in 'LR' else 1)
    for key,value in levels.items():
        mic=next(r['moving'] for r in by_id.values() if r['place']==key)
        other=np.linalg.norm(pts-mic,axis=1)
        gap=value-20*np.log10((fixed+.05)/(other+.05))
        score-=np.log1p((gap/6)**2)
    return np.logaddexp.reduce(score+np.log([.07,.2,.36,.2,.1,.07])[:,None],axis=0)


def region(car,group,by_id):
    table=lag_table(group,by_id)
    pts=car.points
    levels={}
    for e in group:
        r=by_id[e['run']]
        if 'ratio' in e and r['place']!='bumper':
            levels.setdefault(r['place'],[]).append(e['ratio'])
    if not table and not levels:
        return dict(baselines=0,position=None,parts=[],warning='No repeatable timing or isolated level difference')
    score=surface_score(pts,table,{k:middle(v) for k,v in levels.items()},by_id,by_id[group[0]['run']])
    return dict(baselines=len(table),delays=table,levelDifferencesDb={k:round(middle(v),2) for k,v in levels.items()},
                warning=('Broad timing estimate. Reflections can shift it.' if table else 'Loudness only. No reliable delays.'),
                **spread_over(car,score))


def spread_over(car,score):
    """The best point, how far the likely ones lie from it, and the share of each part."""
    pts=car.points
    best=score.argmax()
    mass=car.area*np.exp(score-score[best])
    mass/=mass.sum()
    point=pts[best]
    centre=mass@pts
    dist=np.linalg.norm(pts-point,axis=1)
    order=dist.argsort()
    lo,hi=100*np.interp([.68,.95],np.cumsum(mass[order]),dist[order])
    parts=np.bincount(car.part,weights=mass,minlength=len(car.names))
    return dict(position=dict(bestPoint=point.round(3).tolist(),bestNode=car.names[car.part[best]][0],centre=centre.round(3).tolist(),
                              spreadCm=(100*np.sqrt(mass@(pts-centre)**2)).round(1).tolist(),
                              radius68Cm=round(lo,1),radius95Cm=round(hi,1)),
                parts=[dict(node=car.names[k][0],name=car.names[k][1],share=round(float(parts[k]),7))
                       for k in np.argsort(-parts) if parts[k]>5e-8])


def away(car,point):
    """From a point to the nearest spot of the parts that the owner suspects."""
    names=[name for name,_ in car.names]
    return {key:round(100*float(np.linalg.norm(car.points[car.part==names.index(node)]-point,axis=1).min())) for key,node in SUSPECTS.items()}


def single_events(sol,results):
    from waves import transient
    for i,ts in enumerate(STARTS,1):
        for t in ts:
            m=channels(sol,i,t-.3,t+.3)
            gaps,db=transient(m,t)
            r=min((r for r in results if r['video']==i),key=lambda r:abs(r['engine']['start']-t))
            assert r['place']==STANDS[stand(i,t)]
            direct=[]
            errors=[]
            for p,g in zip(m[1:],gaps.T):
                g=g[np.isfinite(g)]
                med=middle(g) if len(g) else 0
                error=middle(abs(g-med)) if len(g) else 999
                reach=RATE/sol['speed']*np.linalg.norm(m[0].position-p.position)
                direct.append(med if len(g)>=8 and error<=30 and abs(med)<reach+10 else None)
                errors.append(error if len(g) else None)
            if direct[1] is not None and direct[2] is not None and abs(direct[2]-direct[1])>30:
                direct[1:]=[None,None]
            if r['place']=='bumper':
                direct[0]=None
            e=dict(kind='start',time=t,relativeTime=0,db=db[:2].round(2).tolist(),
                   bandHz=[800,20000],count=1,delay=direct[0],error=errors[0],direct=direct,
                   pickMad=errors,signature=db.round(2).tolist())
            if direct[0] is not None:
                e['ratio']=float(db[1]-db[0])
            r['events'].append(e)


def idle(e,r,waves):
    target=e['target']
    wave=waves.get(r['id'],{}).get(str(375 if target==385 else target))
    e.update(direct=[None]*3,delay=None,error=None)
    if wave:
        e['wave']=wave
    if target==385 and wave and min(wave['likeness']['fixed'],wave['likeness']['R'])>.45:
        for k,key in enumerate(['moving','L','R']):
            if key=='moving' and r['place']=='bumper':
                continue
            delays=[]
            for picks in [wave['first'],wave['second']]:
                if key in picks and 'fixed' in picks:
                    delays.append(picks[key][0]-picks['fixed'][0])
            if len(delays)==2 and np.ptp(delays)<=25:
                e['direct'][k]=middle(delays)
        e.update(delay=e['direct'][0],error=14)
    if target in (30,220) and r['video']!=1:
        # Subtract background power at the same stand. Cap the correction
        # for a rise below 1 dB, where other events set the noise floor.
        profile=np.load(WORK/f"fold-{r['id']}.npz")['profile']
        y=profile[:,4 if target==30 else 1]
        k=target//5
        peak=y[:,k-3:k+4].max(1)
        rise=peak-np.median(y,axis=1)
        excess=peak+events.db(1-10**(-np.maximum(rise,1)/10))
        e['bandRiseDb']=rise.round(2).tolist()
        e['ratio']=round(float(excess[1]-excess[0]),2)


def combine(sol,results,waves):
    single_events(sol,results)
    by_id={r['id']:r for r in results}
    groups={}
    for r in results:
        for e in r['events']:
            kind=e['kind']
            if kind=='idle':
                idle(e,r,waves)
                name={30:'hiss-tick',220:'driver-pulse',385:'steady-knock',505:'left-tick'}[e['target']]
                e['detected']=e['riseDb']>=2.5
            elif kind=='tone':
                continue
            elif kind=='fast':
                name='throttle-roar'
                e.update(delay=None,error=None)
            else:
                name='starter-clunk'
            groups.setdefault(name,[]).append(dict(e,run=r['id']))
    # A descending whistle on all four channels after the final shutdown.
    m=channels(sol,4,401,403)
    y=np.array([p.cut(401.3,402.3) for p in m])
    power=abs(np.fft.rfft(y.reshape(4,10,4800)*np.hanning(4800)))/1200
    k=power[:,:,139:149].argmax(2)+139
    tone=dict(run='4-372.2',kind='tone',frequencyHz=int(np.median(k)*10),
              frequenciesHz=(k*10).tolist(),time=401.3,end=402.3,engineOff=True,
              db=(20*np.log10(np.median(power[:2,:,139:149].max(2),axis=1))).round(2).tolist(),
              delay=None,error=None,count=10)
    groups['after-stop-whistle']=[tone]
    for g in runs.match([dict(r,events=[e for e in r['events'] if e['kind']=='tone']) for r in results]):
        groups[f"tone-{g[0]['frequencyHz']}Hz"]=g
    car=Car()
    # Recurring sources must be present in both configurations.
    present=np.array(['/air-filter-' not in name for name,_ in car.names])[car.part]
    car.points,car.area,car.part=car.points[present],car.area[present],car.part[present]
    noises=[dict(id=name,events=g,**region(car,g,by_id)) for name,g in groups.items()]
    heard=ticks.heard(sol)
    noises.append(dict(id='stop-clicks',events=[dict(kind='stop',run='3-176')],arrivals=heard,
                       **spread_over(car,ticks.score(car.points,heard,sol['speed']))))
    found=starts.clatter(sol,car.points)
    noises.append(dict(id='start-clatter',events=[dict(kind='burst',run='3-230.6')],**found,
                       **spread_over(car,starts.density(car.points,found['draws']))))
    noises[-1]['awayCm']=away(car,noises[-1]['position']['bestPoint'])
    table=starts.ticking(sol)
    score=surface_score(car.points,table,{},by_id,by_id['1-82.5'])
    noises.append(dict(id='fast-ticks',events=[dict(kind='burst',run='1-82.5')],delays=table,levelDifferencesDb={},**spread_over(car,score)))
    for n in noises:
        if n['id']=='steady-knock' and n['position']:
            # Test whether a single move chose the spot. Omit the phone
            # data recorded during the same interval as the omitted stand.
            full=np.array(n['position']['bestPoint'])
            checks={}
            for place in STANDS[1:]:
                subset=[e for e in n['events'] if by_id[e['run']]['place']!=place]
                point=region(car,subset,by_id)['position']
                if point:
                    checks[place]=dict(bestPoint=point['bestPoint'],
                                       changeCm=round(100*np.linalg.norm(full-point['bestPoint']),1))
            n['withoutStand']=checks
        print(n['id'],n['position'],{k:v['samples'] for k,v in n.get('delays',{}).items()})
    good=[r for r in results if 'firings' in r['engine']]
    for r in results:
        r['clock']=sol['videos'][list(FILES)[r['video']-1]]['clocks']
    return dict(runs=[{k:v for k,v in r.items() if k!='events'} for r in sorted(results,key=lambda r:(r['video'],r['engine']['start']))],
                noises=noises,balance=runs.balance(good),firingOrder=[1,3,4,2],belts=[],rejected=[],
                notes=['Phone audio seconds. Angles begin at the high band rise on the battery side.',
                       'Secondary pair peaks are diagnostics. Only pooled direct delays and levelDifferencesDb enter the map.',
                       'Positions are conditional on the car surfaces. The bumper is screened and excluded.'])
