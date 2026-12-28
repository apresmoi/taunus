// What moves while the car runs, and how far, out of what the simulation says about this moment. The movements inside
// the engine and the gearbox come with their models (motion.mjs, drive.ts). All others are in the list here.

import { Matrix4, Quaternion, Vector3 } from 'three';
import type { Sight } from '../../sim/sight';
import type { CarPart } from './car-scene';
import type { Drive } from './drive';
import { place } from './motion.mjs';

export type Triple = [number, number, number];

/** What engine.json says about the movements in the engine. */
export interface EngineMotion {
  nodes: Record<string, { move: string; ratio?: number; cylinder?: number }>;
  fires_at: Record<number, number>;
  frame: { origin: Triple; x: Triple; y: Triple; z: Triple };
}

/** This moment, and what has to be added up from one to the next because no wheel of it comes round with the engine. */
interface Now {
  sight: Sight;
  /** Turns of the crankshaft, the alternator, the starter and the fan since it was looked at first. */
  crank: number;
  alternator: number;
  starter: number;
}

/** Turns about a line, right-handed, by so many radians, goes along a way by so many metres, or follows something with one end. */
type Movement = { point: Triple; about: Triple; turn: (now: Now) => number } | { along: Triple; go: (now: Now) => number } | Link;

/** Something between two places. The second goes along with the wheels, and it leans after that. A spring or a strut also gets longer or shorter. */
interface Link {
  from: Triple;
  to: Triple;
  /** Metres that the second place has gone up. */
  rises: (now: Now) => number;
  stretches?: true;
}

interface Mover {
  /** The parts, by their names on the measured car. */
  parts: RegExp;
  group?: string;
  /** Only what has this mark behind the @ of its material in the model files, such as one of several needles. */
  mark?: string;
  /** One after the other. */
  moves: Movement[];
}

const { PI, sin, cos } = Math;
const TURN = 2 * PI;
export const RADIANS = PI / 180;

// Where things turn, in metres in the car, from the scripts and measurements that built them.
export const ALONG_ENGINE: Triple = [0.01219222, 0.06366144, 0.99789707];
const DISTRIBUTOR = { point: [0.1875, 0.5468, 1.4046] as Triple, about: [0.351716, 0.933924, -0.063877] as Triple };
const COLUMN = { lean: 24.3 * RADIANS, yaw: 2.8 * RADIANS };
const TOWARDS_DRIVER: Triple = [sin(COLUMN.yaw) * cos(COLUMN.lean), sin(COLUMN.lean), -cos(COLUMN.lean) * cos(COLUMN.yaw)];
const PEDALS: Triple = [0.371, 0.686, 0.888];
export const ACROSS: Triple = [1, 0, 0];
const UP: Triple = [0, 1, 0];
const STEERING_RATIO = 18.7; // docs/manual, page 304
/** Pulleys on the belts of the engine: how often each turns for one turn of the crankshaft, by the depths of their grooves. */
const PULLEYS: { parts: RegExp; middle: Triple; ratio: number }[] = [
  { parts: /^crankshaft-pulley/, middle: [0.0115, 0.3882, 1.6269], ratio: 1 },
  { parts: /^(water-pump-(pulley|shaft)|fan|fan-spacer)$/, middle: [0.0072, 0.5439, 1.627], ratio: 1.04 },
  { parts: /^idler-pulley$/, middle: [0.1256, 0.6357, 1.6241], ratio: 1.7 },
  { parts: /^steering-pump-pulley$/, middle: [0.2962, 0.612, 1.6394], ratio: 1.16 },
  { parts: /^ac-clutch-(pulley|coil)$/, middle: [-0.2182, 0.6601, 1.6312], ratio: 1.12 },
];
export const WHEELS = [
  { side: 'left', end: 'front', x: 0.711, z: 1.289 },
  { side: 'right', end: 'front', x: -0.711, z: 1.289 },
  { side: 'left', end: 'rear', x: 0.711, z: -1.289 },
  { side: 'right', end: 'rear', x: -0.711, z: -1.289 },
] as const;
const AXLE = 0.28; // metres above the road
const TRACK = 0.711; // half of it

