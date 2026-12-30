# The website

A React app (TypeScript, Vite, React Router) around 3D scenes in three.js. It is compiled to static files, for GitHub Pages or any other server.

    npm install
    npm run dev       # while working on it
    npm run check     # types and lint
    npm run build     # writes dist/ in Spanish and dist/en/ in English
    npm test          # walks through dist/ in Chrome

`npm run dev -- --mode en` speaks English. Behind a longer address the build needs that as `BASE`, such as `BASE=/taunus/`. With `SITE=https://apresmoi.github.io` it tells search engines where each page is in the other language.

## Where things are

| Folder | What it holds |
| --- | --- |
| `src/app` | the frame: addresses (`router.tsx`), the list of pages (`pages.ts`), the bar along the top and the one at the foot of a phone, loading and failing |
| `src/cars` | which cars there are, what there is to show of each, and as which version and in which paint each is shown |
| `src/pages` | one folder for each page: `car` (3D car, Running, Parts, Diagnose, Models in `showroom`, two cars beside each other in `versus`), `data`, `tune`, and on the owner's computer `books`, `mine`, `engine`, `inside` |
| `src/features` | what more than one page uses: the search (`find`), the diagnosis, the card of a part, the books on a sheet, photos, and remarks about the owner's car (`mine`) |
| `src/features/yours`, `src/data/own-taunus.ts` | a visitor's own Taunus, from photos that never leave the browser. `src/viewer/look/skin.ts` lays rust and patches over the paint |
| `src/sim` | the car as physics: gas, fire, sparks, petrol, oil, water, currents, shafts, tyres and what one hears of all that. It knows neither browser nor 3D. Its own `README.md` says how it is built, checked against Ford's figures and tested |
| `src/running` | brings it to life in the browser: a thread that runs it ahead of the sound (`car.worker.ts`), the loudspeaker (`speaker.worklet.ts`), what the page gets of it (`running-car.ts`), a driver who works the clutch, changes gears and starts it (`driver.ts`), and what puts it back on the road after a crash with its engine running (`rescue.ts`) |
| `src/lang` | the two languages: `t('…')`, names, figures |
| `src/ui` | plain pieces without any knowledge of cars: menus, panels, rows, buttons |
| `src/data` | the files of a car: their types, and how they are loaded |
| `src/viewer` | the 3D scenes and cameras. Nothing in here knows React. `world` is the road and everything along it, streamed in 100 m sections around the car. `../tools/land` packs the mapped route through Saldungaray, the Copernicus terrain and Sentinel-2 fields. `../tools/world` packs the ground scans and renders the trees. `public/world/credits.json` says who made these, and the page shows it. `car/stage.ts` has the canvas and all that cars share, `car/cast.ts` says which cars are on it, `car/crowd.ts` draws one, and `look` has its light and surfaces. `look/weaves.ts` draws the cloths and veneers of Ford's cabins from formulas, and `car/trimwork.ts` puts them on seats, doors and dashboards |
| `plugins` | tell the build which cars there are, give it the Spanish of the texts, every page its own file in each language, and the survey of the road one that the page and its threads share |
| `tests` | what `npm test` does |
| `pack.mjs` | packs a car's models for the website. `tools/models.py` runs it |
| `public/cars/<car>` | the data of a car, written by the scripts in `tools`. `private` in it stays out of Git |
| `public/family.json` | every model line and version with its paints and upholsteries, from `tools/family.py` |
| `public/specs.json` | the figures on the page Data, from `tools/specs.py` |
| `public/books` | the scanned books, which are the same for every car. They stay out of Git too |

## How it works together

- **Everything is about one car**, the first part of the address. `useCar()` gives it, `fileOf(car, file)` the address of one of its files, and `car.has.photos` whether there are any. Whatever may be missing has to be left out without a trace: the public website has no photos, no books, no scan and nothing about the owner's own car.
- **What is about the owner's own car** is loaded with `loadMine` and stands beside the general texts in a box of its own (`features/mine/Remarks.tsx`), or on the pages under My car. No general text says "your car".
- **One search** finds everything that has a name (`features/find/hits.ts`). What is new and has a name belongs in there.
- **Two languages, built one after the other.** The code has its texts in English, right where they are used: `t('Take off: {name}', { name })`. Their Spanish is in `../lang/es/app.json`, and the build fails when one has none. `python3 ../tools/lang.py` lists them, too. Where the same English is said in two ways in Spanish, one gets a remark behind a bar, `t('Parts|the page')`. Numbers go through `figure()`, days through `shortDay()`.
- **The data comes translated.** `loadTexts` takes `guide.es.json` for `guide.json`. Everything with a name has it in both languages: `name` is the one of the website, `other` that of the other language. In English the Spanish name stands beside it (`beside()`), because that is what shops here call it.
- **The address says what is open**: the tab, the plan, the problem, the page of a book. Components read it with `useParams` and change it with `useNavigate`, so that every view can be linked to and the back button works.
- **Data** is loaded with `use(loadGuide(car))`. `perCar` keeps what was loaded.
- **3D scenes** are classes in `src/viewer` that own their canvas and draw only when something has changed. A page creates one in an effect and disposes of it in the clean-up, which has to free everything: geometries, textures, listeners, the WebGL context. What the interface shows of a scene is in a small zustand store of its own, `viewer.state`. Components read that store and call the scene's methods, never the other way round.
- **What lies over a scene** says so with `useCover(edge)`, so that the model keeps clear of panels and names keep clear of buttons.
- **Styles** are CSS modules beside their components. `src/styles/base.css` has the colours, the sizes and how plain elements look. Up to 700 px wide is a phone.

