# The running car

The worker calculates pressure, motion and sound from the same car. Disconnect a plug lead and the cylinder misses a firing stroke. The crank slows under load and unburnt fuel reaches the exhaust. Both the instrument readings and the sounds follow from those changes.

**A fault changes a physical input.** Change the gap, opening, pressure or other quantity in `Faults`. Let the model produce the noise, jerk or loss of power. Document the source or estimate beside each approximation.

## How it is put together

| File | What |
| --- | --- |
| `types.ts` | what the modules tell each other. SI units. Angles of the engine in degrees of the crankshaft, 0 to 720, 0 where cylinder 1 should fire |
| `machine.ts` | assembles one version, advances the parts in order and applies changes to the fault settings |
| `cars.ts` | mass, gearing, tyres, steering and suspension by version |
| `mounts.ts` | motion of the engine and gearbox under torque |
| `road.ts`, `scenery.ts` | the 15.33 km route on RP 72 and 106-10 through Saldungaray, road normals, roadside layout and collisions. `../../../tools/land` smooths OpenStreetMap geometry and Copernicus heights for both the tyres and the viewer |
| `sight.ts` | packs instrument and gas readings into a row, interpolates rows and keeps recent cycles |
| `gas.ts` | the gases and their flow through an opening |
| `builds.ts` | bore, compression ratio, runners and exhaust dimensions by engine and year |
| `pipes.ts`, `cylinder.ts`, `valves.ts`, `flame.ts`, `crank.ts`, `engine.ts` | the engine as a machine that breathes and burns |
| `ignition.ts`, `electrics.ts` | coil, breaker, distributor, leads, plugs, battery, starter, alternator, regulator, everything that wants current |
| `carburettor.ts`, `petrol.ts` | four carburettor configurations, tank, pump, filter, bowl, and the petrol on the walls of the manifold |
| `belt.ts`, `oil.ts`, `cooling.ts`, `noises.ts` | timing belt, oil and lash adjusters, water and thermostat, what is struck, and how it rings |
| `drivetrain.ts`, `tyre.ts`, `car.ts` | clutch, gears, shafts, differential, tyres with their air, springs, dampers, brakes and steering |
| `rigid.ts`, `shell.ts` | the body as a mass that turns freely in space, and what happens when it touches the ground or a thing |
| `skin.ts`, `skin.json` | some 340 points of the skin of the coupé and the saloon, measured on the models by `../../../tools/skin.py`, how much each holds before it is crushed, and the grid of displacements that the picture gets |
| `solid.ts` | stiff bodies and how they push, hold and rub on each other. All pushes of a step are solved together |
| `struck.ts`, `cow.ts`, `wreckage.ts` | what becomes of posts, trees, wires, farm gates, guard rails, stones, parked cars and a cow of twelve pieces, and which of them are close enough to matter |
| `wreck.ts` | what the picture is told about a crash: names, places, displacements, and what it was like |
| `furrows.ts` | what the body digs into soft ground where it lands and slides, as strokes for the picture |
| `trial.ts`, `stage.ts` | the crash tests: which there are, and how fast one still is at a cow that one sees too late; what stands where, and from where the car is let go |
| `places.ts` | where one can go along the road, for the page, which doesn't load the road before |
| `clatter.ts` | glass, wood, wires and heavy bodies, each of which rings once |
| `horns.ts` | the two horns behind the grille |
| `flasher.ts`, `dash.ts` | the can with the hot wire that makes the turn signals flash, and what one hears from behind the dashboard: its contact and the wipers |
| `rolling.ts` | the sound of rubber on the road, of a sliding or flat tyre, of stones, and of the air around the body |
| `memory.ts` | keeps what parts of the machine are like at a moment, to make them so again |
| `succession.ts` | puts another version in the place of one that is under way: where that is, as fast, in the same gear, with an engine that has been turning at that speed for a quarter of a second already |
| `bench/` | scripts that run it without a browser and print what it does: `node run.mjs src/sim/bench/<name>.ts` in `web/` |

## Running a car

Create a `Machine` with a version from `cars.ts`. It starts stationary, warm and switched off. Pass a temperature in kelvins as `start` for a cold start. The driver in `../running/driver.ts` can manage the key, choke, pedals and gears. Call its `step(machine.dt)` before each machine step. The worker in `../running/car.worker.ts` sends sound and instrument readings to the page.

One step writes one sample of all thirteen voices, in Pa at one metre. At 48 kHz the electrics advance every eight samples and the oil and cooling every 240. The body advances at 800 Hz. The crank, valves, spark and gas advance every sample. Reuse the buffers from `makeVoices` and keep allocations out of the sample loop. The whole car has a budget of 0.35 seconds per simulated second on the development Mac, including about 0.2 seconds for the engine.

