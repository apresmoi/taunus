# Where does that noise come from?

## One fixed mic and one that moves

Take `PLAN.md` from `cars/<id>/noise` to the car. Copy `runs-next.json` beside it, give the two files for each run and leave unused pairs blank. Paths start with `$AUDIO`, `$ORIGINALS`, `$PRIVATE` or `$RESULTS` from `tools/places.py`, or are relative to the config. From this folder, with numpy, scipy and soundfile installed, run

    noise=$(python -c 'import sys; sys.path.append(".."); from places import NOISE; print(NOISE)')
    python runs.py "$noise/runs-next.json"
    python runs.py "$noise/runs-20261224.json"
    python simulate_runs.py /tmp/taunus-pairs 1 2 3
    python -B plan.py
    python -B test_runs.py

The first command writes model/noise-runs/noise.json. The second uses both starts of the old fender recordings and writes model/noise-runs/dec24/noise.json. The other commands test synthetic WAVs, reproduce the order in the plan and run quick checks. Use a fresh temporary folder for the simulation. It reuses fixed.wav and moving.wav there.

### Recording details

- Use one continuous 48 kHz mono WAV per mic per run, 12 seconds to 20 minutes. If the engine died, the longest stretch that it ran is used. Leave gain, processing and mic direction alone. Start both before the clicks. Keep both click groups within the first 36 seconds and repeat both within the last 36 seconds. If you take longer to set up, start recording later or leave more time at the end before the final clicks.
- Give every run a different `id`. Write what changed in `notes`. For belt tests copy run 11 with fresh IDs, a warm control and one `"belt_off": "steering"` or `"belt_off": "ac"` per test.
- Check the actual mic openings in the photos. Update `position` if different. The template uses **metres**, in the car's frame (+X driver, +Y up, +Z forward). Divide the plan numbers by 100. If calibration uses a different separation than recording, give `click_distance` in metres, as in the low runs. Optional `speed` is the sound speed in m/s, default 346.
- All times are seconds in the fixed file. Optional `running` gives [start, stop] and `calm` gives [start, end] of steady idle. Use these for unusual sequences. With no usable clicks you need a separately measured `clock` and `between` as in runs-20261224.json. Check `rejected` for skipped pairs. A pair with both file names blank is ignored.

### How to read the result

1. Check `runs`. The moving recorder's sample at fixed time t is 48000 × t + `offset` + `drift` × t. The two click directions cancel travel time. Repeating the pair gives the drift. `checks` compares the apparent mic spacing with the recorded one. Above 15 cm error the pair is rejected. With only opening clicks, the engine correlation in sound.py must give a clear drift.
2. `engine` has start and stop of sustained low sound, rpm every 0.1 s from `fromSeconds`, and the median, standard deviation and middle 90% of speed near idle. The tracker follows the firing tone and its harmonics. It can mistake an overtone for double speed. Idle statistics exclude revs, brief crossings and excursions beyond 17% of the reference idle. Inspect the full series for stalls and hunting.
3. `firings` compares four 220–600 Hz pulses per 720°. `relativeDb` compares each slot to the cycle median. `nextDegrees` measures the gap to the next peak, normally near 180°. `balance` combines clear runs with belts on. A slot must be down over 3 dB and consistently quiet in at least two runs to be flagged there. A quiet pulse can also mean shielding or a different acoustic path. Sound cannot establish compression or power. Firing order is 1-3-4-2, but any of the four can come first. Only supply the optional top-level `first_cylinder` if an independent ignition reference identifies the first reported firing slot.
4. Look in `noises`. Each `events` entry gives the run, frequency band, levels in dB relative to digital full scale [fixed, moving], and `delay` in samples, positive when the moving mic hears it later. Null means timing was unreliable. Cross spectra are averaged over bursts, subtracting nearby background at idle. Sharp isolated clicks also use the first detectable wave. Independent subsets check whether the peak repeats. A steady whistle can be matched by frequency or multiples of shaft speed, but its repeating wave gives ambiguous delays.
5. The fixed mic's loudness in four bands aligns cycles at different speeds. Zero is a broad high-frequency rise in the first run. `patternMatch` measures agreement with that pattern. Matching uses angle and spectral shape at idle, time relative to start or stop and spectral shape for single events. A louder high-rpm stretch supplies a possible throttle roar. Several sources can overlap there. Old names are guesses based on the December pattern. Other peaks get new IDs. A single observation may be a bird or a tool. If the main hiss changes, the whole angle numbering can shift.
6. `baselines` counts distinct mic pairs with usable delays. Repeated positions count only once, using the clearest timing. Only interpret a 3D spot with several well-separated positions. `bestPoint` is the best sample on a part. `spreadCm` is one standard deviation along each axis. `radius68Cm` and `radius95Cm` enclose those percentages of model weight around the best point. Separate peaks can put the mean in empty air. `parts` sums surface weights by group and node. Large parts get more weight. Shares below half a unit in the last decimal place are omitted. They measure where sound may radiate, not the chance that a part is faulty.
7. `belts` compares idle sounds with both mics in the same places and speed within 9%. `disappeared` means detected only with the belt on. `quieter` needs a fall greater than 5 dB at both mics. Repeat a change to rule out temperature, gain, masking and a missed match.

