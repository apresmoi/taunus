// What the parts of the running car tell each other. Everything is in SI units: metres, kilograms, seconds, kelvins,
// pascals, volts. Only angles of the engine are in degrees of the crankshaft, from 0 to 720: at 0 cylinder 1 stands at
// the top and should fire, as in cars/1983-gt-coupe/models/engine/engine.json.

/** What the driver does. From 0 to 1, unless it says something else. */
export interface Controls {
  key: 'off' | 'on' | 'start';
  /** The pedal. */
  throttle: number;
  /** The knob: 1 is pulled out. */
  choke: number;
  /** The pedal: 1 is on the floor. */
  clutch: number;
  gear: 'N' | '1' | '2' | '3' | '4' | '5' | 'R';
  brake: number;
  handbrake: number;
  /** From -1, full lock to the left, to 1. */
  steering: number;
  headlamps: 'off' | 'dipped' | 'main';
  /** The heated rear window, the heater's fan and the wipers, which all want current. */
  heatedWindow: boolean;
  heaterFan: number;
  wipers: boolean;
  horn: boolean;
  /** The stalk, or both sides at once: the hazard lights, which need no key. */
  indicators: 'off' | 'left' | 'right' | 'both';
  compressor: boolean;
}

/** What is worn, set wrongly or broken. A car as Ford made it has nothing in here. Every module reads what is its own. */
export interface Faults {
  /** Teeth by which the timing belt sits off its marks. Positive: camshaft and distributor come late. */
  beltTeeth?: number;
  /** How much of its tension the belt has left, from 1 to 0. */
  beltTension?: number;
  /** Whether the belt is torn. */
  beltTorn?: boolean;
  /** Degrees of the crankshaft by which the distributor is turned away from the right place. Positive: the spark comes earlier. */
  advance?: number;
  /** Which lead goes to which plug, if they have been mixed up: for each terminal, in firing order 1-3-4-2, the cylinder. */
  leads?: [number, number, number, number];
  /** By cylinder: its plug gets no spark, a gap in metres, or how fouled it is from 0 to 1. */
  deadPlug?: boolean[];
  plugGap?: number[];
  fouledPlug?: number[];
  /** Metres between the contacts of the breaker, how burnt they are, and whether the condenser is dead. */
  pointsGap?: number;
  burntPoints?: number;
  deadCondenser?: boolean;
  /** What is left of the coil's strength, from 1 to 0. */
  weakCoil?: number;
  stuckAdvance?: boolean;
  leakyVacuumCapsule?: boolean;
  /** Jet diameters relative to Ford's settings. Flow depends on the square of each multiplier. */
  mainJet?: number;
  idleJet?: number;
  /** Turns of the mixture screw from its normal position. */
  idleMixture?: number;
  /** Throttle opening area at rest relative to the original setting. */
  idleStop?: number;
  /** Metres above the normal float setting. */
  floatHigh?: number;
  /** Fixed closure from zero to one, overriding the control. */
  stuckChoke?: number;
  deadAcceleratorPump?: boolean;
  /** Square metres through which air gets into the manifold behind the carburettor. */
  vacuumLeak?: number;
  /** How much of the air filter and of the silencers is still open, from 1 to 0. */
  airFilter?: number;
  exhaust?: number;
  /** Square metres of a hole in the exhaust, near the manifold. */
  exhaustLeak?: number;
  /** By cylinder, square metres: past the rings, through a valve that no longer seals, and through the head gasket to the next cylinder. */
  wornRings?: number[];
  burntValve?: number[];
  headGasket?: number;
  /** Millimetres of play that the hydraulic lash adjusters leave, by cylinder. */
  lifterPlay?: number[];
  /** Wear from zero to one, increasing bearing clearance and oil leakage. */
  wornBearings?: number;
  /** Fraction of the normal oil charge remaining. */
  oilLevel?: number;
  /** Research octane number used in the autoignition delay. */
  octane?: number;
  /** Fraction of the metered liquid that cannot burn. */
  waterInFuel?: number;
  /** Fraction of normal pump strength remaining. */
  weakFuelPump?: number;
  /** Blocked fraction of the filter. */
  cloggedFuelFilter?: number;
  thermostat?: 'stuck shut' | 'stuck open';
  /** Fraction of normal heat transfer remaining. */
  radiator?: number;
  /** Fraction of a full coolant charge before any boiling losses. */
  coolant?: number;
  /** Fraction of normal belt tension remaining. */
  fanBelt?: number;
  /** What is left of the battery's charge, from 1 to 0, and whether the alternator gives nothing. */
  battery?: number;
  deadAlternator?: boolean;
  /** Whether the bulb of the front left turn signal has burnt out. */
  deadIndicator?: boolean;
  /** Severity from zero to one, increasing resistance in the return path. */
  badEarth?: number;
  /** Brush wear from zero to one. */
  wornStarter?: number;
  /** Pascals above the air outside in each cold tyre: front left, front right, rear left, rear right. Null is what Ford says. */
  tyrePressure?: [number | null, number | null, number | null, number | null];
  /** Loss of clamping force, scaled from zero to one. */
  wornClutch?: number;
  /** Damper wear from zero to one. */
  wornDampers?: number;
  /** Gear wear from zero to one, affecting synchronisation and backlash. */
  wornGearbox?: number;
  /** Extra final drive backlash, scaled from zero to one. */
  axlePlay?: number;
  /** Hydraulic pressure loss, scaled from zero to one. */
  brakes?: number;
  /** Disc runout, scaled from zero to one. */
  warpedDiscs?: number;
}

