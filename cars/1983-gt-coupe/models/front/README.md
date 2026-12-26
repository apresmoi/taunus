# Front end: suspension, steering, front brakes, engine mounts

`front.glb` and `front.json` follow `../FORMAT.md`. Everything is built from `measurements.py`, where every size has its source. From the project's folder:

```
tools/heavy ~/.venvs/taunus-front/bin/python cars/1983-gt-coupe/models/front/build_front.py            # everything, 2 minutes
tools/heavy ~/.venvs/taunus-front/bin/python cars/1983-gt-coupe/models/front/build_front.py front-hub  # only some parts
tools/heavy ~/.venvs/taunus-front/bin/python cars/1983-gt-coupe/models/front/check.py                  # files, hubs, overlaps in nine positions of wheels and steering
tools/heavy ~/.venvs/taunus-front/bin/python cars/1983-gt-coupe/models/front/check.py neighbours       # the same against the other groups' models, with the wheel turning on the hub; "rest" for that position only
~/.venvs/taunus-front/bin/python cars/1983-gt-coupe/models/front/match.py                              # distance to 33 spots read in the photos
tools/heavy ~/.venvs/taunus-front/bin/python cars/1983-gt-coupe/models/front/pictures.py               # renders/
```

The environment: `uv venv --python 3.12 ~/.venvs/taunus-front`, then `uv pip install cadquery numpy scipy vtk fast-simplification manifold3d opencv-python-headless pillow`.

| File | What |
| --- | --- |
| `measurements.py` | sizes and places, with their sources |
| `parts.py` | names, catalogue numbers, materials, ids of the diagnosis guide, how parts come off |
| `suspension.py`, `steering.py`, `brakes.py` | the shapes |
| `shapes.py` | tools: CadQuery for turned parts, distance fields for castings and pressings, sweeps for bars and hoses |
| `kinematics.py` | how the parts move when a wheel rises or the steering turns |
| `photo-spots.json` | the spots read in the photos |
| `underside-cameras.json` | cameras of 15 photos from underneath, solved again together; four of them had none |
| `draw.py` | views, and views through a photo's camera |

The driver's side is modelled and mirrored. `build/` holds the last build of each part and can be deleted.

`check.py` tells metal from rubber skin by skin: a part made of both returns them apart, the rubber under a name that ends in `:rubber`.