### What went into the estimate

plan.py uses the six old centres converted with cars/<id>/models/frame.py plus the centres of suspect parts. It simulates errors in the source and mic positions and missed pairs, more often underneath and behind the bumper. For each fixed position it adds the next stand that most reduces the expected squared error of a local range-difference fit. The fixed choice favours good early runs. This tests a short list of practical positions. Clearance uses conservative part boxes, with at least 20 cm in the model to leave room for placement error. Real clearances take priority.

car.py reads the car's published models, including internal and lower parts. It samples triangle area in the engine and gearbox region, X ±0.72, Y 0.11–1.00, Z 0.56–1.96 metres. The model shows the hood shut so it is excluded. A missed direct path, a bad match and a shared delay at the fixed mic each have a place in the fit. The model allows for 2.5 cm mic uncertainty, clock errors and 2.5% speed uncertainty. Loudness ratios have weak weight because the engine blocks sound. A common reflection or vibration carried by metal can still move the best spot well outside the stated range.

### Tests and limits

Four sets of twelve synthetic pairs (seeds 1 to 4), using the first places of PLAN.md in order. Each 42 s pair has its own speed, offset and drift, clicks at both ends, idle and a run up to 1900 rpm. The six named sources plus an extra tick at the steering pulley have wall and ground echoes, a reverberation tail and occasional blocked paths. Mic errors have a typical length of 2–3 cm. The score is distance to the best surface point, including poorly constrained guesses.

| Runs | Sources timed | Median 3D error | 90th percentile | Worst | Inside model's 68% radius |
| --- | --- | --- | --- | --- | --- |
| 2 | 28/28 | 32.2 cm | 79.5 cm | 96.8 cm | 21/28 |
| 3 | 28/28 | 16.5 cm | 79.3 cm | 96.8 cm | 21/28 |
| 4 | 28/28 | 8.4 cm | 41.3 cm | 97.3 cm | 23/28 |
| 6 | 28/28 | 4.4 cm | 27.8 cm | 61.9 cm | 23/28 |
| 12 | 28/28 | 3.5 cm | 9.1 cm | 55.7 cm | 23/28 |

With 12 runs the six familiar sounds were within 15 cm, and half of them within 3 cm. The extra tick missed by half a metre once. Unknown ticks are scored using the most frequently matched group near their expected angle, once per source. Extra detections are possible. These are small, controlled tests with strong sounds. They do not establish accuracy in the real bay.

Across the 48 pairs the clock missed by about a sample during the engine run, idle speed by less than 20 rpm. The deliberately quieter third pulse was flagged in all of them. A separate matched control test removes the extra tick and checks it is reported missing. Each score in the simulation's own files lists error in cm, 68% radius in cm and number of usable pairs.

For 24 December, the old clock estimates, engine windows and calm spans were supplied. Mic positions were converted with cars/<id>/models/frame.py. There are two starts but only one mic placement. Both show idle peaks around 30°, 390° and 510°. The regular knock reached the driver's side 39–40 samples earlier. The starter delays disagree, the left tick and roar have no reliable delay, and the hiss has only one usable timing. There is no credible 3D fix from this pair. Median idle estimates were 894 and 839 rpm. No firing slot was consistently quieter. This cannot rule out a weak cylinder.

## Original method with a phone and two fender mics

`locate.py` finds the source of engine noises from recordings made with microphones at known positions in the 3D model.

    python locate.py "$noise/recording-20261224.json"      # the first recording, without reference clicks
    python locate.py "$noise/recording-next.json"          # template for the next one: fill in the file names and times
    python simulate.py /tmp/test 1 2 3            # checks the tool on made-up recordings with known truth

Needs Python with numpy, scipy and soundfile, plus ffmpeg to read the phone's video and to write the excerpts.
It uses up to 1.5 GB of memory and takes 2-3 minutes for a 5 minute recording.

### How to record with the phone

1. Clip the two wireless mics to the inner fenders and put the phone on its tripod above the engine. Start all three
   recordings and leave everything where it is until the end.
2. In a quiet moment, make 5 sharp clicks about 1 second apart (two spanners, not too hard) at each of these spots, in this
   order. Wait at least 3 seconds between spots.
   beside the left mic - beside the right mic - beside the phone - on the brown hex bolt of the air filter lid - on the radiator cap
   Stay within 3 cm of the spot and do not touch the mics.
