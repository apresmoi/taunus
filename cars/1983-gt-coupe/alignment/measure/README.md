# How the car was measured in its photos

One command repeats the values in `../measured.json` from the original photos and prints them beside those in the file:

```sh
python cars/1983-gt-coupe/alignment/measure/repeat.py          # five sets of cameras, about six minutes
python cars/1983-gt-coupe/alignment/measure/repeat.py quick    # only the set from all photos, a minute and a half
```

It needs the packages of `tools/requirements.txt` and about 0.5 GB of memory, and changes nothing in the project.

- `cameras/`: where each of 164 photos was taken from, with its own focal length, image centre and small movement during the exposure. `all` uses all photos. The other four leave out the photos of the passenger's side, of the tail from above, some of the front, or of the driver's side; the spread between the five is part of every error. Places are in millimetres, roughly along the car's axes. `pan-points.npz`: points on the oil pan.
- `picks/`: places picked by hand. `engine.json` and `drivetrain.json` are copies of the marks in `cars/1983-gt-coupe/models/engine` and `cars/1983-gt-coupe/models/drivetrain`, so that the measurement stays the same when the models change.
- `measure.py` gives all values that need no eye, `views.py` the pictures for the five that do.

What else produced numbers, each with a set of cameras as its argument (`cameras/all.npz`):

| Script | What it tells |
|---|---|
| `pulleys.py` | places of the belts and of the water pump's axis, and what changes without each photo |
| `alternator.py` | how the fan belt runs to the alternator |
| `fan.py` | the fan in its shroud, for five choices of photos |
| `wheelarch.py` | wheel arches, and what changes without each photo |
| `bodyframe.py` | how well left and right match, pair by pair |
| `modelframe.py`, `wheelsinmodel.py` | engine and wheels in the frame of the 3D models, for `models` in `measured.json` |
| `likeforlike.py` | the engine's marks with the cameras of `model/` and with these |
| `leaveout.py`, `pan.py` (no argument) | the engine without one kind of mark or one photo; the oil pan against its model |

`cars/1983-gt-coupe/models/engine` still gives the shape that the engine's marks are fitted to. When that shape changes, the engine's stance may move a little.

`solve/` holds the scripts that found the cameras, as they were used: `extract.py`, `match_gpu.py`, `match_full.py`, `verify.py`, `lg_run.py` and `guided.py` match the photos, `ba.py`, `solve.py`, `full.py` and `stage5.py` place the cameras, `tocar.py` and `reframe.py` bring them into the car's frame, `dropin.py` and `better.py` turn them into the form of `cars/1983-gt-coupe/models/cameras.json`. They don't run here as they are: their matches took 5 GB and are gone.
