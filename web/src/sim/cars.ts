// Ford's tables in docs/specs.json supply the chassis dimensions, tyres and gearing.
// Each version combines those with estimated suspension rates and drag areas inferred from road tests.

import type { Variant } from './builds';

// Ratios run from reverse through neutral to top.
// The five-speed uses the actual tooth pairs in models/drivetrain/drivetrain.json.
const early = [-3.365, 0, 3.358, 1.809, 1.258, 1];
const late = [-3.66, 0, 3.652, 2.135, 1.368, 1];
const five = [-3.6597, 0, 3.6519, 1.9676, 1.3678, 1, 0.8157];
export const wheelbase = 2.5781;
export const halfTrack = 1.4224 / 2;
export const finalDrive = 3.31;
export const steeringRatio = 18.7;
// Cold gauge Pa, front and rear. The rows are light, fast or loaded, and fast with five aboard.
export const pressures = [
  [165000, 165000],
  [180000, 190000],
  [190000, 220000],
] as const;

function version(id: string, variant: Variant, mass: number, dragArea: number) {
  const year = Number(id.slice(3, 7));
  const coupe = id.endsWith('coupe');
  const sport = variant === '2.3 SP';
  // Section in metres and aspect ratio from Ford's sizes. Assume 82% for unmarked SR and 84% for cross-ply.
  const width = variant === '2.0' ? 6.95 * 0.0254 : sport && coupe ? 0.185 : 0.175;
  const sidewall = width * (variant === '2.0' ? 0.84 : width === 0.185 ? 0.7 : 0.82);
  // A 234 lb/in replacement front coil (Burton CL-CS156) at an estimated 0.68 motion ratio gives 19 kN/m.
  // Rear wheel rate, SP stiffening, damping (Ns/m), static front fraction and centre height (m) are estimates.
  const scale = sport ? 1.16 : 1;
  // Corsa 444, 467 and 586 give 3.73, and 730 gives 3.54. The 3.31 in Ford's later
  // owner's manual p. 102 applies to the facelift. Estimate early tooth counts as 41/11 and 46/13.
  const axle = year < 1981 ? (sport ? 3.54 : 3.73) : finalDrive;
  return {
    axle,
    pinionTeeth: axle === 3.73 ? 11 : 13,
    steeringRatio: id.includes('sp5') ? 17.7 : steeringRatio,
    id,
    coupe,
    variant,
    year,
    mass,
    dragArea,
    width,
    sidewall,
    radius: 0.1651 + sidewall,
    ratios: id.includes('sp5') ? five : year < 1981 ? early : late,
    circle: year < 1981 ? 9.95 : 10.3,
    frontRate: 19000 * scale,
    rearRate: 16800 * scale,
    damping: 1650 * scale,
    frontShare: 0.54,
    height: coupe ? 0.5 : 0.53,
  };
}

// IDs and engines follow docs/family/argentina.json. Ford's kerb kg by trim are carried back to earlier bodies.
// Drag area in m² is estimated from frontal dimensions and Corsa terminal speeds, including exposed trim.
export const cars = [
  version('ar-1974-l-saloon-4', '2.0', 1107, 0.89),
  version('ar-1974-gxl-saloon-4', '2.3', 1124, 0.91),
  version('ar-1975-gt-coupe', '2.3', 1097, 0.84),
  version('ar-1979-gt-sp-coupe', '2.3 SP', 1105, 0.91),
  version('ar-1981-l-saloon-4', '2.0', 1107, 0.89),
  version('ar-1981-ghia-saloon-4', '2.3', 1124, 0.91),
  version('ar-1981-gt-coupe', '2.3', 1097, 0.84),
  version('ar-1981-gt-sp-coupe', '2.3 SP', 1105, 0.94),
  version('ar-1982-ghia-s-saloon-4', '2.3 SP', 1124, 1.04),
  version('ar-1983-gt-sp5-coupe', '2.3 SP', 1105, 1.02),
];
export type CarSpec = (typeof cars)[number];