/** What goes round with a wheel, what a front wheel takes with it when it is steered, and what the rear axle is. */
const ROUND: Record<'front' | 'rear', string> = {
  front: 'tyre-front-SIDE|wheel-front-SIDE|wheel-cap-front-SIDE|front-(hub|hub-nut|wheel-studs|brake-disc)-SIDE',
  rear: 'tyre-rear-SIDE|wheel-rear-SIDE|wheel-cap-rear-SIDE|rear-brake-drum-SIDE|half-shaft-SIDE|side-gear-SIDE',
};
const STEERED = 'front-(knuckle|brake-caliper|caliper-pistons|brake-pads|splash-shield|brake-hose-bracket|caliper-pipe|inner-bearing|outer-bearing|upper-ball-joint|lower-ball-joint)-SIDE';
const ON_AXLE = /^(rear-axle-(housing|cover)|pinion.*|crown-wheel|differential-.*|cross-pin|spider-gear-.*|side-gear-.*|half-shaft-.*|wheel-bearing-.*|rear-(brake|wheel-cylinder|anti-roll).*|brake-pipe-axle-.*)$/;

const wheels: Mover[] = WHEELS.flatMap(({ side, end, x, z }, i): Mover[] => {
  const spin: Movement = { point: [x, AXLE, z], about: ACROSS, turn: ({ sight }) => sight.get('wheelAngle', i) };
  const parts = (pattern: string) => new RegExp(`^(${pattern.replaceAll('SIDE', side)})$`);
  if (end === 'rear') return [{ parts: parts(ROUND.rear), moves: [spin] }];
  const out = Math.sign(x);
  const steer: Movement = { point: [0.624 * out, 0.1715, 1.3], about: normal([-0.017 * out, 0.2208, -0.015]), turn: ({ sight }) => sight.get('wheelSteer', i) };
  const travel = (share: number) => ({ sight }: Now) => share * sight.get('wheelTravel', i);
  const rise: Movement = { along: UP, go: travel(1) };
  const link = (pattern: string, from: Triple, to: Triple, share: number, stretches?: true): Mover => ({ parts: parts(pattern), moves: [{ from: [from[0] * out, from[1], from[2]], to: [to[0] * out, to[1], to[2]], rises: travel(share), stretches }] });
  return [
    { parts: parts(ROUND.front), moves: [spin, steer, rise] },
    { parts: parts(STEERED), moves: [steer, rise] },
    { parts: parts('steering-tie-rod-(end-)?SIDE'), moves: [rackTravel(), { from: [0.352 * out, 0.251, 1.377], to: [0.635 * out, 0.234, 1.4085], rises: travel(1) }] },
    link('front-lower-arm-SIDE', [0.323, 0.203, 1.282], [0.624, 0.1715, 1.3], 1),
    link('front-upper-arm-SIDE', [0.38, 0.412, 1.287], [0.607, 0.3923, 1.285], 1),
    link('front-strut-rod-SIDE', [0.275, 0.257, 1.633], [0.5785, 0.1915, 1.3603], 0.85),
    link('front-spring-SIDE', [0.446, 0.409, 1.287], [0.486, 0.195, 1.287], 0.54, true),
    link('front-shock-absorber-SIDE', [0.44, 0.447, 1.287], [0.488, 0.163, 1.287], 0.55, true),
    { parts: parts('front-stabiliser-link-SIDE'), moves: [{ along: UP, go: travel(0.8) }] },
  ];
});

