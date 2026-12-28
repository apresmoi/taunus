# Taunus

A 3D diagnosis system for one car: a black 1983 Ford Taunus coupé GT SP5, 2.3 litre, built in Argentina. Its sisters are here too, in 3D and in the colours that Ford sold.

## Open it

```
cd web && npm install && npm run build && python3 ../tools/serve.py
```

Then http://localhost:4180 has it. The pages: **Car** (every part, to look through and take apart), **Engine** (a photographic scan of the real engine bay, with its parts, noises and photos), **Inside** (the cabin), **Books** (Ford's parts catalogue with the numbers for this car, the workshop manual with its values and procedures, and Ford's manual for the owner). The car page has four tabs. **Whole car** opens doors and windows, looks through the bodywork, lights up a system such as the brakes, and runs the engine. **Floor plans** takes the car apart one level at a time: twelve plans, their assemblies, and the parts of these. **Diagnose** leads from what you notice to the cause, as on the engine page. **Compare** lays the car over what Ford built: what is out of line, and what was changed. The menu **Colours** shows it as it left the factory, or in any other paint of its time. **Models** lists every Taunus of the family; those with a 3D body open in the colour that one picks. The card of every part has words to search for it on MercadoLibre and Google. Every view has an address of its own, such as `/1983-gt-coupe/plans/engine/pistons`.

**Tune** walks through engine and carburettor checks with the tools you have. Readings stay in this browser at this address. Save a file under **Readings** to back them up or move them to another device.

Everything above runs on this computer. The photos and scanned books are private, so don't put `web/dist` on a public server.

A public version is on https://apresmoi.github.io/taunus/: the Car, Tune and Models pages, built by GitHub from this repository whenever `main` changes (`.github/workflows/pages.yml`).

## What is not in this repository

It is public, so the owner's photos, videos and recordings stay on their computer, and with them what is made from them: the painted surfaces, the scan of the engine bay, the close-ups. So do the car's `models/own`, parts which a thief should not know about, and the scans of Ford's books and the pictures from shops, which belong to others. `.gitignore` lists it all.

A copy from here has the Car, Tune and Models pages, without pictures. The build finds out what is there and leaves the rest out.

## What is where

| Folder | What |
| --- | --- |
| `cars/` | a folder for each car, with all that is about that car alone. See below |
| `web/` | the website, a React app around 3D scenes. `web/README.md` says how it is arranged, how to change it and how to add another car |
| `tools/` | the scripts that make all this. They work on the car that `CAR` names, and `tools/places.py` tells them where things are |
| `docs/` | Ford's books: parts catalogue, workshop manual and owner's manual, as page images and the data taken from them. In `docs/family/` every version of the Taunus from 1970 to 1994 and its paints, with sources |
| `photos-1614/`, `*.jpg`, `*.mp4`, `audio/` | the owner's photos, videos and recordings |
| `photos-flat/` | the photos without light and shade |
| `model/` | results of the photo reconstruction and of the noise analysis |

`cars/1983-gt-coupe/` is the owner's and has all of these. Where there is a `FORMAT.md`, start with that. The others (`1974-gxl-saloon`, `1975-gt-coupe`, `1981-ghia-saloon`) only have a body of their own in `models/body`, and `fits.json`, which says what they take from the owner's car.

| In the car's folder | What |
| --- | --- |
| `car.json` | what it is: year, engine, trim. Also for choosing the right part numbers |
| `models/` | true-size models of its parts, built by scripts |
| `guide/` | the diagnosis guide: problems, checks, parts |
| `inspection/` | what needs attention, as the photos of 24 December 2026 and the recordings of the 26th show |
| `tuning/` | engine checks, mixture, tools and prices |
| `alignment/` | how the car stands, how Ford built it, and what was changed |
| `circuits/` | the electrical circuits |
| `shop/` | parts for it that shops sell |
| `search/` | words for looking up each part on the web, and the sizes of hoses, belts and cables |
| `paint/` | from where each photo was taken, which photos go onto the models, how single parts look (`looks.json`) and the painted bands that Ford's versions had (`stripes.json`) |
| `noise/` | plans for recording the engine, where the microphones were, and the analysis of 26 December |

## Change something

The website shows copies. After changing a source, run its script and then `npm run build` in `web/`. The first six are in the car's folder:

| Changed | Run |
| --- | --- |
| `guide/`, `inspection/` | `python3 cars/1983-gt-coupe/guide/check.py`, then `python tools/guide.py` |
| `tuning/` | `python3 tools/tuning.py` (includes the data check) |
| `shop/` | `python tools/shop.py` |
| `search/` | `python3 cars/1983-gt-coupe/search/check.py`, then `python3 tools/search.py` |
| `alignment/` | `python tools/alignment.py` |
| `circuits/` | `python3 cars/1983-gt-coupe/circuits/check.py`, then `python tools/circuits.py` |
| `docs/catalogue`, the car's `car.json` | `python3 docs/check.py catalogue`, then `python tools/book.py` |
| `docs/manual`, `docs/owner`, `car.json` | `python3 docs/check.py manual` or `owner`, then `python tools/manual.py manual` or `owner`. After new scans, `swift tools/numbers.swift manual` or `owner` first |
| a model in the car's `models/`, or `paint/looks.json` | the model's own build script, then `python tools/models.py`, which packs the shapes for the website and finds out from where each part can be seen, `python tools/apart.py`, `python tools/alignment.py` and `python3 tools/search.py`. `models/fit.py` finds parts of different groups that run into each other. For another car put `CAR=1975-gt-coupe` in front |
| `docs/family`, or the body of any car | `python tools/family.py` |
| a model or a camera, where the car's photos are | `tools/heavy python tools/paint/paint.py` lays the photos on every group that has changed, then `python tools/models.py`. `tools/paint/look.py` shows the result |
| new engine recordings | `tools/noise/README.md` says how to record and locate them |
| new photos | see below |

The scripts need Python 3.12 with the packages in `tools/requirements.txt`. Whatever needs much memory goes through `tools/heavy`, which runs one such job at a time.

## From photos to 3D

1. On Google Colab: `tools/colab/solve.py` finds where each photo was taken, `prepare.py` brings that into the engine model's coordinates.
2. `tools/photos.py` makes the lens-corrected copies and camera files for the website.
3. `tools/reconstruct.swift` builds the scan of the engine bay on a Mac, `tools/to_glb.py` makes it fit for the web, `tools/calibrate.py` brings its cameras in line with it, and `tools/parts.py` finds the parts on it.
4. `tools/colab/train.py` trains the cabin scene. The black bodywork cannot be reconstructed from photos, because it mirrors its surroundings, so the bodywork in `models/body` is modelled by hand and fitted to the photos.
5. `tools/colab/shapes.sh` turns single pictures into 3D shapes, for parts that no photo shows all around.

Each script explains its arguments at the top.