`machine.change({ deadPlug: [true] })` disconnects the first plug. Each call replaces the entire fault list. Pass `{}` to repair the car. The shared object keeps its identity so that existing parts see the change. A repair leaves accumulated state such as heat and unburnt petrol in place.

## Checking a change

Run these from `web`. The Playwright tests use plain TypeScript and need no page.

```sh
npx playwright test sim
node run.mjs src/sim/bench/fingerprint.ts > before.txt
# Repeat after editing on the same machine and Node version.
node run.mjs src/sim/bench/fingerprint.ts > after.txt
cmp before.txt after.txt
node run.mjs src/sim/bench/machine-speed.ts
```

Each of the 340 lines hashes a tenth of a second of raw Float32 samples in `VOICES` order followed by one complete `look` row. Ten runs cover three versions, warm and cold starting, idle, throttle blips, 31 faults in groups and a stretch of the route at 48 and 24 kHz. Compare each rate with its own baseline. The first different line identifies the case and time. This check covers the published values at their output precision. Internal doubles and instrument values between readings can change without appearing in the digest.

The timing bench runs the SP5 in neutral, first at idle and then at 35% pedal. It reports rpm just before each timed interval. The second reading can exceed 7000 rpm. Use `speed.ts` for an engine held at 5000 rpm.

## What the benches measure

Run `node run.mjs src/sim/bench/<name>.ts`. Optional arguments are in the file headers.

| Question | Benches |
| --- | --- |
| Does it take the pedal without a hole, and what goes bang? | `pedal` steps through the way of the pedal for every carburettor. `pedal-up` lets go of it, after a push, in neutral and at a hard stop. `bangs` tells how strong and how loud each burn in the pipes is. |
| How does an engine behave at a prescribed speed? | `dyno`, `cranking`, `idle`, `faults`, `speed` use the fixtures in `simple.ts`. |
| Does the car start, idle and recover from faults? | `starting` isolates the choke. `cold`, `idle-stop`, `machine`, `change` and `half-rate` use the complete car. |
| Does a part agree with its reference? | `flow`, `belt`, `carburettor`, `petrol`, `ignition`, `electrics`, `flasher`, `oil`, `cooling` and `tyre`. |
| Does the car follow the road? | `driver` uses the full machine. `straight` lets it go on with nobody steering, and gives the wheel a push. `road` checks the surface and lap. `driving`, `driving-faults` and `driving-speed` isolate the chassis. |
| Does a crash go as it does in life? | `crash` lets the car go into walls, poles, trees, a cow, a parked car, a fence and a guard rail, and prints speed, force, crush and what gives way beside what laboratories report. `crash drives 1 200` drives off the road blindly two hundred times and looks for energy that comes from nowhere. |
| How loud is it at the wheel? | `inside` gives dB(A) at steady speeds, and what of it comes from where. |
| What reaches the ear? | `listen` measures the engine alone. `noises` compares its spectrum with that of a recorded engine, where `mine/noise/idle-bands.json` has one, at 128 Pa full scale. `record` writes individual voices at 20 Pa full scale. All share `wave.ts`. Give them an output folder outside the project. |

## Engine readings

Ford's figures come from the manuals indexed in `docs/specs.json`. Each cell gives the simulation first and the reference second. A blank reference means that no separate SP value was found. The 5% regression checks use the recorded simulation readings at the stated speeds.

| Measurement | 2.0 | 2.3 | 2.3 SP |
| --- | --- | --- | --- |
| Cranking at 180 rpm, bar gauge | 8.95 / 8.3 ± 1 | 10.58 / 10 ± 1 | 10.14 / |
| Vacuum at 750 rpm, kPa | 53.31 / 50.8–57.6 | 58.36 / 54.2–61.0 | 55.81 / |
| Power at Ford rated speed, kW | 55.24 / 54 at 5000 | 75.12 / 74 at 5000 | 78.64 / 84 at 5500 |
| Peak torque, Nm at rpm | 127.1 at 2750 / 129 at 3000 | 163.3 at 3750 / 167 at 3500 | 174.6 at 3750 / 177 at 3500 |

The SP peaks at 79.7 kW at 5000 rpm on the 250 rpm sweep. At 5500 rpm it falls about 6.4% short of Ford's rating. The cranking test uses the early compression ratios with the other three plugs removed. Both standard engines fall within the workshop tolerance.

## Road readings