/** How far the rear axle has risen at so many metres to the left of its middle. */
const axleAt = (x: number) => ({ sight }: Now) => {
  const [left, right] = [sight.get('wheelTravel', 2), sight.get('wheelTravel', 3)];
  return (left + right) / 2 + ((left - right) / (2 * TRACK)) * x;
};
const rearLinks: Mover[] = [1, -1].flatMap((out) => {
  const side = out > 0 ? 'left' : 'right';
  const link = (part: string, from: Triple, to: Triple, share = 1, stretches?: true): Mover => {
    const rise = axleAt(to[0] * out);
    return { parts: new RegExp(`^${part}-${side}$`), moves: [{ from: [from[0] * out, from[1], from[2]], to: [to[0] * out, to[1], to[2]], rises: (now) => share * rise(now), stretches }] };
  };
  return [
    link('rear-lower-arm(-bushes)?', [0.455, 0.205, -0.83], [0.455, 0.2, -1.3]),
    link('rear-upper-arm(-bushes)?', [0.35, 0.385, -0.92], [0.08, 0.375, -1.31]),
    link('rear-spring', [0.453, 0.44, -1.158], [0.453, 0.21, -1.158], 0.714, true),
    link('rear-shock', [0.301, 0.503, -1.367], [0.522, 0.172, -1.369], 1, true),
  ];
});
/** The propeller shaft leans after the axle as well. */
const SHAFTS: { parts: RegExp; link: Link }[] = [
  { parts: /^propshaft(-joint-rear)?$/, link: { from: [-0.0099, 0.2889, 0.2205], to: [-0.016, 0.2393, -1.0115], rises: axleAt(0) } },
  { parts: /^propshaft-rear$/, link: { from: [-0.019, 0.2253, -0.3056], to: [-0.016, 0.2393, -1.0115], rises: axleAt(0) } },
];

function rackTravel(): Movement {
  // The arm of the knuckle is 105 mm long, and steers to the left when the rack goes to the right.
  return { along: ACROSS, go: ({ sight }) => -0.105 * sin(sight.get('rack')) };
}

// In the car frame the plate normal starts seven degrees clockwise of vertical.
export const THROTTLE_ARC = 97 * RADIANS;
export const FORWARD: Triple = [0, 0, 1];
export const GEARBOX = normal([0.017187, 0.075059, 0.997031]);
const LEVER: Triple = [-0.00982, 0.38079, 0.32291];
const choke: Movement = { point: [0.195, 0.766, 1.268], about: ACROSS, turn: ({ sight }) => 72 * RADIANS * sight.get('chokePlate') };

// The throttle plates are drawn seven degrees off shut (accessories/air_fuel.py and fitted/engine/intake.py).
function throttle(single: boolean, secondary: boolean): Movement {
  const point: Triple = single ? [0.195, 0.700, 1.268] : [secondary ? 0.174 : 0.216, 0.690, 1.268];
  return { point, about: FORWARD, turn: ({ sight }) => THROTTLE_ARC * sight.get('barrelPlate', Number(secondary)) };
}

// The fitted parts often share a catalogue name, even when they move independently.
const FITTED: Mover[] = [
  { parts: /^throttle-(valves|linkage)-galileo$/, moves: [throttle(true, false)] },
  { parts: /^throttle-valves-primary$/, moves: [throttle(false, false)] },
  { parts: /^throttle-valves-secondary$/, moves: [throttle(false, true)] },
  { parts: /^choke-(plate|spindle)-/, moves: [choke] },
  { parts: /^breaker-(arm|moving-point)$/, moves: [{
    point: [0.200, 0.542, 1.421], about: DISTRIBUTOR.about,
    turn: ({ sight }) => {
      if (sight.get('pointsClosed')) return 0;
      // Four lobes, 52 degrees dwell. The measured arm gives 0.4 mm at full opening.
      const phase = (sight.get('distributor') + sight.get('advance')) * RADIANS;
      return -0.82 * RADIANS * Math.max(0, (cos(2 * (phase - 38 * RADIANS)) - cos(76 * RADIANS)) / (1 - cos(76 * RADIANS)));
    },
  }] },
  { parts: /^(breaker-(rotor|cam|carrier|weight-[ab]|return-[ab])|distributor-rotor)$/, moves: [{ ...DISTRIBUTOR, turn: ({ sight }) => -sight.get('rotor') * RADIANS }] },
  { parts: /^(gear-lever(-four)?|gear-knob(-.*)?)$/, moves: [
    // The gate in drivetrain.json is six degrees wide. Reverse is left of first.
    { point: LEVER, about: FORWARD, turn: ({ sight }) => {
      const gear = sight.get('gear');
      return (gear < 0 ? -2 : gear ? Math.ceil(gear / 2) - 2 : 0) * 6 * RADIANS;
    } },
    { point: LEVER, about: ACROSS, turn: ({ sight }) => {
      const gear = sight.get('gear');
      return (gear ? (gear % 2 ? 1 : -1) : 0) * 9 * RADIANS;
    } },
  ] },
];