3. Start the engine. Let it idle for at least 40 seconds, open the throttle a few times, let it idle again, switch it off.
4. If you can, repeat the clicks at the end.

If a mic or the phone sits somewhere else than on 24 December, its `position` in the config must change too.

### Phone config

| Field | Meaning |
| --- | --- |
| `recorders` | One entry per device: `file` (sound or video) and `position`, or `channels` with a name and position each. Optional `start` (sample at time 0), `drift` (surplus samples per second) and `drift_zero`. Without `start` the recordings are lined up automatically. |
| `master` | The recorder whose clock is used. All times are seconds in its file. |
| `metres_per_unit`, `scale_error` | Size of one model unit, and how wrong that may be (0.03 = 3%). |
| `references`, `clicks` | Known spots with their 3D `position`, in the order they were clicked. A `time` helps if groups are missed. `clicks.between` limits the search. |
| `clock_offsets` | Only without references: estimated clock differences with errors, as one or more weighted scenarios. |
| `engine` | `calm` is a steady stretch at idle (needed). `running` lists when the engine runs (found automatically if left out). `idle_rpm` defaults to 600-1200. |
| `noises` | See below. |
| `model`, `parts`, `output` | The .glb, the part of each of its triangles, and the folder for the results. |

Every noise has an `id` and a way to time it (`how`):

* `single`: one-off sounds at the given `times`.
* `knock`: a sound with the same waveform every cycle. Needs `angle` (where in the cycle, 0-720 degrees), `band` and `spans`.
* `hiss`: a burst of fresh noise every cycle, such as escaping gas. Also needs `reference`, the mic closest to it.
* `given`: arrival times read off by hand in `delays`, as `{mic: [samples, error]}` with the clock offsets already removed.
* `none`: not timed. The map is then equally pale everywhere.

`excerpt` describes the sound clip: `spans`, `band`, and optionally `gate` (dB by which the time between repetitions is turned
down) with `open` (seconds around each repetition that stay loud), `pause` and `times`.
Everything else in a noise (name, description, evidence and so on) is copied to the results.

### Phone results

`noise.json` holds the clocks, `checks` (how far each known click is placed from its true spot when only the *other* clicks
are used), `engineSpeed` (rpm every 0.1 s) and `noises`. Per noise:

* `position.leftRight`: most likely x with the range that holds two thirds of the probability. `spreadCm` is the spread in
  x (left-right), y (height) and z (front-back). `surfaceShare68` is the share of the surface needed to hold 68% of the probability.
* `parts`: `score` is how well the best spot on that part explains the arrival times, 1 being as good as anywhere.
  Several parts can score 1. `share` is the part's share of the probability, so large parts get more. Hidden parts are not in the model.
* `heat`: a file with one byte per vertex of the .glb, in the file's own order. The best point is bright only if the noise is
  well located: the larger the area that fits, the lower the peak. `audio`: the excerpt.

### How good is it?

Five made-up recordings with echoes, blocked paths, drifting clocks, a scale 2% off and spots 1 cm off gave:

| | Off by |
| --- | --- |
| Clocks, over the whole recording | at most 3.3 samples (2.4 cm of path) |
| Hidden hiss, left-right / nearest surface point | 1-4 cm / 5-11 cm |
| Hidden knock, left-right / nearest surface point | 2-3 cm / 8-16 cm |
| Weak hidden roar, left-right / nearest surface point | 3-9 cm / 13-20 cm (it claims 15-34 cm) |
| Known clicks placed from the other clicks, left-right / in space | 0-15 cm / 10-23 cm |

Left-right is always the best direction, because the two fender mics are furthest apart. Height is the worst.
The engine speed was right within 30 rpm at idle, but read double during revving in one of the five.
The tool warns if the phone's two channels seem to be swapped: which end is which channel is an assumption so far.

### How it works

Sound needs about 3 ms per metre, so a noise reaches each mic at a slightly different moment. One sample is 7 mm of path.

1. **One clock.** The recordings are lined up by loudness. The drift comes from the engine: its correlation between two mics
   only adds up over minutes with the right drift. The clicks at known spots then fix the constant offsets, the exact scale
   of the model and small errors in the click positions.
2. **First arrivals.** Echoes always travel further than the direct sound, so only the first motion counts. For knocks, hundreds
   of cycles are lined up and averaged first. For hiss, each mic is compared with the one nearest the source.
3. **Position.** For every point of the model the program works out how well it explains the arrival times, averaging over the
   uncertainty of the clocks and the scale, and over the chance that one mic missed the direct sound.

## The recordings of 26 December 2026

A phone filmed the engine from the open hood while two microphones recorded it, one of which went from place to place, and the
needle of a vacuum gauge moved in the picture. `cars/<id>/noise/dec26` has what was written for these recordings alone.
