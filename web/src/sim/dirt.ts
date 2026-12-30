// Estimated cross sections of a graded provincial road. All heights and distances are in metres.
// The same paths, grader windrows and washouts locate the loose soil, the wheel contacts and the drawing.
import { landAt, type Paving } from './land';

export function unpaved(paving: Paving) {
  return paving === 'earth' || paving === 'gravel';
}

function chance(key: number) {
  let bits = Math.imul(key ^ (key >>> 16), 0x7feb352d);
  bits = Math.imul(bits ^ (bits >>> 15), 0x846ca68b);
  return ((bits ^ (bits >>> 16)) >>> 0) / 4294967296;
}

function ease(value: number) {
  return value < 0 ? 0 : value > 1 ? 1 : value * value * (3 - 2 * value);
}

function weave(place: number, seed: number) {
  const cell = Math.floor(place);
  const start = chance(cell + seed);
  return start + (chance(cell + seed + 1) - start) * ease(place - cell);
}

// Opposing traffic often shares the inner rut. The two pairs part company further on.
export function path(station: number, left: number, half: number) {
  const drift = 0.61 * (weave(station / 13, 431) - 0.5) + 0.13 * (weave(station / 4, 238) - 0.5);
  const spread = ease(1.7 * weave(station / 37, 875) - 0.29);
  const centre = 0.77 + spread * (half * 0.48 - 0.77);
  return Math.abs(Math.abs(left - drift) - centre) - 0.76;
}

export function windrow(station: number, left: number, half: number) {
  const side = left < 0 ? 180 : 0;
  return Math.abs(left) - half + 0.22 + 0.36 * (weave(station / 5, 682 + side) - 0.5)
    + 0.115 * (weave(station / 0.83, 520 + side) - 0.5);
}

// One possible depression per stretch. The centre stays far enough from the ends that the slopes run out.
export function hollow(station: number, left: number, half: number) {
  const cell = Math.floor(station / 11);
  const along = station - cell * 11 - 2.4 - 6.2 * chance(cell + 71);
  if (Math.abs(along) >= 2.3 || chance(cell + 112) < 0.28) return 0;
  const across = left - (2 * chance(cell + 59) - 1) * (half - 0.64) - 0.12 * along;
  const reach = 0.62 + 1.64 * chance(cell + 151);
  const width = 0.36 + 0.49 * chance(cell + 254);
  return Math.max(0, 1 - (along / reach) ** 2 - (across / width) ** 2);
}

export function sandy(station: number, left: number, half: number, loose: number) {
  if (loose <= 0.4) return false;
  const drift = 0.54 * weave(station / 8, 923) + 0.46 * weave(station / 3.7 + left * 0.3, 3060);
  return (Math.abs(windrow(station, left, half)) < 0.26 && drift > 0.23)
    || (Math.abs(path(station, left, half)) > 0.4 && 0.41 * loose + drift > 1.03);
}

// Taper the relief into the pavement over two metres. Interpolate between whole stations to
// avoid steps in contact height when the land table changes.
function graded(station: number) {
  if (!unpaved(landAt(station).paving) || !unpaved(landAt(station - 1).paving)) return 0;
  return !unpaved(landAt(station - 2).paving) || !unpaved(landAt(station + 1).paving) ? 0.5 : 1;
}

// Drivers brake for a corner before they get to it. Estimate that the last twelve
// metres on either approach to a tight bend are prone to corrugation.
let bends = new Float32Array();
export function surveyBends(heading: Float64Array) {
  const length = heading.length - 1;
  bends = new Float32Array(length);
  for (let i = 0; i < length; i++) {
    const ahead = Math.abs(Math.sin(heading[(i + 18) % length] - heading[(i + 6) % length]));
    const behind = Math.abs(Math.sin(heading[(i + length - 6) % length] - heading[(i + length - 18) % length]));
    bends[i] = ease((Math.max(ahead, behind) - 0.041) * 7);
  }
}

// The centre line and the survey are fixed. Cache the queries into neighbouring
// stations that would otherwise be repeated for each wheel and each normal.
function sample(metre: number) {
  const { half, damp, worn, loose } = landAt(metre);
  return { half, damp, worn, loose, blend: graded(metre),
    approach: 1 - Math.min(graded(metre + 14), graded(metre - 14)) };
}
const stations: ReturnType<typeof sample>[] = [];

export function dirt(station: number, left: number) {
  const metre = Math.floor(station);
  const a = stations[metre] ??= sample(metre);
  const b = stations[metre + 1] ??= sample(metre + 1);
  const t = ease(station - metre);
  const side = Math.abs(left), half = a.half + t * (b.half - a.half);
  if (side > half + 0.6) return 0;
  const blend = a.blend + t * (b.blend - a.blend);
  const damp = a.damp + t * (b.damp - a.damp);
  const loose = a.loose + t * (b.loose - a.loose);
  const worn = a.worn + t * (b.worn - a.worn);
  const track = path(station, left, half);
  const rut = ease(1 - (track / 0.38) ** 2);
  const centre = 0.046 * (1 - ease(side / half));
  const bed = (0.009 + 0.021 * worn + 0.019 * damp) * (0.54 + 0.7 * weave(station / 7, 928));
  const lorry = ease(1 - ((track - 0.13) / 0.155) ** 2) * ease(2.5 * weave(station / 12, 306) - 1.25);
  const ridge = ease(1 - (windrow(station, left, half) / 0.36) ** 2);
  const heaps = ridge * (0.025 + 0.098 * loose) * (0.48 + 0.85 * weave(station / 1.8, 814));
  const pan = hollow(station, left, half);
  const pit = ease(pan) * (0.019 + 0.035 * chance(Math.floor(station / 11) + 319));
  const braking = Math.max(a.approach, bends[metre] ?? 0);
  const approach = braking + (Math.max(b.approach, bends[metre + 1] ?? 0) - braking) * t;
  const corrugation = Math.max(approach * (0.6 + 0.4 * weave(station / 5, 601)), ease(3.1 * weave(station / 17, 627) - 1.73));
  const wash = corrugation * (0.004 + 0.009 * worn) * (0.53 + 0.47 * rut)
    * Math.sin(8.77 * station + 3.1 * weave(station / 2.8, 521) + left * 0.56);
  const clods = (0.009 + 0.026 * ridge) * (weave(station * 2.36 + left * 0.82, 676) - 0.5);
  const churn = ease((damp - 0.42) * 2.5) * (0.031 * ease(1 - ((Math.abs(track) - 0.27) / 0.2) ** 2)
    * weave(station * 1.72 + left, 306) - 0.023 * rut);
  return blend * ease((half + 0.6 - side) / 0.8) * (centre - bed * rut - 0.014 * lorry + heaps - pit + wash + clods + churn);
}