/** A gas, as far as it counts for what flows. */
export interface Gas {
  pressure: number;
  temperature: number;
  /** Which shares of its mass are petrol vapour, and gas that has burnt. The rest is air. */
  fuel: number;
  burnt: number;
}

/** Coil, breaker, distributor, leads and plugs. */
export interface Ignition {
  step(now: IgnitionNow): void;
  /** By cylinder: joules that went into its mixture during this step. */
  readonly spark: Float64Array;
  /** Amperes that it draws. */
  readonly current: number;
}

export interface IgnitionNow {
  dt: number;
  /** Rad/s of the crankshaft. */
  speed: number;
  /** Where the distributor's shaft is, in degrees of the crankshaft, after what the belt does to it. */
  distributor: number;
  /** Pascals below the air outside at the port for the vacuum advance. */
  vacuum: number;
  /** Volts at the ignition switch, and whether the starter bridges the resistor of the coil. */
  supply: number;
  bridged: boolean;
  /** What is in the cylinders, by number, from 0. */
  cylinders: readonly Gas[];
}

export interface Carburettor {
  step(now: CarburettorNow): void;
  /** Air flow into the manifold in kg/s, negative during a reverse pulse. */
  readonly air: number;
  /** Petrol vapour and mist carried with the air in kg/s. */
  readonly vapour: number;
  /** Liquid petrol deposited on the manifold walls in kg/s. */
  readonly drops: number;
  /** Kilograms of petrol a second out of its bowl. */
  readonly drawn: number;
  /** Pascals at the port for the vacuum advance. */
  readonly port: number;
}

export interface CarburettorNow {
  dt: number;
  throttle: number;
  choke: number;
  /** The air above it, behind the filter, and the manifold below. */
  above: Gas;
  below: Gas;
  /** Of its body. */
  temperature: number;
  /** Metres that the petrol stands below the edge of the bowl it should have. */
  level: number;
}

/** The timing belt, and the two shafts that it turns. */
export interface Belt {
  step(now: BeltNow): void;
  /** Where the camshaft and the distributor's shaft are, in degrees of the crankshaft from 0 to 720. */
  readonly camshaft: number;
  readonly distributor: number;
  /** Joules with which the belt has struck its sprockets or its cover during this step. */
  readonly blow: number;
}

export interface BeltNow {
  dt: number;
  crank: number;
  /** Rad/s of the crankshaft. */
  speed: number;
  /** Nm that turn the camshaft and the auxiliary shaft back: springs of the valves, oil pump, petrol pump. */
  camshaftMoment: number;
  auxiliaryMoment: number;
}

/** What the engine does in a step, for whatever makes a noise of it, or wears by it. Cylinders by number from 0. */
export interface Motion {
  crank: number;
  /** Rad/s of the crankshaft. */
  speed: number;
  camshaft: number;
  /** By cylinder: Pa, Pa/s, and N with which the piston leans on the wall, positive towards the driver's side. */
  pressure: Float64Array;
  rise: Float64Array;
  side: Float64Array;
  /** By valve, the four inlet valves first: metres that it is open, and m/s. */
  lift: Float64Array;
  valveSpeed: Float64Array;
  /** By cylinder: Pa by which the pressure jumped where the mixture went off by itself in this step. */
  knock: Float64Array;
}

/** The voices of the car. Each comes from its own place on it, so it is louder there. */
export const VOICES = ['tailpipe', 'exhaust', 'intake', 'engine', 'belt', 'starter', 'gearbox', 'axle', 'tyres', 'wind', 'brakes', 'body', 'horn', 'dash'] as const;
export type Voice = (typeof VOICES)[number];
/** A row of sound pressures in pascals, one metre from its source, for each voice. */
export type Voices = Record<Voice, Float32Array>;
