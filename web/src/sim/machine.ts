// The whole car while it runs: every part of it, and what they do to each other in each sample of sound.

import { TimingBelt } from './belt';
import { build, type Build } from './builds';
import { Car, type Road } from './car';
import { cars, type CarSpec } from './cars';
import { Carb, type Model } from './carburettor';
import { Cooling } from './cooling';
import { Electrics } from './electrics';
import { Engine } from './engine';
import { AIR_OUTSIDE } from './gas';
import { Distributor, initialTiming } from './ignition';
import { Dash } from './dash';
import { Horns } from './horns';
import { Mounts } from './mounts';
import { Noises } from './noises';
import { Oil, viscosity } from './oil';
import { Petrol } from './petrol';
import { type Controls, type Faults, VOICES, type Voices } from './types';

const OFTEN = 8; // samples from one look at the currents to the next
const SELDOM = 240; // samples from one look at oil and water to the next
const WARM = { water: 361, oil: 363, head: 385, walls: 372, manifold: 325 };
const NEARBY = 0.4; // of the manifold's heat gets to the petrol in the pump and its hoses, estimated
const SKIN = 38; // kelvins by which the inner face of a cylinder is hotter than the metal behind it, at the heat of idling

export const REST: Controls = {
  key: 'off', throttle: 0, choke: 0, clutch: 0, gear: 'N', brake: 0, handbrake: 1, steering: 0,
  headlamps: 'off', heatedWindow: false, heaterFan: 0, wipers: false, horn: false, indicators: 'off', compressor: false,
};

export interface MachineOptions {
  /** The id of the version in docs/family/family.json. */
  version: string;
  faults?: Faults;
  /** Kelvins that it has stood in, or warm from driving. */
  start?: number | 'warm';
  road?: Road;
  /** Steps a second. */
  rate?: number;
}

/** How far the choke has to be shut by the temperature of the coolant: hardly less until the engine is nearly warm. Tried out with bench/cold.ts. */
const CHOKE = [[268, 0.93], [293, 0.83], [313, 0.8], [323, 0.78], [333, 0.62], [342, 0]];
export function neededChoke(water: number): number {
  const next = CHOKE.findIndex(([kelvins]) => kelvins > water);
  if (next <= 0) return next ? 0 : CHOKE[0][1];
  const [[from, one], [to, two]] = [CHOKE[next - 1], CHOKE[next]];
  return one + ((two - one) * (water - from)) / (to - from);
}

export class Machine {
  readonly spec: CarSpec;
  readonly build: Build;
  readonly engine: Engine;
  readonly belt: TimingBelt;
  readonly ignition: Distributor;
  readonly carburettor: Carb;
  readonly petrol: Petrol;
  readonly electrics: Electrics;
  readonly oil: Oil;
  readonly cooling: Cooling;
  readonly noises: Noises;
  readonly horns = new Horns();
  readonly dash = new Dash();
  readonly mounts = new Mounts();
  readonly car: Car;
  readonly controls: Controls = { ...REST };
  readonly faults: Faults;
  readonly dt: number;
  /** Whether the coolant opens the choke, or a knob on the dashboard (docs/catalogue, pages 268 to 274). */
  readonly hasAutomaticChoke: boolean;
  /** Seconds since it was made. */
  time = 0;
  private count = 0;
  private heat = 0;
  private load = 0;

  constructor({ version, faults = {}, start = 'warm', road, rate = 48000 }: MachineOptions) {
    this.spec = cars.find(({ id }) => id === version) ?? cars[cars.length - 1];
    const { variant, year } = this.spec;
    // Only the late sports carburettor belongs to the five-speed.
    const model: Model = variant === '2.0' ? 'galileo' : variant === '2.3' ? 'solex' : this.spec.id.includes('sp5') ? 'sp5' : 'sp';
    this.dt = 1 / rate;
    this.hasAutomaticChoke = variant === '2.3 SP' || (variant === '2.3' && year >= 1981);
    this.faults = faults;
    this.build = build(variant, year);
    this.belt = new TimingBelt(faults);
    this.ignition = new Distributor(faults, year < 1981 ? initialTiming.early : this.build.sp ? initialTiming.sp : initialTiming.manual);
    this.carburettor = new Carb(model, faults);
    this.petrol = new Petrol(faults);
    this.electrics = new Electrics(faults, year >= 1981 && variant !== '2.0', variant !== '2.0');
    this.engine = new Engine(this.build, this.belt, this.ignition, this.carburettor, faults);
    const ambient = start === 'warm' ? 293.15 : start;
    this.oil = new Oil(faults, 40, start === 'warm' ? 60 : undefined);
    this.cooling = new Cooling(faults, ambient, variant === '2.0' ? 8.4 : 8.6);
    if (start === 'warm') Object.assign(this.cooling, WARM);
    this.electrics.temperature = ambient;
    this.noises = new Noises(faults, this.build.bore, this.dt);
    this.car = new Car(this.spec, road);
  }