const MOVERS: Mover[] = [
  ...PULLEYS.map(({ parts, middle, ratio }): Mover => ({ parts, group: undefined, moves: [{ point: middle, about: ALONG_ENGINE, turn: ({ crank }) => -crank * ratio * TURN }] })),
  { parts: /^alternator-(pulley|fan|rotor)$/, moves: [{ point: [-0.2037, 0.4603, 1.62], about: ALONG_ENGINE, turn: ({ alternator }) => -alternator * TURN }] },
  { parts: /^starter-armature$/, moves: [{ point: [-0.1358, 0.3094, 1.1277], about: [0.0122, 0.0637, 0.9979], turn: ({ starter }) => starter * TURN }] },
  // The gear is pushed 17 mm into the flywheel's ring first.
  { parts: /^starter-drive$/, moves: [{ point: [-0.137, 0.3033, 1.0778], about: [0.0122, 0.0637, 0.9979], turn: ({ starter }) => starter * TURN }, { along: ALONG_ENGINE, go: ({ sight }) => -0.017 * sight.get('starterEngaged') }] },
  { parts: /^distributor-shaft$/, moves: [{ ...DISTRIBUTOR, turn: ({ sight }) => (-sight.get('distributor') / 720) * TURN }] },
  // Estimated strokes. The fork pivots 92 mm from the release bearing (drivetrain/clutch.py).
  { parts: /^clutch-fork$/, moves: [{ point: [-0.089, 0.339, 0.934], about: UP, turn: ({ sight }) => -0.012 / 0.092 * sight.get('clutchPedal') }] },
  { parts: /^clutch-release-bearing$/, moves: [{ along: GEARBOX, go: ({ sight }) => 0.012 * sight.get('clutchPedal') }] },
  { parts: /^handbrake-lever$/, moves: [{ point: [-0.012, 0.443, -0.075], about: ACROSS, turn: ({ sight }) => -0.32 * sight.get('handbrake') }] },
  { parts: /^rear-brake-shoe-front-/, moves: [{ along: FORWARD, go: ({ sight }) => 0.0004 * Math.max(sight.get('brakePedal'), sight.get('handbrake')) }] },
  { parts: /^rear-brake-shoe-rear-/, moves: [{ along: FORWARD, go: ({ sight }) => -0.0004 * Math.max(sight.get('brakePedal'), sight.get('handbrake')) }] },
  // Measured spindle axes from systems/wipers.py, estimated sweep.
  { parts: /^wiper-left$/, moves: [{ point: [0.490, 0.906, 0.736], about: normal([0, 0.82, 0.57]), turn: ({ sight }) => -1.42 * sight.get('wiper') }] },
  { parts: /^wiper-right$/, moves: [{ point: [-0.085, 0.906, 0.771], about: normal([0, 0.82, 0.57]), turn: ({ sight }) => -1.32 * sight.get('wiper') }] },
  // Estimated 9 degrees each way about the steering column, down for left.
  { parts: /^indicator-stalk$/, moves: [{ point: [0.308, 0.8, 0.41], about: TOWARDS_DRIVER, turn: ({ sight }) => 0.16 * sight.get('stalk') }] },
  // Ford p. 334 gives 296 mm to the pedal and 67 to the pushrod.
  { parts: /^brake-servo-pushrod$/, moves: [{ along: FORWARD, go: ({ sight }) => 0.067 * sin(0.2 * sight.get('brakePedal')) }] },
  { parts: /^(steering-wheel(-emblem)?|steering-column-shaft)$/, moves: [{ point: [0.308, 0.851, 0.286], about: TOWARDS_DRIVER, turn: ({ sight }) => STEERING_RATIO * sight.get('rack') }] },
  { parts: /^steering-intermediate-shaft$/, moves: [{ point: [0.2493, 0.4705, 1.0486], about: normal([0.1036, 0.3162, -0.4656]), turn: ({ sight }) => STEERING_RATIO * sight.get('rack') }] },
  { parts: /^steering-rack$/, moves: [rackTravel()] },
  { parts: /^brake-pedal(-pad)?$/, moves: [{ point: PEDALS, about: ACROSS, turn: ({ sight }) => -0.2 * sight.get('brakePedal') }] },
  { parts: /^clutch-pedal(-pad)?$/, moves: [{ point: PEDALS, about: ACROSS, turn: ({ sight }) => -0.48 * sight.get('clutchPedal') }] },
  { parts: /^accelerator-(pedal|lever)$/, moves: [{ point: [0.27, 0.728, 0.973], about: ACROSS, turn: ({ sight }) => -0.19 * sight.get('acceleratorPedal') }] },
  ...wheels,
  ...rearLinks,
];

