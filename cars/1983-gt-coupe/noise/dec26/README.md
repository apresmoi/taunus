# The recordings of 26 December 2026

These scripts are for one afternoon: four phone videos, eight microphone files, and the marks that somebody read off them. From
the project root, with the noise Python environment, OpenCV, numba, matplotlib and ffmpeg installed, run

    tools/heavy --light python cars/1983-gt-coupe/noise/dec26/run.py       the clocks, the places, the noises, starts and stops, in three minutes
    python -B cars/1983-gt-coupe/noise/dec26/test.py                       quick checks
    python cars/1983-gt-coupe/noise/dec26/spark.py                         only the timing against the spark
    python cars/1983-gt-coupe/noise/dec26/pictures.py                      what the findings show, for cars/1983-gt-coupe/inspection/recordings.json
    python cars/1983-gt-coupe/noise/dec26/suspects.py                      how surely the next recording will name the part, see ../PLAN.md

run.py writes places.json, noise.json and report.md into model/noise-runs/20261226, which Git ignores like everything else there.

It reads the original recordings and the first-look alignment, camera solutions and snap candidates. Keep those inputs, the marks and all outputs private. No gauge data is used. The working directory under model/noise-runs/20261226/work holds decoded audio and intermediate results. Its ph*.wav and track*.npy files assume unchanged source files and first-look alignment. Delete those caches to force decoding and recomputation of the independent check.

The optional owner-places.json supplies a partial places map. The website writes it: `/1983-gt-coupe/microphones`. Each key is fixed, battery, cowl, crossbar, corner, exhaust or bumper. Each value has at (a surface point in car metres), facing (outward unit normal) and optionally saved. The prior for the capsule is 15 mm out from the mark with 28 mm scatter per axis. The same file can be updated between runs. In places.json, ownerUsed records the input snapshot. Each fitted place gives at and facing for the placement page, capsule for the acoustic model, prior for the original estimate and checkOwner for a disagreement over 5 cm. Unmarked normals are approximate. The bumper has no accepted direct arrivals and retains its prior.

## Checking alignment

- Phone seconds equal start plus DJI seconds times (1 + drift). Multiply drift by a million for ppm. Phone L and R share one clock. The six phone entries give L and R in the car frame. The first camera uses the third pose as a substitute. The fitted phoneLocal openings are shared in camera coordinates.
- Hand positions in snaps.py are manual readings in a 256 × 144 picture. Depth is approximate from apparent size. Directions have about 34 mm transverse error. Visible mic priors use the camera rays through the ledges at about 83 cm, the cowl lip at 93 cm, the crossbar at 78 cm and a wider range down the corner ray. The last two priors use the passenger rail and bumper geometry. The order was tested both ways. firstFitCosts compares robust losses, not probabilities.
- The first main wave is traced from a short rise in power. A quieter finger slide can precede it. The joint fit uses travel differences, a soft loss for timing, geometric priors and one speed near 349 m/s. SLOPE contains measured residual drift in samples/s on the first-look clock. The rates came from shifting one-second engine correlations to maximise the fourth power of the stacked response over fixed stretches. The two halves gave a check on the rate uncertainty. The moving channel in video 4 has much shorter stretches. Its rate is less certain.
- Per snap, roughDelays, residual, use and heldOut are ordered R minus L, fixed minus L, moving minus L. Zero in use excludes that difference. A discrepancy over 12 samples rejects a strike after masking doubtful paths at the last two stands. nonSnaps lists weak or spurious candidate seconds. db follows L, R, fixed, moving. A rejected strike's xyz can simply be its starting guess.
- fit summarises complete accepted strikes. Five folds leave out every fifth snap in turn. visibleHeldOut predicts the omitted arrivals from the picture and hand size alone. Its errors include hand depth, camera and onset errors. foldClockMaxChange is the largest shift between refits at the file ends. clockSdAtEnds gives approximate local one-sigma uncertainties in samples, rows for first and last engine times and columns for fixed and moving. These depend on the priors and omit systematic errors. engineCheck gives [residual shift in samples, correlation] for fixed minus L, moving minus L and moving minus fixed relative to early video 3. After moving the mic only fixed minus L is comparable. After tilting the phone the reference changes to 175–233 s of video 4. This checks drift on independent sounds but cannot rule out a common bias.

## Reading the engine results

