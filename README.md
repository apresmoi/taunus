# Taunus

A 3D diagnosis system for one car: a black 1983 Ford Taunus coupé GT SP5, 2.3 litre, built in Argentina.

## Open it

```
cd web && npm install && npm run build && python3 ../tools/serve.py
```

Then http://localhost:4180 has it. The pages: **Car** (every part, to look through and take apart), **Engine** (a photographic scan of the real engine bay, with its parts, noises and photos), **Inside** (the cabin), **Books** (Ford's parts catalogue with the numbers for this car, the workshop manual with its values and procedures, and Ford's manual for the owner). The car page has four tabs. **Whole car** opens doors and windows, looks through the bodywork, lights up a system such as the brakes, and runs the engine. **Floor plans** takes the car apart one level at a time: twelve plans, their assemblies, and the parts of these. **Diagnose** leads from what you notice to the cause, as on the engine page. **Compare** lays the car over what Ford built: what is out of line, and what was changed. The card of every part has words to search for it on MercadoLibre and Google. Every view has an address of its own, such as `/1983-gt-coupe/plans/engine/pistons`.

**Tune** walks through engine and carburettor checks with the tools you have. Readings stay in this browser at this address. Save a file under **Readings** to back them up or move them to another device.

Everything above runs on this computer. The photos and scanned books are private, so don't put `web/dist` on a public server.

A public version is on https://apresmoi.github.io/taunus/: the Car and Tune pages, built by GitHub from this repository whenever `main` changes (`.github/workflows/pages.yml`).

## What is not in this repository

It is public, so the owner's photos, videos and recordings stay on their computer, and with them what is made from them: the painted surfaces, the scan of the engine bay, the close-ups. So do the parts in `models/own`, which a thief should not know about, and the scans of Ford's books and the pictures from shops, which belong to others. `.gitignore` lists it all.

A copy from here has the Car and Tune pages, without pictures. The build finds out what is there and leaves the rest out.

## What is where

| Folder | What |
| --- | --- |
| `web/` | the website, a React app around 3D scenes. `web/README.md` says how it is arranged, how to change it and how to add another car |
| `cars/` | a folder for each car. `car.json` says what it is, also for choosing the right part numbers |
| `models/` | true-size models of the car's parts, built by scripts. Start with `models/FORMAT.md` |
| `docs/catalogue`, `docs/manual`, `docs/owner` | Ford's parts catalogue, a workshop manual and Ford's owner's manual: page images and the data taken from them |
| `docs/guide/` | the diagnosis guide: problems, checks, parts. `docs/guide/FORMAT.md` |
| `docs/tuning/` | engine checks, mixture, tools and prices. `docs/tuning/FORMAT.md` |
| `docs/inspection/` | what needs attention, as the photos of 24 December 2026 and the recordings of the 26th show |
| `docs/shop/` | parts for this car that shops sell. `docs/shop/FORMAT.md` |
| `docs/search/` | words for looking up each part on the web, and the sizes of hoses, belts and cables. `docs/search/FORMAT.md` |
| `docs/alignment/` | how the car stands, how Ford built it, and what was changed. `docs/alignment/FORMAT.md` |
| `docs/circuits/` | the electrical circuits. `docs/circuits/FORMAT.md` |
| `audio/`, `*.mp4` | recordings of the running engine |
| `photos-1614/`, `*.jpg` | the original photos |
| `model/` | results of the photo reconstruction and of the noise analysis |
| `tools/` | the scripts that make all this |

## Change something

The website shows copies. After changing a source, run its script and then `npm run build` in `web/`:

| Changed | Run |
| --- | --- |
| `docs/guide`, `docs/inspection` | `python3 docs/guide/check.py`, then `python tools/guide.py` |
| `docs/tuning` | `python3 tools/tuning.py` (includes the data check) |
| `docs/shop` | `python tools/shop.py` |
| `docs/search` | `python3 docs/search/check.py`, then `python3 tools/search.py` |
| `docs/alignment` | `python tools/alignment.py` |
| `docs/circuits` | `python3 docs/circuits/check.py`, then `python tools/circuits.py` |
| `docs/catalogue`, the car's `car.json` | `python3 docs/check.py catalogue`, then `python tools/book.py` |
| `docs/manual`, `docs/owner`, `car.json` | `python3 docs/check.py manual` or `owner`, then `python tools/manual.py manual` or `owner`. After new scans, `swift tools/numbers.swift manual` or `owner` first |
| a model in `models/` | its own build script, then `python3 tools/models.py`, `python tools/apart.py`, `python tools/alignment.py` and `python3 tools/search.py`. `models/fit.py` finds parts of different groups that run into each other |
| a model or a camera, where the car's photos are | `tools/heavy python tools/paint/paint.py` lays the photos on every group that has changed, then `python3 tools/models.py`. `tools/paint/look.py` shows the result |
| new engine recordings | `tools/noise/README.md` says how to record and locate them |
| new photos | see below |

The scripts need Python 3.12 with the packages in `tools/requirements.txt`. Whatever needs much memory goes through `tools/heavy`, which runs one such job at a time.

## From photos to 3D

1. On Google Colab: `tools/colab/solve.py` finds where each photo was taken, `prepare.py` brings that into the engine model's coordinates.
2. `tools/photos.py` makes the lens-corrected copies and camera files for the website.
3. `tools/reconstruct.swift` builds the scan of the engine bay on a Mac, `tools/to_glb.py` makes it fit for the web, `tools/calibrate.py` brings its cameras in line with it, and `tools/parts.py` finds the parts on it.
4. `tools/colab/train.py` trains the cabin scene. The black bodywork cannot be reconstructed from photos, because it mirrors its surroundings, so `models/body` is modelled by hand and fitted to the photos.
5. `tools/colab/shapes.sh` turns single pictures into 3D shapes, for parts that no photo shows all around.

Each script explains its arguments at the top.