Each cell gives the old flat model, the spatial model and the Corsa reference, in that order. The bench interpolates Ford's torque figures, estimates payload and shifts only through fourth. Its launch now uses mean rear speed, since a single tyre can spin. Early casing grip and sliding losses were refitted against these same stops. Small changes in acceleration and top speed remain, including slightly larger top speed errors for the L and SP5.

| Car and issue | 0–100 km/h, s | Standing km, s | Top speed, km/h | Stop from 100 km/h, m |
| --- | --- | --- | --- | --- |
| 1974 L, 586 | 18.38 / 18.36 / 18.4 | 38.93 / 38.93 / 38.2 | 148.93 / 148.98 / 147.79 | 59.99 / 57.78 / 58.48 |
| 1974 GXL, 444 | 12.91 / 12.89 / 12.1 | 34.65 / 34.65 / 33.2 | 164.40 / 164.41 / 161.66 | 59.95 / 57.77 / 58.6 |
| 1975 GT, 467 | 12.66 / 12.66 / 12 | 34.32 / 34.34 / 33.4 | 167.61 / 167.61 / 173.73 | 60.07 / 57.86 / 58.5 |
| 1979 GT SP, 730 | 11.15 / 11.15 / 10.54 | 33.27 / 33.29 / 32.67 | 174.01 / 174.03 / 175.48 | 57.31 / 55.33 / 55.3 |
| 1982 Ghia S, 841 | 11.97 / 11.97 / 12.75 | 33.88 / 33.90 / 33.98 | 165.94 / 166.03 / 165.5 | 50.34 / 50.29 / 47.9 |
| 1983 GT SP5, 914 | 11.00 / 10.99 / 10.84 | 33.30 / 33.32 / 33.36 | 169.18 / 169.26 / 164.7 | 46.17 / 46.08 / 45.5 |

| Other check | Before | After |
| --- | --- | --- |
| Full machine, driver to 100 km/h | 12.2 s | 12.2 s |
| Station at 430.7 s after crossing the start at 20 m | 53 m | 50 m |
| Sound / worn damper vertical RMS | 0.009 / 0.049 m/s | 0.009 / 0.049 m/s |
| Soft front tyre drift | 0.199 m | 0.293 m |
| Worn clutch slip | 781.66 rad/s | 781.67 rad/s |
| 200 kPa, 3 kN, rolling coefficient / estimated peak | 0.01430 / 2193 N | 0.01430 / 2346 N |
| Simulation tests | 8 passed | 15 passed |
| 48 kHz idle / 35% throttle, seconds per second | 0.325 / 0.347 | 0.319 / 0.305 |

Both laps in the table used the former 6 km circuit. Timing varies with other work on the Mac, including a run at 0.357 / 0.363 s. The warmed chassis alone used about 0.47 microseconds per sample.

On the 15.33 km Saldungaray route, `node run.mjs src/sim/bench/driver.ts ar-1983-gt-sp5-coupe 1180` took the full machine over both railway crossings, across the concrete ford and past the start at 20 m again between 1096 and 1101 s. The chassis bench in `road.ts` used an estimated torque curve and took 1084 s, with a peak deviation of 0.67 m from the lane centre. At quarter-metre intervals, the tyre contact height and the height from road coordinates agreed to 0.14 mm. The roughness spectrum at 0.1 cycles/m was 116 × 10⁻⁶ m³, between the ISO 8608 B and C reference levels.

## Loudness at the wheel

`inside.ts` drives the SP5 at steady speeds and adds up what gets through the sheets (`running/muffles.ts`), in dB(A).

| Speed | At the wheel | Loudest |
| --- | --- | --- |
| idling | 53 | intake 51 |
| 50 km/h in third | 62 | road 57 |
| 80 km/h in fourth | 67 | road and air 62 each |
| 100 km/h in fifth | 71 | air 67, road 65, exhaust 63 |
| 120 km/h in fifth | 74 | air 72, road 67 |

The sources are set so that the car passes as loudly as those of its time did, and the losses so that the sum is what road tests of similar cars gave inside. Both are estimates.

## Handling and impacts

Run `body.ts` for these SP5 fixtures. The skidpad holds 16 m/s through the centre of gravity and averages the last half second, including change in lateral velocity at the limit. These are comparisons with similar cars, not measurements of this Taunus.