/** What is bolted to the engine or the gearbox, and rocks with them in their rubber mounts. */
export const ON_ENGINE: Record<string, RegExp> = {
  engine: /./,
  accessories: /^(?!battery|fuse|headlamp-relay|horn|voltage-regulator|ac-(condenser|receiver|sight|liquid|suction|discharge)|ignition-coil|ignition-module|oil-pressure-gauge|temperature-gauge|coil-lead|throttle-cable|breaker-coil-wire|breather-filter)/,
  drivetrain: /^(clutch-(?!cable)|engine-rear-plate|bell-housing|gearbox-(?!mount|crossmember)|input-|main-|gear-|synchro-|baulk-|fifth-|layshaft|reverse-|selector-|speedometer-gear|propshaft-coupling)/,
  systems: /^(fan|fan-spacer|thermostat|thermostat-housing|exhaust-joint|exhaust-front-(flange|pipe|collector).*|radiator-hose-clamp-(upper|lower)-engine|choke-hose-.*)$/,
  front: /^(engine-mount-bracket-.*|steering-pump.*)$/,
};
const ROCKING = { point: [0.004, 0.41, 1.1] as Triple, about: ALONG_ENGINE };

/** What of the engine turns with the camshaft, and what with the shaft that drives the distributor, both by way of the belt. */
const WITH_CAMSHAFT = /^(camshaft|valve-|cam-follower)/;
const WITH_AUXILIARY = /^(auxiliary-shaft|distributor|oil-pump|belt-guide-rear)/;

/** How a needle moves, as the scripts of the dashboards say it: about a line in the car or along one, from how it is drawn. */
export interface NeedleMove {
  point?: Triple;
  about?: Triple;
  along?: Triple;
  drawn: number;
  /** Values, and the degrees or metres that belong to them. */
  scale: [value: number, there: number][];
}

/** What the instruments measure, by the marks of their needles. */
const MEASURED: Record<string, (sight: Sight) => number> = {
  speed: (sight) => Math.abs(sight.get('roadSpeed')) * 3.6,
  revs: (sight) => sight.get('speed'),
  petrol: (sight) => sight.get('tank') / 0.054,
  water: (sight) => sight.get('waterNeedle'),
  oil: (sight) => sight.get('oilPressure') / 1e5,
  volts: (sight) => sight.get('voltage') * Number(sight.get('key') > 0),
};
const LAZY = 0.18; // of its way that a needle makes from one picture to the next

/** What gives light while the car runs, and how much of what it can. */
export interface Lamp {
  parts: RegExp;
  material: RegExp;
  color: number;
  strength: number;
  burns: (sight: Sight) => number;
}

