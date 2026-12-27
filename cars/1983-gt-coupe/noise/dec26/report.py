"""Private owner summary and checks. No internet or browser needed."""
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from day import OUT, WORK
from starts import STARTED


def save(fig,name):
    fig.tight_layout()
    fig.savefig(OUT/name,dpi=140)
    plt.close(fig)


def plots(sol,result):
    fig,axes=plt.subplots(4,2,figsize=(11,8))
    for k,(stamp,v) in enumerate(sol['videos'].items()):
        snaps=v['snaps']
        for ax,key in zip(axes[k],['residual','heldOut']):
            for j,label in enumerate(['R','fixed','moving']):
                pts=[(s['t'],s[key][j]) for s in snaps if s['use'][j] and s[key] is not None]
                ax.scatter(*zip(*pts),s=12,label=label)
            ax.axhspan(-10,10,color='seagreen',alpha=.09)
            ax.axhline(0,color='.5',lw=.6)
            ax.set_ylabel(stamp+'  ·  samples')
    axes[0,0].set_title('Fit relative to L · accepted observations')
    axes[0,1].set_title('Five folds · picture alone predicts each omitted snap')
    axes[0,0].legend(ncol=3,fontsize=8)
    for ax in axes[-1]:
        ax.set_xlabel('Phone seconds')
    save(fig,'clocks.png')
    fig,axes=plt.subplots(4,1,figsize=(11,7))
    for k,(stamp,v) in enumerate(sol['videos'].items()):
        ax=axes[k]
        for r in result['runs']:
            if r['video']==k+1:
                e=r['engine']
                ax.plot(e['fromSeconds']+np.arange(len(e['rpm']))*.1,e['rpm'],lw=.9,color='#185777')
        for ep in result['episodes']:
            if ep['video']==k+1:
                ax.axvspan(ep['clunk'],ep['clunk']+ep['starterSeconds'],color='orange',alpha=.5)
                ax.axvline(ep['stop'],color='firebrick',lw=.8)
        ax.set_ylabel(stamp+' · rpm')
        ax.grid(alpha=.2)
        ax.set_ylim(0,2800)
    axes[0].set_title('Speed in analysed windows · orange cranking estimate · red stop')
    axes[-1].set_xlabel('Phone seconds')
    save(fig,'speed.png')
    fig,axes=plt.subplots(3,1,figsize=(9,7),sharex=True)
    for key,ax in zip(['3-257','4-119.5','4-278'],axes):
        p=np.load(WORK/f'fold-{key}.npz')['profile']
        for ch,band,label in [(0,1,'Fixed 0.9–2.8 kHz'),(1,1,'Moving 0.9–2.8 kHz'),
                              (0,4,'Fixed 10–18.5 kHz'),(1,4,'Moving 10–18.5 kHz')]:
            y=p[ch,band]
            ax.plot(np.arange(144)*5,y-np.median(y),label=label)
        ax.set_title(next(r['place'] for r in result['runs'] if r['id']==key)+' · '+key)
        ax.set_ylabel('dB above median')
        ax.grid(alpha=.2)
        ax.set_xticks(np.arange(0,721,60))
    axes[0].legend(fontsize=8,ncol=2)
    axes[-1].set_xlabel('Degrees from the acoustic rise · 720° per cycle')
    save(fig,'cycle.png')


def render(sol,result):
    plots(sol,result)
    report(sol,result)