  /** From now on something else is wrong with it. */
  change(faults: Faults) {
    const { faults: before, electrics, cooling, belt } = this;
    if (faults.battery !== before.battery) electrics.charge = (faults.battery ?? 1) * electrics.capacity;
    if (faults.coolant !== before.coolant) cooling.fill(faults.coolant ?? 1);
    if ((before.beltTorn && !faults.beltTorn) || (faults.beltTension ?? 1) > (before.beltTension ?? 1)) {
      belt.renew();
      this.engine.takeUp();
    }
    for (const key of Object.keys(before) as (keyof Faults)[]) if (!(key in faults)) delete before[key];
    Object.assign(before, faults);
  }

  /** Runs it on by one sample, and writes what can be heard of it at `index`. */
  step(voices: Voices, index: number) {
    const { dt, controls, engine, electrics, petrol, cooling, oil, car } = this;
    const { carbNow, ignitionNow, motion } = engine;
    if (this.count % OFTEN === 0) electrics.step(dt * OFTEN, motion.speed, controls, this.ignition.current);
    if (this.count % SELDOM === 0) this.slowly(dt * SELDOM);
    this.count++;
    this.time += dt;

    carbNow.throttle = controls.throttle;
    carbNow.choke = this.hasAutomaticChoke ? neededChoke(cooling.water) : controls.choke;
    carbNow.level = petrol.level;
    ignitionNow.supply = electrics.supply;
    ignitionNow.bridged = electrics.bridged;
    engine.spilt = petrol.overflow;
    engine.step(dt, electrics.starterMoment - electrics.alternatorMoment - this.load);
    for (let i = 0; i < 4; i++) this.heat += engine.cylinders[i].heat * dt;
    petrol.step(dt, this.belt.distributor, cooling.ambient + NEARBY * (cooling.manifold - cooling.ambient), this.carburettor.drawn);

    this.noises.step(motion, voices, index, this.belt.blow, cooling.walls, oil, electrics.bridged, engine, electrics);
    this.load = car.step(dt, motion.speed, controls, this.faults, voices, index);
    // The gearbox leans on the block with what it makes more of the clutch's moment.
    const { drive } = car;
    const more = drive.gear ? this.spec.ratios[drive.gear + 1] - 1 : -1;
    this.mounts.step(dt, engine.shaft.torque + drive.clutch * more);
    voices.tailpipe[index] = engine.tailpipe;
    voices.exhaust[index] = engine.exhaust;
    this.horns.step(dt, controls.horn, electrics.voltage);
    voices.horn[index] = this.horns.sound;
    this.dash.step(dt, electrics.flasher.isClosed, controls.wipers && electrics.supply > 6);
    voices.dash[index] = this.dash.sound;
  }

  /** Runs on by so many samples. */
  run(samples: number, voices: Voices) {
    for (let i = 0; i < samples; i++) this.step(voices, i);
  }

  /** Oil, water and heat take their time. */
  private slowly(dt: number) {
    const { engine, oil, cooling, belt, car, electrics } = this;
    const { shaft, motion, carbNow } = engine;
    oil.step(dt, belt.pumpSpeed, cooling.oil);
    cooling.step(dt, motion.speed, Math.abs(car.speed), this.heat / dt, undefined, shaft.friction * motion.speed * 0.6);
    this.heat = 0;
    engine.beltNow.auxiliaryMoment = oil.moment + 0.4;
    // Half of the friction is in films of oil, which are thicker when it is cold: twice as much in all at 20 °C, three
    // times at the freezing point (Heywood, chapter 13).
    shaft.thick = 0.55 + 0.45 * (viscosity(cooling.oil) / 14) ** 0.36;
    engine.wall = cooling.walls + SKIN;
    carbNow.temperature = cooling.manifold;
    car.vacuum = Math.max(0, AIR_OUTSIDE - engine.pipes.inlet.pressure);
    electrics.temperature += (cooling.manifold - electrics.temperature) * dt * 0.001;
  }
}

export function makeVoices(samples: number): Voices {
  return Object.fromEntries(VOICES.map((voice) => [voice, new Float32Array(samples)])) as Voices;
}
