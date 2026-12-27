"""How surely the next recording names the part if every suspect is snapped at first, as ../PLAN.md says.

The snaps give the delays of every part as they really are. So the errors of the clocks, the places and the way round the parts drop
out, and only those of the noise itself stay: 8 samples for the clatter and 4.5 for the ticks, as on 26 December.
"""
import json

import numpy as np

from day import OUT, RATE
from car import Car
from maps import PARTS
from paths import look, walls, ways

NOISES = {'clatter':(8,['starter','exhaust flange','compressor','heater fan']),
          'ticks':(4.5,['linkage','accelerator cable','choke','ventilation valve','dipstick','distributor','brake servo','brake pump','steering pump'])}
GROUND = [0,.03,1.35]       # in the middle between the front wheels


def named(sets,true,error):
    """How often the noise of one part comes closest to that part's own snap."""
    rng = np.random.default_rng(2)
    miss = 0
    for far in sets:                                    # microphones by parts, in samples
        off = rng.normal(0,error,(4000,len(far)))
        gap = (far[:,true]+off)[:,:,None]-far
        miss = miss+((gap-gap.mean(1,keepdims=True))**2).sum(1)
    return np.mean(miss.argmin(1)==true)


def main():
    sol = json.loads((OUT/'places.json').read_text())
    car = Car()
    names = [name for name,_ in car.names]
    nodes = {**PARTS,'exhaust flange':['systems/exhaust-front-flange']}
    suspects = [part for _,parts in NOISES.values() for part in parts]
    points = [car.points[np.isin(car.part,[names.index(node) for node in nodes[part]])] for part in suspects]
    solid = walls(False)

    def heard(mic):
        way = ways(solid,np.array(mic))
        return [np.median([d for d in look(way,some) if np.isfinite(d)])*RATE/sol['speed'] for some in points]

    phone = [heard(mic) for mic in sol['phone']['v4a']]
    ledge,battery,ground = (heard(mic) for mic in (sol['places']['fixed']['capsule'],sol['places']['battery']['capsule'],GROUND))
    first,second = (np.array([ledge,other,*phone]) for other in (ground,battery))
    for title,sets in {'other mic on the ground':[first],'other mic on the battery ledge':[second],'one after the other':[first,second]}.items():
        print(title,{noise:{part:round(100*named(sets,suspects.index(part),error)) for part in parts} for noise,(error,parts) in NOISES.items()})


if __name__=='__main__':
    main()