const isOn = (sight: Sight) => Number(sight.get('key') > 0);
export const LAMPS: Lamp[] = [
  { parts: /^inside\/charge-lamp$/, material: /./, color: 0xff2210, strength: 1.4, burns: (sight) => sight.get('chargeLamp') },
  { parts: /^inside\/oil-pressure-lamp$/, material: /./, color: 0xff2210, strength: 1.4, burns: (sight) => isOn(sight) * sight.get('oilLamp') },
  { parts: /^inside\/brake-warning-lamp$/, material: /./, color: 0xff2210, strength: 1.4, burns: (sight) => isOn(sight) * Number(sight.get('handbrake') > 0.1) },
  { parts: /^inside\/high-beam-lamp$/, material: /./, color: 0x2a5cff, strength: 1.6, burns: (sight) => sight.get('mainBeam') },
  { parts: /^body\/headlamp-(left|right)$/, material: /^(clear|glass)$/, color: 0xfff1d0, strength: 2.2, burns: (sight) => sight.get('lamps') },
  { parts: /^inside\/indicator-lamp-left$/, material: /./, color: 0x18ff48, strength: 1.4, burns: (sight) => sight.get('signalLeft') },
  { parts: /^inside\/indicator-lamp-right$/, material: /./, color: 0x18ff48, strength: 1.4, burns: (sight) => sight.get('signalRight') },
  // The bulbs in front have a second filament of 5 W, for the sidelights.
  { parts: /^body\/indicator-left$/, material: /^orange$/, color: 0xff7208, strength: 1.9, burns: (sight) => Math.max(sight.get('signalFrontLeft'), 0.24 * sight.get('lamps')) },
  { parts: /^body\/indicator-right$/, material: /^orange$/, color: 0xff7208, strength: 1.9, burns: (sight) => Math.max(sight.get('signalRight'), 0.24 * sight.get('lamps')) },
  { parts: /^body\/tail-lamp-left$/, material: /^orange$/, color: 0xff7208, strength: 1.9, burns: (sight) => sight.get('signalLeft') },
  { parts: /^body\/tail-lamp-right$/, material: /^orange$/, color: 0xff7208, strength: 1.9, burns: (sight) => sight.get('signalRight') },
  { parts: /^body\/tail-lamp-(left|right)$/, material: /^plate-white$/, color: 0xfff1d6, strength: 1.5, burns: (sight) => isOn(sight) * Number(sight.get('gear') < 0) },
  { parts: /^body\/tail-lamp-(left|right)$/, material: /^red$/, color: 0xff1508, strength: 1.2, burns: (sight) => Math.max(isOn(sight) * Number(sight.get('brakePedal') > 0.03), 0.3 * sight.get('lamps')) },
];

/** A part that can move, and where it stands while nothing runs. */
export interface Resting {
  part: CarPart;
  position: Vector3;
  quaternion: Quaternion;
  /** What it hangs on goes along with that. */
  hangs: boolean;
}

export class Works {
  /** How far each part is from where it is at rest, in the car. What is not in here never moves. */
  readonly ways = new Map<CarPart, Matrix4>();
  /** The same for what moves by itself within a part, by its mark. */
  readonly needles = new Map<CarPart, Record<string, Matrix4>>();
  private readonly swinging: { move: NeedleMove; value: (sight: Sight) => number; there: number; way: Matrix4 }[] = [];
  private readonly own = new Map<CarPart, (now: Now) => void>();
  /** How far the engine leans in its mounts now. */
  readonly rocking = new Matrix4();
  private readonly onEngine: CarPart[] = [];
  private readonly onAxle: CarPart[] = [];
  private readonly shafts: { part: CarPart; link: Link }[] = [];
  private readonly now: Now = { sight: null as unknown as Sight, crank: 0, alternator: 0, starter: 0 };
  private last: { crank: number; time: number } | null = null;

  /** `gears` tells whether something moves in the gearbox or behind it on any version, and `drive` how on the one that is shown. */
  constructor(resting: Resting[], private readonly motion: EngineMotion, gears: (node: string) => boolean, private readonly drive: () => Drive | null) {
    for (const one of resting) {
      if (one.hangs) continue;
      const { part } = one;
      for (const [mark, move] of Object.entries(part.moves ?? {})) {
        if (!(mark in MEASURED)) continue;
        const turned = new Matrix4();
        this.needles.set(part, { ...this.needles.get(part), [mark]: turned });
        this.swinging.push({ move, value: MEASURED[mark], there: move.drawn, way: turned });
      }
      const way = new Matrix4();
      const move = this.engineMover(one, way) ?? (gears(part.node) && !/^gear-(lever|knob)/.test(part.node) ? this.driveMover(one, way) : null) ?? listedMover(part, way);
      const mounted = ON_ENGINE[part.group]?.test(part.like) ?? false;
      if (mounted) this.onEngine.push(part);
      if (ON_AXLE.test(part.like) || /^(tyre|wheel|wheel-cap)-rear-/.test(part.like)) this.onAxle.push(part);
      for (const { parts, link } of SHAFTS) if (parts.test(part.like)) this.shafts.push({ part, link });
      if (move) this.own.set(part, move);
      if (move || mounted) this.ways.set(part, way);
    }
  }