| Manoeuvre | Reading | Comparison |
| --- | --- | --- |
| Steady circle | 1.52°/g at 0.40 g | [Gillespie, p. 4](https://downloads.regulations.gov/CPSC-2009-0087-0707/attachment_3.pdf), 1–2°/g for sports cars |
| Saturated turn | 0.72 g | [1979 Ford comparison, p. 7](https://s3.amazonaws.com/amv-prod-cad-assets/files/1979-ford-mustang-vs-capri1979-ford-mustang-vs-capri-aug-1978.pdf), 0.69 g |
| Two-second steering sine | 2.61 m across | Peak roll 2.2° |
| Right rear on gravel | 44.1 rad/s faster than left | Open differential |
| Abrupt 140 mm kerb | 65 kN peak left front | Ideal step exaggerates peak force |
| Synthetic crest at 32 m/s | 1.20 s unloaded | Includes any bounce after landing |
| Bridge parapet at 16 m/s | 0.6 m permanent set | Coolant leaks and fan belt stops |
| Rail / bridge joint | 0.028 / 0.020 Pa | Peak of body voice alone |

[Measured Vehicle Inertial Parameters, figures 7–9](https://static.nhtsa.gov/nhtsa/downloads/NRD/Research/pre-2026/sae1999-01-1336.pdf) gives light passenger car data. Multiply mass by 0.65 times half track squared for roll, and by 0.86 and 0.94 times half wheelbase squared for pitch and yaw. At 1130 kg these give about 372, 1615 and 1765 kg m². The shell excludes the 158 kg moving on the springs from roll and pitch. Products of inertia and gyroscopic coupling to the spinning engine are neglected. The rear four links constrain the axle to bounce and roll, with estimated roll centre and beam inertia. The front ball joint arcs use the measured pivots. Link compliance, camber thrust and the friction ellipse are estimates.

[Vehicle Crash Mechanics, section 7.11 and tables 7.14–15](https://roadsafellc.com/NCHRP22-24/Literature/Papers/Vehicle_Crash_Mechanics.pdf) describes the 1970s CRASH3 categories and later Ford barrier tests, in which the force of a nose grows in a straight line with its crush. The skin follows that idea point by point, a little softer than those later cars.

A point holds so many newtons, then gives way for good and springs back by 11 mm. What presses on it takes along what is around it and pays for that. So a crash can only take energy out of a car, never add any, whatever it hits and however deep. `tests/crash.spec.ts` holds it to that, and to these figures:

| Crash | Reading | Comparison |
| --- | --- | --- |
| Wall at 50 km/h | 0.64 m after 72 ms, comes back with a tenth of its speed | 23 inches (0.58 m) on average for mid-size cars at 31 mph, section 1.9.5 of the same book |
| Pole of 0.28 m at 48 km/h | 0.67 m | A little more than against a wall |
| Pole into the door at 29 km/h | 0.42 m | |
| Guard rail at 100 km/h and 25° | goes on at 72 km/h, away from it at 9° | Rails have to lead a car back at less than about 14° |
| Tree of 0.15 m at 80 km/h | breaks, 5 km/h lost | |
| Tree of 0.40 m at 60 km/h | 0.66 m, and it stands | |
| Wire fence at 30 and at 80 km/h | is held at 30, goes through at 80 and is 14 km/h slower | |
| 40 % of the nose against a wall at 56 km/h | 0.82 m on that side, turns by 40° | |
| Cow of 500 kg at 100 km/h | a quarter of the speed lost, windscreen burst, over the roof | Momentum gives 29 % if she went along. The road safety agency of Argentina [describes the same course](https://argentina.gob.ar/sites/default/files/2021/05/ansv_ov_investigacion_aplicada_atropello_animales.pdf): legs first, then the body on the hood and against the windscreen |

Strengths of posts, trunks, wires, soil and joints are estimates from their size and the usual figures for their material, and so are those of the sides and the roof. No crash test of a Taunus was found. The model cannot predict injury or reconstruct a real crash.

The viewer and collision index call the same layout functions. Both sound and position have a shared contract with the worker. The body voice plays at the existing road source and the angles interpolate on their shortest arc.

Use `at(metres, -1.825)` from `road.ts`, then `car.put(point.x, point.z, point.heading)` to right the car. This preserves damage. The sight row transforms the model origin below and behind the centre of gravity with the full orientation.

## Running the engine alone

Construct `new Engine(build('2.3 SP', 1983), belt, ignition, carb, faults)`. Give all four the same faults object. A new engine is stationary and warm. Set `wall` (K), `carbNow.throttle`, `choke`, `temperature` (K) and `level` (m below nominal), and `ignitionNow.supply` (V) and `bridged`. For each sound sample call `step(1 / 48000, externalNm)` once. Positive torque drives the crank. The engine steps all three accessories itself. Read `motion`, `shaft.torque` (Nm before external load), `cylinders`, and `tailpipe`, `intake`, `exhaust` (instantaneous Pa at one metre). For an ideal speed brake set `fixed` and prescribe `motion.speed` in rad/s.

From web, run `node run.mjs src/sim/bench/dyno.ts`. The sweep uses a rigid belt, Ford advance, 13.8 mass air/fuel ratio and effective throttle areas. Five settling cycles precede five measured cycles. The 250 rpm spacing limits the precision of the peak speeds. Cranking uses the early compression ratios and no fuel. The idle stop was adjusted separately for 750 rpm. The starting bench uses the working belt, ignition and carburettor with an estimated starter. Its initial metal and gas temperatures are only partly cold.

## What was fitted

The following are engineering estimates and sensitivity ranges, without flow-bench or cylinder-pressure traces to identify them independently.

- For lift near zero the discharge coefficients are 0.70 inlet and 0.71 exhaust (roughly 0.60–0.75). A falling coefficient accounts for port limitation at greater lift. The stand-in carburettors have effective full-open areas of 350, 770 and 970 mm² before the idle bypass.
- The SP cam has 3.2% more duration (tried 2–6%) and an exhaust centre 6 crank degrees earlier. The photographed collector joins four tubes directly. The estimated production SP pairs 1 with 4 and 2 with 3, with secondary lengths tried between 0.17 and 0.32 m. The current model uses 0.39 and 0.423 m from `cars/fitted/engine/exhausts.json`. The short cast branches, baffle losses, free volumes, wall temperatures and heat conductances are estimated. The remote filter uses a longer, lossier inlet.
- The turbulence multiplier grows from about 3 at idle to 25 at 5000 rpm, with ±13% cycle variation. This substitutes for measured charge motion. The end-gas exponent is 0.218 (roughly 0.20–0.25). The flame is a single advancing front with an approximate chamber shape. Bulk mixing, a hot-gas threshold and an estimated turbulent speed govern pipe combustion.
- The accelerator pump squirts for about half a second (estimated). Its diaphragm goes back with the pedal, so a short push squirts only a part of the stroke. As long as it went on squirting, a quick push drowned every one of the engines.
- Friction includes a 75 kPa constant term (50–90 kPa), a quadratic piston-speed coefficient of 155 Pa/(m/s)² (150–210), and a fan taking about 1.15 kW at 5000 rpm. The effective ring gap is 0.34 mm² (tried 0.13–0.34). An earlier fit used 0.125 s at 320 K and an estimated 8 K temperature scale. The current wall film in `petrol.ts` takes 3 s at 283 K and about 0.66 s at 320 K, halving every 17 K (estimated).

## Limits of the comparison

The pipes use staggered pressure and momentum with first-order upwind transport. They neglect kinetic energy in the thermal balance and limit face speeds to 350 m/s. Strong shocks, high harmonics and absolute sound levels need validation. Collector temperatures run high with retarded ignition. Continuous combustion counts as one event until 5 ms pass without heat release. A 5 J threshold rejects small kernels. Counts measure heat release, not necessarily distinct audible bangs.

An advanced cam can improve low-speed filling by closing the inlet earlier. In this model even a tooth early can raise brake torque despite heavy knock. The model omits damage and extra heat lost during knock. At 40° retard the flame normally finishes before overlap. Far greater errors can light the inlet. The throttle can choke at idle, almost completely isolating the intake recording from firing pulses. Only `listen.ts` normalises each WAV separately. Spectrum readings use the original pressures.

The regression tests observe a drop in vacuum with a dead plug, a stopped crank after a belt break and exhaust combustion with 50° of retard. At half tyre pressure the same vertical load pushes the hub farther down. The suspension rates, acoustic coupling, combustion thresholds and tyre carcass properties remain estimates.

## Rules

- Code as in the rest of the site: plain English names, full sentences as comments where they say why, no abbreviations but those of the trade, no brand names but Ford's and those that its catalogue has. `npx tsc --noEmit -p .` and `npx oxlint src/sim` are clean.
- A number stands once, with its unit and its origin: a page of Ford's (`docs/`), a measured model (`cars/1983-gt-coupe/models/`), a paper, or an estimate, which says so.
- No package is added. The simulation core is independent of the DOM and three.js. Integration benches can use the driver from the worker.
- Keep shared state changes explicit. For example, a port transfers mass and energy between two volumes. Use the interfaces in `types.ts` for parts that a bench replaces with a stand-in.
- Chance comes from a generator with a seed, so that a bench gives the same twice.
