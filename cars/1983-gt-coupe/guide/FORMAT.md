# The diagnosis guide

Write for anyone with an Argentine Taunus from 1974 to 1984, with the 2.0 or 2.3 engine. Name the version or optional equipment when it matters. Put observations about the owner's own car in `mine/notes.json` beside these folders.

One JSON file per system of the car: `engine.json`, `chassis.json`, `body.json`. The website shows a list of problems. For the chosen one it lights up the suspects on the 3D model and leads through the checks, one after another. The owner ticks each check as fine or bad.

```json
{
  "parts": [{
    "id": "ignition-coil",
    "name": "Ignition coil",
    "es": "Bobina de encendido",
    "does": "Turns the battery's 12 volts into the 20,000 or more that the spark needs.",
    "where": "On the inner wing on the driver's side, close to the windscreen.",
    "photo": {"time": "161758", "x": 0.43, "y": 0.39},
    "spot": [0.442, 0.739, -0.619],
    "catalogue": [{"page": 296, "fig": "1"}],
    "manual": [246, 259],
    "values": [{"what": "Voltage lost between battery and coil, ignition on, coil's other terminal earthed", "value": "4.5 to 6.9 V", "source": "manual 255"}]
  }],
  "problems": [{
    "id": "cranks-no-start",
    "area": "Starting",
    "name": "Starter turns the engine, but it doesn't fire",
    "es": "El motor gira pero no arranca",
    "also": ["won't start", "no enciende", "no spark"],
    "stop": "",
    "first": "The engine needs spark, fuel and compression at the right moment. Check them in this order, because spark is the quickest to test and fails most often.",
    "checks": [{
      "id": "spark",
      "name": "Is there a spark?",
      "part": "spark-plug-leads",
      "do": ["Pull one lead off its plug, holding the boot.", "Push a spare plug into the boot and rest its metal body on bare engine metal.", "Have someone turn the starter for three seconds."],
      "good": "A strong blue spark that snaps: go on with the fuel.",
      "bad": "No spark or a thin yellow one: go on with the coil's supply.",
      "fix": "",
      "care": "Don't hold the plug or the lead by hand: electronic ignition gives a dangerous shock.",
      "source": ["manual 254"]
    }]
  }]
}
```

## Parts
- `id`: English, lower case, hyphens. `es`: the name an Argentine parts shop uses.
- `does` and `where`: one or two plain sentences each. `where` should explain how to find the part on each relevant version.
- `model`: the `id` of its 3D models, only when they have another one and stand elsewhere in the parts catalogue. Otherwise the website finds them by `id` or `catalogue`.
- `photo`: the time in the file name of the photo that shows the part best, and the spot in it as shares of the upright photo's width and height. Leave `photo` and `spot` out when no photo shows the part. Never guess a spot.
- `spot`: only for the engine bay: the position that `look.py` prints for that photo and place.
- `catalogue`: page of the exploded drawing and the number on it. `manual`: pages worth opening.
- `values`: figures needed to judge the part, each with its source.
- What shops sell for a part is in `cars/1983-gt-coupe/shop`, which names the part's `id`.

## Problems
- `area` groups the list. Use the areas named in your task.
- `name`: what the driver notices, in everyday words, not the diagnosis. `also`: other words people search for, English and Spanish.
- `stop`: why the car must not be driven, when that is so. Otherwise empty.
- `first`: how to think about this problem, or a quick question that halves the search. Two or three sentences at most.
- `checks`: 3 to 9, in the order a good mechanic would take them: likely before rare, a look before a test, a test before taking something apart, cheap before expensive.

## Checks
- `name`: a question, or the thing to check. `part`: a part's `id`. Every check has one.
- `do`: one to five short steps for one person with ordinary tools. Say what must run or be off.
- `good` and `bad`: what the result looks like and what follows from it. This is the heart of the guide. A reading must have a number.
- `fix`: what to do about it, when that is not obvious. `care`: a real danger in this very step, or empty. Do not repeat general warnings.
- `source`: `"manual 254"` or `"catalogue 293"` with the page number of the image file, `"owner's manual 104"` with the printed one, or `"general"` for ordinary workshop knowledge. Everything from general knowledge must say so. Every figure from the book must be compared with the page image.

## Writing
Plain English, short sentences, one idea in each. Name things the same way everywhere. No filler, no "it is important to". When two causes look alike, say how to tell them apart. When something is different between versions, say so.

`python3 cars/1983-gt-coupe/guide/check.py` finds missing fields, unknown parts, duplicate ids and figures without a source.

## What comes off first: `removal.json`

For the parts that are taken off as a job of their own. The website shows it on the card of the part and takes the parts off in 3D, in this order.

- `id`: the part, as in the files above.
- `before`: what to do first that isn't taking a part off, in short sentences. Safety belongs here.
- `off`: the nodes of the 3D models that have to come off to get at the part, in their order. The main node of an assembly (`web/src/viewer/car/assemblies.ts`) stands for all of it. Empty if nothing is in the way.
- `then`: how the part itself comes off: what holds it, what hangs on it, what has to be new when it goes back. Torques are in `docs/specs.json`.
- `source`: as above. The workshop manual describes the cars until 1980, so later equipment is marked "if fitted".