  /** Whether something turns or slides while the engine runs, and doesn't only rock with it. */
  moves(part: CarPart): boolean {
    return this.own.has(part);
  }

  follow(sight: Sight) {
    const { now, last } = this;
    now.sight = sight;
    const [crank, time] = [sight.get('crank'), sight.get('time')];
    const by = last ? ((((crank - last.crank) % 720) + 1080) % 720) - 360 : 0;
    const seconds = last ? time - last.time : 0;
    now.crank += by / 360;
    now.alternator += (sight.get('alternatorSpeed') * seconds) / TURN;
    now.starter += sight.get('starterCurrent') > 1 ? ((sight.get('starterEngaged') * sight.get('speed')) / 60) * 14 * seconds : 0;
    this.last = { crank, time };
    for (const move of this.own.values()) move(now);
    turnAbout(this.rocking, ROCKING.point, ROCKING.about, sight.get('rocking'));
    for (const part of this.onEngine) {
      const way = this.ways.get(part)!;
      if (this.own.has(part)) way.premultiply(this.rocking);
      else way.copy(this.rocking);
    }
    this.moveAxle(sight);
    this.moveNeedles(sight);
  }

  private moveNeedles(sight: Sight) {
    for (const needle of this.swinging) {
      const { move: { point, about, along, drawn, scale }, value, way } = needle;
      needle.there += (read(scale, value(sight)) - needle.there) * LAZY;
      if (about) turnAbout(way, point!, about, (needle.there - drawn) * RADIANS);
      else way.makeTranslation(...(along!.map((part) => part * (needle.there - drawn)) as Triple));
    }
  }

  private readonly axle = new Matrix4();

  /** The rear axle goes up and down and leans as one with both wheels. */
  private moveAxle(sight: Sight) {
    const [left, right] = [sight.get('wheelTravel', 2), sight.get('wheelTravel', 3)];
    turnAbout(this.axle, [0, AXLE, -1.289], [0, 0, 1], Math.atan((left - right) / (2 * TRACK)));
    this.axle.elements[13] += (left + right) / 2;
    for (const { part, link } of this.shafts) this.ways.get(part)?.premultiply(leaning(link, this.now, step));
    for (const part of this.onAxle) {
      const way = this.ways.get(part);
      if (!way) this.ways.set(part, this.axle);
      else if (way !== this.axle) way.premultiply(this.axle);
    }
  }

  private engineMover({ part, position, quaternion }: Resting, way: Matrix4) {
    const { motion } = this;
    if (part.group !== 'engine' || !(part.node in motion.nodes) || motion.nodes[part.node].move === 'belt') return null;
    const rest = { translation: position.toArray(), rotation: quaternion.toArray() as number[] };
    const back = new Matrix4().compose(position, quaternion, new Vector3(1, 1, 1)).invert();
    const field = WITH_CAMSHAFT.test(part.node) ? 'camshaft' : WITH_AUXILIARY.test(part.node) ? 'distributor' : 'crank';
    const [there, turned, size] = [new Vector3(), new Quaternion(), new Vector3()];
    return ({ sight }: Now) => {
      const { translation, rotation, scale } = place({ motion }, part.node, rest, sight.get(field));
      way.compose(there.fromArray(translation), turned.fromArray(rotation), size.fromArray(scale)).multiply(back);
    };
  }

