"""Rebuild the private 26 December analysis: tools/heavy --light python cars/1983-gt-coupe/noise/dec26/run.py"""
import json

import beat
import strength
from day import OUT, WORK, FILES
from listen import STARTS, STOPS, fold
from snaps import solve
from check import compare
from maps import analyse, combine
from waves import stack
from spark import measure
from starts import STARTED, TICKING
from ticks import rhythm

# From the fixed-mic spectrogram: first clunk to sustained acceleration,
# or to the end of cranking for short attempts. Ambiguity about 0.3 s.
CRANK=[[3.2,1.6,1.6,1.9],[2.6],[2.0,1.4,1.6],[1.2,.6,1.5,1.1,1.1,.4,1.5,1.5,2.1]]
# Rpm meanwhile, from the time between two pistons passing the top. The gauge pulses at the same rate.
# It falls within some of the attempts. Above 250 a few cylinders fire already.
TURNS=[[41,400,370,375],[38],[41,375,370],[250,260,400,360,400,235,400,300,50]]
# Speed and vacuum that fade over two or three seconds favour dying. When both are steady up to the last
# half second, the spark has gone at once: somebody turned the key, or it cut out.
STOP_TYPE=[['likely died']*4,['likely died'],['likely died','unclear','likely died'],
           ['did not sustain','at once','did not sustain','at once','did not sustain','at once',
            'at once','did not sustain','at once']]


def episodes():
    for i,stamp in enumerate(FILES):
        for a,b,d,rpm,why in zip(STARTS[i],STOPS[i],CRANK[i],TURNS[i],STOP_TYPE[i],strict=True):
            yield dict(video=i+1,stamp=stamp,clunk=a,starterSeconds=d,starterRpm=rpm,
                       sustained=why!='did not sustain',stop=b,stopReading=why)


def finish(sol,result):
    from report import render
    result['episodes']=list(episodes())
    result['spark']=measure(sol)
    result['ticks']=rhythm()
    result['beat']=beat.measure(sol,STARTED,TICKING)
    result['strength']=strength.measure(sol,result['noises'])
    (OUT/'noise.json').write_text(json.dumps(result,indent=1,allow_nan=False)+'\n')
    render(sol,result)


def main():
    sol=solve()
    compare(sol)
    (OUT/'places.json').write_text(json.dumps(sol,indent=1,allow_nan=False)+'\n')
    fold(sol)
    results=analyse(sol)
    stack(sol)
    finish(sol,combine(sol,results,json.loads((WORK/'waves.json').read_text())))


if __name__=='__main__':
    main()