## One stage for all cars

- **The canvas stays** (`car/stage.ts`) while one car takes the place of another, and when somebody goes to a page without a car and comes back. So do the lamps, the patterns of the surfaces, the compiled shaders and the shapes that have been loaded, which a car gives back to the `Store` when it goes. Nothing in a car may assume that it is alone, or that the canvas is its window: `resize` tells it that.
- **The cast** (`car/cast.ts`) brings a car, in its paint and with its light, before anybody sees it, and puts it in the place of the one before. The page keeps the old one until then: React shows what `use()` waits for only once that is there, and when that takes a while, a thin line along the top says that something is under way.
- **The page stands still meanwhile.** Whatever is on it for one car is there for every other one, in the same place and the same size, and changes once. So what shows a name is as wide as the longest (`data-widest` in `src/styles/base.css`), a panel is as high for each of them and scrolls when that isn't enough, and nothing is built anew that only says something else. How the page has the car comes from the address right away (`useSold` in `src/cars/shown.ts`), not from an effect that corrects it one picture later. `tests/steady.spec.ts` looks at every picture while the car changes.
- **The first picture of a car is as good as the next.** The stage measures what lies over it right before it draws, the light of a car is worked out to the end while nobody sees it, and the camera only flies from where somebody has looked.
- **What runs, runs on.** `Running` belongs to the place and not to the car. The next one is seen from where the one before was, with the same doors open, and on the road it drives on from there: `../sim/succession.ts` works out an engine that has been running at that speed already.
- **Two cars** stand beside each other, one above the other on a phone, or lie over each other with a curtain between them (`pages/car/versus`). The first has the camera and the second follows it.

## How the car is drawn so fast

- **What one sees comes first.** `pack.mjs` gives each level of detail (`far`, `mid`, `near`) two files. In the first is what makes up nearly all of the picture of the shut car, with as few corners as possible, and the page shows the car as soon as that is there. The rest follows at once. A thread unpacks them (`car/unpack.worker.ts`).
- **Files are kept for good.** Each address has a mark of its content (`plugins/marks.ts`), so a browser asks for a file only once, and again when it has changed. While nothing else is to do, the page fetches what the other cars would show first.
- **A few meshes.** All thousand parts are one mesh for each of these files, so they are a handful of draws. Where each piece is and how it looks are rows in two small textures that the shaders read (`car/crowd.ts`). The finer levels are only loaded when something on the screen needs them.
- **Light once.** How much light reaches each corner of the triangles is worked out on the graphics card when something has moved, in a few pictures' time, and then only read (`look/light.ts`). Nothing is drawn while nothing moves.
- **What nobody sees is left out.** `sight.json` tells from where each part of the shut car can be seen.
- **A slow computer** gets fewer pixels while something moves, and the full picture as soon as it stands still (`car/sharpness.ts`).

`npm test` checks that nothing is drawn while nothing moves.

## How the car runs