  private driveMover({ part, position, quaternion }: Resting, way: Matrix4) {
    if (part.group !== 'drivetrain') return null; // the wheels, which turn by themselves
    const back = new Matrix4().compose(position, quaternion, new Vector3(1, 1, 1)).invert();
    const [there, turned, size] = [new Vector3(), new Quaternion(), new Vector3(1, 1, 1)];
    return ({ sight }: Now) => {
      const drive = this.drive();
      if (!drive?.moves(part.node)) return void way.identity();
      there.copy(position);
      turned.copy(quaternion);
      // The cover is bolted to the flywheel even with the clutch disengaged.
      const input = part.node === 'clutch-pressure-plate' ? sight.get('crank') / 360 : sight.get('inputAngle') / TURN;
      drive.place(part.node, { position: there, quaternion: turned }, input, sight.get('outputAngle') / TURN);
      way.compose(there, turned, size).multiply(back);
    };
  }
}

/** The movements that the list has for a part, one after the other. */
function listedMover(part: CarPart, way: Matrix4): ((now: Now) => void) | null {
  const adjuster = /^lash-adjuster-(intake|exhaust)-([1-4])$/.exec(part.node);
  if (adjuster) {
    // Estimated 0.08 mm of hydraulic compliance under full cam load.
    const field = adjuster[1] === 'intake' ? 'inletLift' : 'exhaustLift';
    const cylinder = Number(adjuster[2]) - 1;
    return ({ sight }) => {
      const give = -0.008 * sight.get(field, cylinder);
      way.makeTranslation(-0.0209 * give, 0.99777 * give, -0.0634 * give);
    };
  }
  const mover = FITTED.find(({ parts }) => parts.test(part.node)) ?? MOVERS.find(({ parts, group }) => parts.test(part.like) && (!group || group === part.group));
  return mover?.moves.length ? (now) => follow(mover.moves, now, way) : null;
}

const step = new Matrix4();
function follow(moves: Movement[], now: Now, way: Matrix4) {
  way.identity();
  for (const move of moves) {
    if ('turn' in move) turnAbout(step, move.point, move.about, move.turn(now));
    else if ('rises' in move) leaning(move, now, step);
    else step.makeTranslation(...(move.along.map((part) => part * move.go(now)) as Triple));
    way.premultiply(step);
  }
}

const axis = new Vector3();
function turnAbout(out: Matrix4, [x, y, z]: Triple, about: Triple, angle: number): Matrix4 {
  out.makeRotationAxis(axis.fromArray(about), angle);
  const { elements: m } = out;
  m[12] = x - (m[0] * x + m[4] * y + m[8] * z);
  m[13] = y - (m[1] * x + m[5] * y + m[9] * z);
  m[14] = z - (m[2] * x + m[6] * y + m[10] * z);
  return out;
}

const [was, is, first, second] = [new Vector3(), new Vector3(), new Vector3(), new Vector3()];
const [lean, larger, back] = [new Quaternion(), new Matrix4(), new Matrix4()];
/** How a link stands when its second place has risen. */
function leaning({ from, to, rises, stretches }: Link, now: Now, out: Matrix4): Matrix4 {
  was.fromArray(to).sub(first.fromArray(from));
  is.copy(was);
  is.y += rises(now);
  const [before, after] = [was.length(), is.length()];
  lean.setFromUnitVectors(was.divideScalar(before), is.divideScalar(after));
  out.makeRotationFromQuaternion(lean);
  if (stretches) {
    // Only along itself: I + (longer - 1) times the way with itself
    const more = after / before - 1;
    const { x, y, z } = was;
    larger.set(1 + more * x * x, more * x * y, more * x * z, 0, more * y * x, 1 + more * y * y, more * y * z, 0, more * z * x, more * z * y, 1 + more * z * z, 0, 0, 0, 0, 1);
    out.multiply(larger);
  }
  second.copy(first).applyMatrix4(out);
  return out.premultiply(back.makeTranslation(first.sub(second)));
}

/** Where a needle stands for a value. Beyond the ends of its scale it stops. */
function read(scale: NeedleMove['scale'], value: number): number {
  const next = scale.findIndex(([mark]) => mark > value);
  if (next === 0) return scale[0][1];
  if (next < 0) return scale.at(-1)![1];
  const [[from, one], [to, two]] = [scale[next - 1], scale[next]];
  return one + ((two - one) * (value - from)) / (to - from);
}

export function normal([x, y, z]: Triple): Triple {
  const length = Math.hypot(x, y, z);
  return [x / length, y / length, z / length];
}
