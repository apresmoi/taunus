# How the car should stand, and how it does

The owner wants to see how far their car has moved away from what Ford built, on the 3D model. Two files, one for each side of that comparison. The website puts them together by `id`.

All lengths are millimetres, all angles degrees, in the car's frame (`cars/1983-gt-coupe/models/FORMAT.md`): +X the driver's side, +Y up, +Z forward.

## `measured.json`: how this car stands

```json
{
  "frame": "How the middle plane and the level of the bodywork were found, and how sure they are.",
  "values": [{
    "id": "engine-lean",
    "what": "Sideways lean of the engine",
    "value": 2.3,
    "unit": "degrees",
    "error": 0.4,
    "sense": "Positive leans towards the driver's side.",
    "how": "Valve cover edges and header bolts in seven photos, against the inner wings",
    "photos": ["161553", "162035"]
  }]
}
```

- `error`: what the value can be wrong by in two cases out of three, from the scatter of the measurement and the error of the frame. Never smaller than the evidence allows.
- Leave a value out when the photos can't tell. List it under `"missing"` with the reason and with how the owner can measure it in the driveway.

## `original.json`: how Ford built it

```json
{
  "geometry": [{
    "id": "engine-lean",
    "what": "Sideways lean of the engine",
    "value": 0,
    "unit": "degrees",
    "tolerance": 1,
    "source": "manual 183",
    "sure": "certain",
    "why": "One sentence: what follows from a difference."
  }],
  "changed": [{
    "id": "exhaust-headers",
    "name": "Exhaust headers instead of the cast manifold",
    "parts": ["exhaust-headers"],
    "now": "What is on the car now.",
    "ford": "What Ford fitted to the 1983 GT SP5.",
    "catalogue": [{"page": 247, "fig": "33"}],
    "effect": "What the change means for driving, repairs and buying parts.",
    "verdict": "fine",
    "sure": "certain",
    "photos": [{"time": "161622", "x": 0.6, "y": 0.5}],
    "reference": {"picture": "engine", "box": [0.3, 0.2, 0.55, 0.45]}
  }],
  "unchanged": [{"id": "brake-servo", "name": "Brake servo", "parts": ["brake-booster"], "why": "Why it looks changed but is Ford's own.", "sure": "certain", "catalogue": []}]
}
```

- `source`: `manual 183`, `catalogue 126`, a web address, `reference` (measured on the original GT SP in `reference/`), `symmetry` (left has to match right), or `straightness` (parts that are bolted together have to line up).
- `parts`: ids of the diagnosis guide (`cars/1983-gt-coupe/guide`) or of the 3D models (`cars/1983-gt-coupe/models/*/*.json`), or a node's own name where only one of several equal parts is meant.
- `how`, with a value: the evidence behind it, where the source alone doesn't tell.
- `reference`: the same place on an original GT SP, as a picture in `reference/` and the part of it to show (left, top, right, bottom as shares).
- `as new`: true shows the whole car as it left the factory (`web/src/viewer/car/first-look.ts`).
- `verdict`: `fine`, `watch` (works, but needs attention or a different spare part) or `put right`.

## The ids that both files use

Stance: `arch-front-left`, `arch-front-right`, `arch-rear-left`, `arch-rear-right` (wheel centre straight up to the edge of the wheel arch), `body-roll`, `body-pitch`.
Wheels: `wheelbase-left`, `wheelbase-right`, `track-front`, `track-rear`, `front-axle-offset`, `rear-axle-offset` (middle between the wheels, sideways from the body's middle), `rear-axle-turn` (seen from above), `camber-front-left`, `camber-front-right`, `camber-rear-left`, `camber-rear-right`, `toe-front`, `caster-left`, `caster-right`, `steering-wheel-straight`.
Engine and drive: `engine-offset`, `engine-turn` (seen from above), `engine-lean`, `engine-pitch`, `engine-height`, `gearbox-tail-offset`, `joint-angle-front`, `joint-angle-rear`, `pinion-angle`, `fan-in-shroud-x`, `fan-in-shroud-y`.
Pulleys, along the crankshaft, from the plane of the crankshaft pulley's groove for the same belt: `pulley-water-pump`, `pulley-alternator`, `pulley-compressor`, `pulley-idler`, `pulley-steering-pump`.
Outside: `bumper-front-height`, `bumper-rear-height`, `headlamp-height`, `hood-gap`, `boot-gap`, `door-gap` (each left minus right), `exhaust-tip-offset`, `exhaust-clearance`.
Add others where the car shows something that matters.

## `lines.json`: what the website says about it

Written by hand once both sides are known, because it takes judgement which differences matter. `python tools/alignment.py` fills in the numbers from the two files above, adds what is in line, and reports what is out of line but has no words here.

```json
{
  "note": "How sure all this is, for the owner.",
  "ways": {"engine-lean": ["towards the driver's side", "towards the battery side"]},
  "pieces": [{
    "id": "engine", "name": "Engine",
    "groups": ["engine"], "nodes": ["alternator*"], "except": ["oil-filler-cap"],
    "modelled": "is",
    "pivot": [0.015, 0.367, 1.306], "turn": [0, 0.6, 2.3], "shift": [0.015, 0, 0]
  }],
  "lines": [{
    "id": "engine-lean", "title": "The engine leans to the battery side", "far": "2.3°",
    "piece": "engine", "values": ["engine-lean", "engine-offset"],
    "level": "soon", "means": "...", "check": "...", "look": {"azimuth": 8, "polar": 80}
  }]
}
```

- `ways`: what a positive and a negative value mean, in words.
- `pieces`: parts that have moved together, and how, from where they should be to where they are: a turn about an axis through `pivot` (its length is the angle in degrees), then a `shift`, in metres. `modelled` says which of the two places the 3D models show.
- `lines`: one thing each that is out of line, the most serious first. `level` is `urgent`, `soon` or `note`. `look` is the side to see it from: azimuth 0 is from the front, 90 from the driver's side. With a `radius`, in metres, only that much around the drawn lines is in view.

- `rulers`: where to draw a value on the 3D model, by its id, in metres in the car. A length goes `from` a point `along` a direction, with a short `stroke` across its ends; `enough` is how long it ought to be where Ford gives no figure. A line that is out of place has two `ends`, each moved `along` a direction by its `share` of the value (1 if nothing is said), or by another `value`. A line that is turned has a `pivot`, an `axis` and the `arms` from the pivot to its ends. A `spot` only gets the words. `label` replaces the words that the script makes from the numbers.
- `rulers` of a line lists what to draw for it, if that is not simply its `values`.
- A piece with `still` stays where it is, and its blue double is drawn away from it: the bodywork carries nearly everything.
