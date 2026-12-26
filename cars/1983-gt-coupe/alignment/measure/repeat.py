"""Repeats the measurements in cars/1983-gt-coupe/alignment/measured.json from the original photos.

Usage: python cars/1983-gt-coupe/alignment/measure/repeat.py          five sets of cameras, about six minutes
       python cars/1983-gt-coupe/alignment/measure/repeat.py quick    only the one from all photos, a minute and a half

Prints every value beside the one in the file; a star marks those that differ by more than the error. Spread: how much a value moves between the
sets, four of which leave out a group of photos. Five values were read by eye: the pictures for that go into a folder whose name it prints, with
all numbers behind the other values. Changes nothing in the project.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SETS = ['all', 'without-right', 'without-rear-above', 'without-front', 'without-left']
EYE = {'bumper-front-height': 'ends.jpg', 'bumper-rear-height': 'ends.jpg', 'headlamp-height': 'ends.jpg', 'boot-gap': 'gaps.jpg and gaps.py', 'exhaust-clearance': 'gaps.jpg'}


def run(script, *args):
    """In a process of its own, so that the memory for its pictures is free again afterwards."""
    done = subprocess.run([sys.executable, HERE / script, *map(str, args)], cwd=HERE, env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'}, capture_output=True, text=True)
    if done.returncode: sys.exit(f'{script}: {done.stderr[-1500:]}')
    return done.stdout


out, sets = Path(tempfile.mkdtemp(prefix='alignment-')), SETS[:1] if 'quick' in sys.argv else SETS
now = []
for name in sets:
    print(f'measuring with the cameras "{name}"', flush=True)
    run('measure.py', HERE / f'cameras/{name}.npz', out / f'{name}.json')
    now.append(json.loads((out / f'{name}.json').read_text())['values'])
print(f"\n{'':22}{'in the file':>18}{'all photos':>12}{'mean':>9}{'spread':>9}")
for value in json.loads((HERE.parent / 'measured.json').read_text())['values']:
    name = value['id']; line = f"{name:22}{value['value']:>9} ± {value['error']:<6}"
    if name in EYE:
        print(f'{line}   read by eye: {EYE[name]}'); continue
    seen = np.array([v[name] for v in now], float); seen = seen[np.isfinite(seen)]
    print(f"{line}{seen[0]:12.2f}{seen.mean():9.2f}{seen.std():9.2f}{' *' if abs(seen.mean() - value['value']) > value['error'] else ''}")
print('\nWidth of the gap between boot lid and tail lamp, from photos that look almost straight at it:')
print(run('gaps.py', HERE / 'cameras/all.npz'))
run('views.py', HERE / 'cameras/all.npz', out)
print(f'Pictures to read by eye, and all numbers: {out}')
