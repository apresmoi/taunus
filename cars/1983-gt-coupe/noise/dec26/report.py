"""Private owner summary and checks. No internet or browser needed."""
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from day import OUT, WORK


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
    text=f"""# Taunus 2.3 · 26 December 2026

**Start with the top of the engine for the knock and the exhaust side for the hiss.** Only the knock gives a useful three-dimensional estimate.{sensitivity} Sound can travel through the metal before reaching the air, so even this does not identify a faulty part.

| Sound | What the microphones tell us | Radius in cm, 68% / 95% |
|---|---|---:|
| Regular knock | Near the valve cover and cylinder head, closer to centre than the 24 December estimate. Once every two turns. | {radii('steady-knock')} |
| Hissing tick | Battery side again. Strongest beside the exhaust. Loudness alone gives a broad area. | {radii('hiss-tick')} |
| Softer pulse before the knock | Louder on the driver’s side. May be part of the normal firing sound. | {radii('driver-pulse')} |
| Clunk before cranking | Battery side first, as on 24 December. Cannot separate the relay from the starter. | {radii('starter-clunk')} |
| Clicks after stopping | Usually louder on the driver’s side. The old rear-corner guess is uncertain. | {radii('stop-clicks')} |

The separate bright battery-side tick from 24 December did not repeat clearly enough to identify. The roar on rising revs has no stable location. A 630 Hz tone in one window and a falling whistle around 1,420 Hz after the last stop give no reliable direction.

**Running.** No sustained cold idle. A brief quieter stretch in the first video was near 940 rpm. Warm idle often ran at 840–900 rpm with a typical spread of 40–60 rpm, falling to about 770 near the end. No firing pulse was consistently more than 3 dB weaker. This cannot establish cylinder power.

| Video | Approx. seconds on starter, in order | Rpm meanwhile | Stops in video seconds |
|---|---|---|---|
{table}

**Starting.** After a pause of a few minutes the starter turns the engine at about 40 rpm, on 24 December as well. Right after a stop it manages 250 and more. That points to a weak battery or a bad connection.

D means that speed and vacuum fade over two or three seconds, so it died. S means that both are steady up to the last half second: the key was turned, or the spark cut out. ? means unclear. † marks a short attempt that did not keep running. Times estimate the gap to sustained firing or the end of cranking, uncertain by several tenths.

**Confidence.** Estimated clock uncertainty by video was {clocks} samples at one standard deviation. Pictures alone could miss a snap by more than 10 samples, so that limit is unverified. The last mic was screened behind the bumper and excluded. Owner marks used — {marks}. Differences over 5 cm — {flags}.

**Checks with the engine off and cold.** Look for soot or a loose joint where the exhaust meets the head. Check for loose covers and fittings. If the knock persists, ask a mechanic to check valve clearance before replacing parts.
"""
    (OUT/'report.md').write_text(text)