def report(sol,result):
    noises={n['id']:n for n in result['noises']}
    def radii(key):
        p=noises[key]['position']
        if p is None:
            return '—'
        return f"{p['radius68Cm']:.0f} / {p['radius95Cm']:.0f}"
    marks=', '.join(sol['ownerUsed']) or 'none yet'
    flags=', '.join(k for k,p in sol['places'].items() if p['checkOwner']) or 'none'
    clocks=', '.join(f"{np.max(v['clockSdAtEnds']):.1f}" for v in sol['videos'].values())
    changes=noises['steady-knock'].get('withoutStand',{})
    shift=max((r['changeCm'] for r in changes.values()),default=None)
    sensitivity=f' Leaving out one mic position moved the best spot by up to {shift:.0f} cm.' if shift else ''
    rows=[]
    for i,stamp in enumerate(sol['videos'],1):
        parts=[e for e in result['episodes'] if e['video']==i]
        durations=', '.join(f"{e['starterSeconds']:.1f}"+('†' if not e['sustained'] else '') for e in parts)
        stops=', '.join(f"{e['stop']:g}"+{'likely died':' D','at once':' S',
                                      'unclear':' ?','did not sustain':'†'}[e['stopReading']] for e in parts)
        turning=', '.join(f"{e['starterRpm']}" for e in parts)
        rows.append(f'| {stamp} | {durations} | {turning} | {stops} |')
    table='\n'.join(rows)
    spark,ticks=result['spark'],result['ticks']
    kinds={(e['video'],round(e['stop'])):e['stopReading'] for e in result['episodes']}
    turns={'at once':[],'other':[]}
    for row in spark['lastTurns']:
        kind=next(k for (v,t),k in kinds.items() if v==row['video'] and abs(t-row['rest'])<1.5)
        turns['at once' if kind=='at once' else 'other'].append(len(row['clicks']))
    heard=lambda some: f"{sum(n>0 for n in some)} of {len(some)}"
    beat,strong,away,off=result['beat'],result['strength'],noises['start-clatter']['awayCm'],noises['starter-clunk']['offCm']
    def fits(key):
        best=sorted(noises[key]['fitsBest'].items(),key=lambda kv:-kv[1])
        return ', '.join(f'{name} {n}' for name,n in best if n>=3)
    lasts=[quiet-caught for _,_,caught,quiet in STARTED]
    single,idle=(np.array(spark['clickEnergyDb'][k]) for k in ('single','idle'))
    text=f"""# Taunus 2.3 · 26 December 2026

**Start with the top of the engine for the knock and the exhaust side for the hiss.** Four sounds have a place to within 15 to 20 cm: the knock, the clunk, the clatter and the ticks.{sensitivity} The others are only on one side or the other. Sound can travel through the metal before reaching the air, and in that distance there are always several parts. So the map alone never names the faulty one.

| Sound | What the microphones tell us | Radius in cm, 68% / 95% |
|---|---|---:|
| Regular knock | Near the valve cover and cylinder head, closer to centre than the 24 December estimate. Once every two turns. | {radii('steady-knock')} |
| Hissing tick | Battery side again. Strongest beside the exhaust. Loudness alone gives a broad area. | {radii('hiss-tick')} |
| Softer pulse before the knock | Louder on the driver’s side. May be part of the normal firing sound. | {radii('driver-pulse')} |
| Clunk before cranking | At the starter, as it should be. | {radii('starter-clunk')} |
| Ticks after stopping | At the back of the carburettor’s base. | {radii('stop-clicks')} |
| Clatter after starting | At the starter, low on the battery side at the back of the engine. | {radii('start-clatter')} |
| Fast ticking at 1,200 to 1,600 rpm | On the driver’s side, anywhere from the air filter to the front panel. | {radii('fast-ticks')} |

The separate bright battery-side tick from 24 December did not repeat clearly enough to identify. The roar on rising revs has no stable location. A 630 Hz tone in one window and a falling whistle around 1,420 Hz after the last stop give no reliable direction.

**Running.** No sustained cold idle. A brief quieter stretch in the first video was near 940 rpm. Warm idle often ran at 840–900 rpm with a typical spread of 40–60 rpm, falling to about 770 near the end. No firing pulse was consistently more than 3 dB weaker. This cannot establish cylinder power.

| Video | Approx. seconds on starter, in order | Rpm meanwhile | Stops in video seconds |
|---|---|---|---|
{table}

**Starting.** After a pause of a few minutes the starter turns the engine at about 40 rpm, on 24 December as well. Right after a stop it manages 250 and more. That points to a weak battery or a bad connection.

D means that speed and vacuum fade over two or three seconds, so it died. S means that both are steady up to the last half second: the key was turned, or the spark cut out. ? means unclear. † marks a short attempt that did not keep running. Times estimate the gap to sustained firing or the end of cranking, uncertain by several tenths.

**Against the spark.** The ignition can be heard: a click above 16 kHz on the driver’s side, four times per cycle. At idle it only shows in the average, with the energy of the single clicks heard when the engine stops, band by band within {abs(single-idle).max():.0f} dB. The hiss starts {spark['hissAfterMs']:.0f} ms after a spark and is gone when that cylinder’s exhaust valve opens. An exhaust joint would start to blow about 25 ms after the spark. So burnt gas escapes from one cylinder while it burns: a spark plug that doesn’t seal, or the head gasket. The knock starts {spark['knockAfterMs']:.0f} ms after the spark of the cylinder one turn away from that one, near the top of the stroke. That fits a piston or its pin there, or a collapsed adjuster of the hissing cylinder, whose valves change over at that moment.

The clicks go on into the last turns in {heard(turns['other'])} stops where the engine died or the reading was unclear, so the ignition did not stop it. They are heard in {heard(turns['at once'])} of the stops that came at once, where the ignition was off.

**The ticks after stopping.** After {ticks['runs']} of 13 stops the same run was heard, {ticks['afterRest'][0]:.1f} to {ticks['afterRest'][1]:.1f} s after the crank had come to rest: two strikes {ticks['betweenStrikesMs'][0]} to {ticks['betweenStrikesMs'][1]} ms apart, then ticks with gaps of {', '.join(map(str,ticks['bouncesMs']))} ms. That is a small part bouncing on a stop, the same one each time. In a hundred recalculations, with the stops drawn again and the clocks and microphones moved by their errors, this part fitted best: {fits('stop-clicks')}. The brake pump, the servo and the starter hardly ever did. Before three quick restarts in the last video there was one hard tick from the same corner of the engine.

**After a start.** Hard bursts begin with the starter and go on for {min(lasts):.0f} to {max(lasts):.0f} s after the engine has caught. Then they stop at once and never come back, not even when the engine is revved. They come once per turn of the engine, measured {beat['strongest']['start-clatter']:g} times. The compressor’s pulley turns {beat['turns']['compressor']:.2f} times and the steering pump’s {beat['turns']['steering pump']:.2f} times meanwhile, and nothing stands out there. The best place on the car is the starter. The compressor is {away['compressor']} cm from it, the heater fan {away['heater fan']}, the brake servo {away['brake servo']} and the steering pump {away['steering pump']} cm. In a hundred recalculations this part fitted best: {fits('start-clatter')}. So the place alone leaves the neighbours in. The moment and the beat single out the starter: its gear most likely keeps touching the toothed ring of the flywheel until it is drawn back. At their source the bursts are {strong['start-clatter']:.0f} dB stronger than the owner’s finger snaps, and the hard ticks after stopping {-strong['stop-clicks']:.0f} dB weaker. In the first two videos there is also a fast ticking on the driver’s side, {beat['strongest']['fast-ticks']:g} times per turn, between 1,200 and 1,600 rpm. The steering pump is near but can’t make that beat. The vacuum gauge lay on the lid of the air filter there. It is absent with the filter off and was absent on 24 December.

**How exact the map is.** The clunk is the starter’s gear jumping forward, so its place is known. Two of three recalculations put it within {off[0]} cm of the middle of the starter, and 95 of 100 within {off[1]} cm.

**Confidence.** Estimated clock uncertainty by video was {clocks} samples at one standard deviation. Pictures alone could miss a snap by more than 10 samples, so that limit is unverified. The last mic was screened behind the bumper and excluded. Owner marks used — {marks}. Differences over 5 cm — {flags}.

**Checks with the engine off and cold.** Try all four spark plugs with the spanner and look for black traces at their cones. Then cut out one cylinder at a time, with its lead on a spare plug that touches the engine: the hiss goes with its own cylinder, and so does the knock if it is a piston.
"""
    (OUT/'report.md').write_text(text)
