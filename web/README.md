# The website

A React app (TypeScript, Vite, React Router) around 3D scenes in three.js. It is compiled to static files, for GitHub Pages or any other server.

    npm install
    npm run dev       # while working on it
    npm run check     # types and lint
    npm run build     # writes dist/; behind a longer address: npm run build -- --base=/taunus/
    npm test          # walks through dist/ in Chrome

## Where things are

| Folder | What it holds |
| --- | --- |
| `src/app` | the frame: addresses (`router.tsx`), the bar along the top, loading and failing |
| `src/cars` | which cars there are, and what there is to show of each |
| `src/pages` | one folder for each page: `car`, `engine`, `inside`, `books`, `tune` |
| `src/features` | what more than one page uses: the diagnosis, the card of a part, the books on a sheet, photos |
| `src/ui` | plain pieces without any knowledge of cars: menus, panels, rows, buttons |
| `src/data` | the files of a car: their types, and how they are loaded |
| `src/viewer` | the 3D scenes and cameras. Nothing in here knows React |
| `plugins` | tell the build which cars there are, and give every page its own file |
| `tests` | what `npm test` does |
| `public/cars/<car>` | the data of a car, written by the scripts in `tools`. `private` in it stays out of Git |
| `public/books` | the scanned books, which are the same for every car. They stay out of Git too |

## How it works together

- **Everything is about one car**, the first part of the address. `useCar()` gives it, `fileOf(car, file)` the address of one of its files, and `car.has.photos` whether there are any. Whatever may be missing has to be left out without a trace: the public website has no photos, no books and no scan.
- **The address says what is open**: the tab, the plan, the problem, the page of a book. Components read it with `useParams` and change it with `useNavigate`, so that every view can be linked to and the back button works.
- **Data** is loaded with `use(loadGuide(car))`. `perCar` keeps what was loaded.
- **3D scenes** are classes in `src/viewer` that own their canvas and draw only when something has changed. A page creates one in an effect and disposes of it in the clean-up, which has to free everything: geometries, textures, listeners, the WebGL context. What the interface shows of a scene is in a small zustand store of its own, `viewer.state`. Components read that store and call the scene's methods, never the other way round.
- **What lies over a scene** says so with `useCover(edge)`, so that the model keeps clear of panels and names keep clear of buttons.
- **Styles** are CSS modules beside their components. `src/styles/base.css` has the colours, the sizes and how plain elements look. Up to 700 px wide is a phone.

## Another car

1. `cars/<id>/car.json` describes it, as `cars/1983-gt-coupe/car.json` does. The id is its address on the website.
2. Its models, and what else there is to say, go through the scripts in `tools` with `CAR=<id>` in front. They write `web/public/cars/<id>`.
3. The website lists it by itself, with the pages that it has the data for.