- **One clock.** The thread works out sound a little ahead and sends a row of numbers sixty times a second, each with the frame of sound that it belongs to (`sim/sight.ts`). The page shows the row whose frame is heard at that moment, so that one sees the bang when one hears it.
- **`viewer/car/running.ts`** is what the pages talk to: the key, the pedals, what is wrong with the car, how fast one sees it. Its `show` takes anything that draws something over the running car: the fire in the cylinders (`gases.ts`), what flows (`flows.ts`), smoke (`smoke.ts`).
- **`viewer/car/works.ts`** says how each part moves by these numbers, and which lamps burn. The engine's own movements are in `motion.mjs`, those of the gearbox in the models (`drive.ts`).
- **Out on the road** (`car/ride.ts`, `viewer/world`) the car stays where the scene has it, and the world moves the other way under it, so everything that works in the studio works out there. `look/outdoors.ts` lights it: the sun with the shadows of the car itself and of the trees, the sky, and what the paint mirrors, out of pictures that are taken around the car all the time. The simulation and the drawing take the road from the same file (`sim/road.ts`), and what stands beside it, too (`sim/scenery.ts`), so that one hits a tree where one sees it. For whoever sits at the wheel the three mirrors (`look/mirror.ts`) draw once more what is behind, and `car/seat.ts` finds out what they can see at all: the engine behind the dashboard is left out.
- **A crash** is worked out in the simulation, and the picture only shows what that says: how far each knot of a grid through the body has gone, how much earth stuck there and how much the road has scratched it (`sim/wreck.ts`). The shaders bend every corner after that grid (`look/folds.ts`) and mark the paint (`look/scars.ts`). `car/crush.ts` moves what is bolted on, `car/breakage.ts` says what bursts, and `car/shards.ts` draws the pieces. What the car hits is broken in `world/damage.ts`, by the names that both sides give it. A crash test is nothing special: `sim/stage.ts` puts a thing on the road and lets the car go in front of it.
- **What stays on the ground** is drawn into two squares that go along with the car, a fine one and a wide one, which the shader of the ground reads (`world/prints.ts`): rubber on tarmac, ruts and tread in soft soil, the furrows of a body that slides or rolls over it, and pressed grass.
- **Tyres** bend in the shaders that place all corners (`look/corners.ts`), after pressure, load and side force, each against the road under it. `Running.inflate` lets air in and out of each.
- **`scene.openUp`** saws castings open with a plane. The faces of the cut are painted where the plane goes through metal (`look/sections.ts`), as on a cutaway engine in a school.
- **A fault is a cause.** `data/faults.ts` lists what can be switched on. Each changes a size in the simulation, never what one sees or hears.
- **A slow computer** works the car out in steps twice as long. It behaves the same and only loses its highest notes. When nothing moves, the thread rests.

## Another car

For another Ford line, start with the catalogue. It can be published before there is a body.

1. In `docs/family/family.json` add a line with a unique `id`, its Ford `name`, local `years` and a sentence in `text` and `text_es`. Add groups with unique ids, the line id in `line`, a shared `body` id for each shape, and a title like “Coupé, 1981–84”. The order of the lines, groups and versions is the order in the showroom.
2. Give each version a unique id, group id, name, years (`1983`, `1981–84` or `1981–1984`), engine including power, identifying signs and a source URL in `reference`. Leave out `car` and `version` until the body exists. Use `colours: []` for unknown paint. Add sourced paint entries to the appropriate market file, listing the version ids, then use `"colours": "all"` and a first paint code. A 3D version needs a paint. Add upholstery in `docs/family/trims.json` under `car/version`.
3. For Argentine versions pair the same id in `argentina.json` with the gearbox codes, production group and sources. Add measured or estimated kerb mass to the matching simulation in `src/sim/cars.ts` only when its chassis and engine are supported. A catalogue entry alone does not model the running gear.
4. Translate the group and version texts in `lang/es/family.json`. Run `python3 tools/family.py` and `python3 tools/lang.py` at the root, then `npm run build` in `web`. Check both languages, the timeline and the line tabs in the switcher.

A sister of the first car, which only has a body of its own:

1. Make `cars/<id>/car.json` like that of `cars/1975-gt-coupe`. The folder name is the address on the website, and `base` the car that it shares the rest with.
2. Put its body in `cars/<id>/models/body`, as `cars/1983-gt-coupe/models/FORMAT.md` says. Parts that only some versions have get `versions`, and painted bands go under `stripes`. `fits.json` says with patterns which parts of the other car fit into it. What the versions have of their own, such as the cabin, comes from `cars/fitted`.
3. Name the car in `docs/family/family.json` for the versions that it can show.
4. From the project folder run `CAR=<id> python tools/models.py`, then `python tools/family.py`. Build again in `web`.

A car with everything of its own:

1. Make `cars/<id>/car.json` like `cars/1983-gt-coupe/car.json`, and put its parts and plans in `cars/<id>/models`. Start with the groups that fit from another car. Check their measurements, part numbers and the way they fit together. The cars share the tools and the website, including the engine motion in `src/viewer/car/motion.mjs`.
2. Put the guide, circuits, shop, search and tuning files beside `models`, each in its own folder. What is about one particular car goes into `mine`, which stays out of Git.
3. From the project folder, set `export CAR=<id>` (replace `<id>` with the folder name). Run the scripts in the main README for the files you have. They write `web/public/cars/<id>`.
4. Build again in `web`. The website finds each `car.json` and shows the pages for which that car has data.