- All times in noise.json are phone seconds within video 1 to 4 in file order. episodes lists all clunks, approximate cranking durations from the spectrogram, short failed attempts and interpretations of the coast down. The key and exact starter disengagement are inaudible. runs covers selected fixed-position stretches. Its start and stop delimit the measurement window. A nearby start or stop observation is attached to that run even when outside its window. The clock object uses the two phone conversions above. A window with too little idle still has a speed trace. risingRevSeconds marks samples above 1300 rpm with a smoothed rise of 230–2600 rpm/s.
- The first template uses the battery mic to match the old angle convention. The driver's mic carries it to other stands. target is the searched angle, angle the local maximum, detected the 2.5 dB test and times the measurement windows. A missing tick still has trial windows. pairs contains six raw spectral comparisons. F and M mean fixed and moving. L and R are phone channels, limited to 10.5 kHz in the comparisons. Periodic tones have no trustworthy delay.
- wave stores the cycle stacks, first arrivals, waveform likeness and a second timing window for the knock. direct lists up to three independent lags M, L, R relative to F. For the knock the two windows must agree within 25 samples and waveform likeness must pass 0.45 at F and R. Impulse times vary the threshold and high-pass filter. pickMad gives the median absolute deviation. Only delays pooled in delays enter the surface fit. La and Ra refer to the initial phone orientation, Lb and Rb to the tilted phone. Repetitions at one stand are pooled once. The phone terms have a wider error and just over half weight. The model includes a shared fixed delay and a broad echo component.
- levelDifferencesDb gives moving minus fixed. For the hiss and driver pulse the cycle background is subtracted in power with a 1 dB minimum rise. These two maps use levels only, with a wide allowance for shielding. For sounds present with the filter removed, the air cleaner cannot be the common source and is omitted. Radii are conditional model weights around the best surface sample. They do not establish a failed component. Parts are area weighted. A null position means there was no defensible map.

For the last three moving positions, quiet() removes cycles and rising-rev samples around the snap walks. excludedCycles counts omissions from phase profiles, firing comparisons and stacks. The low-frequency rpm statistics still describe the whole interval. withoutStand reruns the knock map after dropping one moving position and all observations made there. The largest shift is a sensitivity check, independent of the model radii. The manual timing readings, hand directions and first-look rate refinements are date-specific constants, retained across reruns with new placement marks.

## Against the spark

spark.py hears the ignition: a click of a few milliseconds, most of it above 16 kHz, on the driver's side only. Single clicks stand out in the last turns before the engine rests and at the first compression of a quick restart. The times of these are read by hand, in REST and SINGLE. At idle the click is below the other noise and appears only in the average cycle, four times and always at the same angle. That it is the same click rests on its energy, which agrees band by band (clickEnergyDb), and on the stops: the clicks go on into the last turns when the engine dies by itself and are missing when it stops at once.

- Under spark in noise.json, runs gives angles as heard, in degrees on the scale of the cycle profiles. spark and hiss are where the pulse passes half and 30 percent of its height, knock where the 1.3–4.5 kHz pulse at the fixed microphone passes 30 percent. Travel to the microphones takes 1 to 2 ms and is not removed. Only the battery and exhaust stands hear the hiss directly. Elsewhere it comes late, with the echo.
- hissAfterMs and knockAfterMs are medians over the battery stands with more than 60 cycles. The manual opens the exhaust valve 64° before bottom centre. With the spark at 14° before top centre that is 130° after it, about 25 ms at idle. The angle of the spark itself has not been measured, but no ignition timing with which the engine runs would make up the difference.
- lastTurns lists the clicks of each stop in seconds before the crank rests.
- The same calculation on the recording of 24 December gave the hiss 6 to 7 ms after a click.
- Which cylinder hisses is open. The knock comes one turn after it, so the two sounds belong to a pair that fires one turn apart, 1 and 4 or 2 and 3, or both to the hissing cylinder, whose valves change over then.

## The ticks after stopping

ticks.py holds the times of the runs, taken from the peaks on the fixed microphone, and picks when each tick reaches the four channels. Arrivals that agree within 14 samples in three bands are used. All ticks are then explained by one place at once, each with its own moment, and the likelihood is softened threefold because clocks and phone position shift them all together. The engine is off, so this map also uses the microphone under the front skirt. noise.json keeps the arrivals, and publish.py colours the scan from them.

- The place holds when any stop is left out, and does not depend on where a search begins. It does not name the part. fitsBest in noise.json counts which part explains the ticks best in a hundred draws of the stops and of the errors that all ticks share. The throttle linkage, the dipstick and the distributor come out about equally often, the brake pump, the servo and the starter never.
- The runs are the same within a few milliseconds but start 0.2 to 1.1 s after the crank rests. The needle of the vacuum gauge is back at zero long before.
- The two strikes also reach the magnet microphones through the metal, about a millisecond early. They point too low and are not used for the place.
- One hard tick before three quick restarts of video 4, at 113.87, 196.09 and 367.26 s, comes from the same corner and rings alike, as far as three can tell. The softer ticks about 0.9 s before a start come from the footwell.

## At a start and after it

