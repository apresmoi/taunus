// What can be opened on the car, and how it moves.

import { MathUtils, Vector3 } from 'three';
import { localised, type Named } from '../../lang';

const { degToRad, smoothstep } = MathUtils;

/** Something opens by turning about a line. */
export interface Hinge {
  point: Vector3;
  axis: Vector3;
  /** Radians, when wide open. */
  open: number;
}

/** How far something is open at a moment of its movement. Both go from 0 to 1. */
export type Path = (moment: number) => number;

export interface Opening extends Named {
  id: string;
}

interface Plan extends Opening {
  /** Seconds that it takes to open, if that is longer than usual. */
  seconds?: number;
  /** The part whose hinge is in the model file. What turns about the same line goes along, such as the trim of a door. */
  like?: string;
  path?: Path;
  /** For what the model file has open together with it, about a hinge of its own. */
  partner?: Path;
  /** Whether nothing comes to light by it that was hidden while all is shut. */
  indoors?: true;
  /** Or what moves, and how. With a material only those pieces of a part, such as the glass without its frame. */
  moves?: { nodes: RegExp; material?: RegExp; hinge: Hinge }[];
}

function hinge(point: [number, number, number], axis: [number, number, number], degrees: number): Hinge {
  return { point: new Vector3(...point), axis: new Vector3(...axis).normalize(), open: degToRad(degrees) };
}

/** The same on the passenger's side. */
function mirrored({ point, axis, open }: Hinge): Hinge {
  return { point: point.clone().setX(-point.x), axis: new Vector3(axis.x, -axis.y, -axis.z), open };
}

// Metres in the car: +X the driver's side, +Y up, +Z forwards. The glass of a door runs down along a curve,
// which is a turn about a line far inside the car.
const WINDOW = hinge([-0.117, 0.709, 0], [0, 0, -1], 21);
const REAR_WINDOW = hinge([0.765, 0.92, -0.53], [-0.155, 0.327, 0], -5);
const SEAT = hinge([0, 0.47, -0.17], [1, 0, 0], 42);
const GLASS = /^(glass|chrome)$/;

export const OPENINGS: Plan[] = localised<Plan>([
  {
    id: 'hood',
    name: 'Hood',
    es: 'capot',
    seconds: 1.5,
    like: 'hood',
    // It goes up a little too far, its rod rises, and it comes to rest on that.
    path: (moment) => smoothstep(moment, 0, 0.5) * 1.024 - smoothstep(moment, 0.9, 1) * 0.024,
    partner: (moment) => smoothstep(moment, 0.5, 0.9),
  },
  { id: 'boot', name: 'Boot', es: 'baúl', like: 'boot-lid', moves: [{ nodes: /^boot-latch$/, hinge: hinge([0, 1.062, -1.8], [1, 0, 0], 62) }] },
  { id: 'driver-door', name: "Driver's door", es: 'puerta del conductor', like: 'driver-door' },
  { id: 'passenger-door', name: "Passenger's door", es: 'puerta del acompañante', like: 'passenger-door' },
  { id: 'driver-window', name: "Driver's window", es: 'ventanilla del conductor', moves: [{ nodes: /^driver-door-window$/, material: /^glass$/, hinge: WINDOW }] },
  { id: 'passenger-window', name: "Passenger's window", es: 'ventanilla del acompañante', moves: [{ nodes: /^passenger-door-window$/, material: /^glass$/, hinge: mirrored(WINDOW) }] },
  {
    id: 'rear-windows',
    name: 'Rear side windows',
    es: 'ventanillas traseras',
    moves: [
      { nodes: /^rear-side-window-left$/, material: GLASS, hinge: REAR_WINDOW },
      { nodes: /^rear-side-window-right$/, material: GLASS, hinge: mirrored(REAR_WINDOW) },
    ],
  },
  { id: 'fuel-flap', name: 'Fuel flap', es: 'tapa de nafta', moves: [{ nodes: /^fuel-flap$/, hinge: hinge([-0.842, 0.75, -1.764], [0, 1, 0], 95) }] },
  // It hangs down a little on the measured car.
  { id: 'sun-visor', name: "Driver's sun visor, up", es: 'visera del conductor, arriba', indoors: true, moves: [{ nodes: /^sun-visor-left$/, hinge: hinge([0.327, 1.262, 0.28], [1, 0, 0], 14) }] },
  { id: 'glovebox', name: 'Glovebox', es: 'guantera', moves: [{ nodes: /^glovebox-lid$/, hinge: hinge([-0.32, 0.778, 0.52], [-1, 0, 0], 70) }] },
  { id: 'front-seats', name: 'Front seats', es: 'asientos delanteros', moves: [{ nodes: /^front-(headrest|seat-backrest)/, hinge: SEAT }] },
]);