The clatter begins with the starter, goes on for 3 to 6 s after the engine has caught and stops at once. starts.py, paths.py, beat.py and strength.py each look at it in another way.

- **Where.** Its bursts are ragged, so no single arrival can be trusted. starts.py takes how fast the loudness rises, compares every two channels for each delay, averages that over all bursts, and adds it up at every point of the car. The source is low and behind other parts. So paths.py follows the sound round every surface of the car model with a fast marching front instead of taking a straight line. A hundred draws of the bursts, each with other errors of the clocks and the microphones, give the middle and the scatter. The best place is the starter. Video 1 is left out, because the fast ticking lies over its clatter.
- **How exact that is.** The clunk before cranking is the starter's gear jumping forward, so its place is known. It goes through the same steps, and offCm tells how far from the middle of the starter two thirds and 95 of the hundred draws lie. The clatter comes out 6 cm from it.
- **Which part.** fitsBest counts which of the parts in PARTS of maps.py explains a noise best in each draw. For the clunk it is the starter in half of them, and otherwise something beside it. So the map finds the place and not the part. For the clatter the exhaust pipe, the starter, the steering rack and the oil pan share the draws. The compressor, the heater fan, the servo and the steering pump, which the owner suspected, get none. What singles out the starter is when the clatter comes.
- **How often.** beat.py counts the turns of the crankshaft from the phase of the firing beat and takes the loudness apart into beats per turn. The clatter comes once per turn. Whatever the belts drive turns at another speed, and nothing stands out there. The start of 24 December has the same clatter and the same beat, checked once with the two recorders of that day.
- **When.** Later in videos 3 and 4, revs included, there are 0.2 to 0.4 sudden bursts per second, against 15 while it clatters. It lasts as long after a stop of 0.3 s as after minutes, which speaks against oil that has to come back. The sheath of the clutch cable, which shows in videos 3 and 4, doesn't move when it stops, so nobody lets go of the clutch at that moment.
- **How strong.** strength.py takes the energy back to 1 m from the source and compares it with the owner's finger snaps, whose places are known.
- Not settled: whether the starter's gear sticks on its shaft, its solenoid or a relay lets go late, or the key was held. No clear tone stands out at the 132 teeth of the flywheel. The exhaust pipe is as good a place as the starter, but nothing works there only at a start.

The fast ticking comes exactly twice per turn, between 1,200 and 1,600 rpm, in videos 1 and 2 only. The steering pump is near but turns 0.78 times. The vacuum gauge lay on the lid of the air filter there. The ticking is absent with the filter off, and on 24 December without the gauge. Its place is vague: a line from the front corner on the driver's side up to the open bonnet fits as well. Next time the gauge should hang free.

## Engine → Noises

After rerunning `run.py` with new microphone positions, use the same environment from the project root.

    tools/heavy --light python cars/1983-gt-coupe/noise/dec26/publish.py

The private `model/noise-runs/20261226/texts.json` gives the display order, wording and
place descriptions, with numbers from the results in braces. Keep this file and `model/noise-runs/20261224-website/` locally.
The latter holds the original catalog and its clips and maps. The publisher makes
that backup only on first use and takes older entries from it on every run.
It writes only the catalog and named assets in the website's private noise folder.
Review the wording if the best points or microphone order change. A label under source sits on the part that node names, or
else where the map is hottest.

Each new entry records its excerpt's mic, frequency band, gain reduction and cuts in
phone seconds, and where on the scan it was recorded, which the page marks. Its position is in car coordinates. The heat bytes follow the scan's
vertex order. The same delay and level model scores the visible scan and the car.
The scan lacks hidden surfaces, so its brightest point may differ from the best
point on the car. Brightness follows the original visible area rule, capped at
25 cm divided by the car model's 68% radius to keep uncertain estimates pale.

## The vacuum gauge

For the four phone videos of 26 December, leave the two zero photos beside the videos. With numpy, OpenCV,
ffmpeg and ffprobe installed, run from the project root, for example

    tools/heavy --light python cars/1983-gt-coupe/noise/dec26/gauge.py audio/2026-12-26/phone/20261226_202955.mp4 model/noise-runs/20261226/gauge_202955.json

The crops, starting angles and scale marks are for this gauge and these shots. Each row of `frames` gives
video seconds, vacuum in inHg and match quality (0–1). A missing reading is `null` with quality 0. Times
come from the video packets. Readings below 0.25 inHg are shown as zero. Tenths are for following motion.
Quality measures the print match and needle contrast. Treat scores below 0.45 as approximate.

Add `--check 5 49 52 78` to draw the thin end on straightened frames near those seconds. Add
`--rpm o_202955.json` to plot against the phone sound with matplotlib. Its `rpm` field holds a list of
`[seconds, rpm]` array pairs, one per stretch. Keep all outputs under the ignored noise-runs folder.
