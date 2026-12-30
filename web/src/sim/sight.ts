// What can be seen of the running car at one moment, as a row of numbers: small enough to be sent to the picture sixty
// times a second, and to keep the last turns of the engine on film.

import { wheelbase } from './cars';
import type { Machine } from './machine';
import type { Line } from './pipes';
import { isLoose, SURFACES } from './tyre';

/**
 * The pipes that gas goes through, and at how many places it is looked at along each, evenly from its beginning to its
 * end: into the air filter, from the manifold to each cylinder, from each cylinder to where all exhaust pipes have met,
 * on to the first silencer, to the second, and out.
 */
export const STATIONS = { snorkel: 2, runners: 4 * 3, primaries: 4 * 6, front: 6, middle: 9, tail: 3 } as const;
export type LineName = keyof typeof STATIONS;
/** Where the places of a line begin among all of them. */
export const FIRST = {} as Record<LineName, number>;
let stations = 0;
for (const name of Object.keys(STATIONS) as LineName[]) {
  FIRST[name] = stations;
  stations += STATIONS[name];
}

/** The names of the numbers, in their order. Those with a count are there once for each cylinder, barrel, wheel or place along the pipes. */
const FIELDS = {
  time: 1, crank: 1, speed: 1, camshaft: 1, distributor: 1, advance: 1, torque: 1,
  // By cylinder
  pressure: 4, temperature: 4, fuel: 4, burnt: 4, flame: 4, burned: 4, inletLift: 4, exhaustLift: 4, inflow: 4, outflow: 4, spark: 4, knock: 4,
  // The gas in the port before each inlet valve, and behind each exhaust valve
  portFuel: 4, portBurnt: 4, portFlame: 4, portTemperature: 4, headerFuel: 4, headerTemperature: 4, headerPressure: 4, headerFlame: 4,
  manifoldPressure: 1, manifoldFuel: 1, manifoldTemperature: 1, manifoldFlame: 1, filterPressure: 1, intakeFlow: 1,
  collectorTemperature: 1, collectorPressure: 1, frontSilencer: 1, rearSilencer: 1, tailFlow: 1, tailTemperature: 1,
  backfires: 1, afterfires: 1,
  // By barrel
  barrelAir: 2, barrelPetrol: 2, barrelMain: 2, barrelIdle: 2, barrelSquirt: 2, barrelPlate: 2, chokePlate: 1, spit: 1,
  bowl: 1, film: 1, tank: 1, pump: 1, pumpFlow: 1, linePressure: 1, returned: 1,
  pointsClosed: 1, primaryCurrent: 1, secondaryVoltage: 1, terminal: 1, rotor: 1,
  voltage: 1, batteryCurrent: 1, charge: 1, starterCurrent: 1, starterEngaged: 1, alternatorCurrent: 1, alternatorSpeed: 1, chargeLamp: 1, lamps: 1, mainBeam: 1,
  // The turn signals of each side, the front left one by itself, as its bulb can be dead, and the stalk: 1 down for left, -1 up for right
  signalLeft: 1, signalFrontLeft: 1, signalRight: 1, stalk: 1,
  water: 1, head: 1, waterNeedle: 1, thermostat: 1, steam: 1, oilPressure: 1, oilTemperature: 1, oilLamp: 1,
  beltSwing: 1, beltJumps: 1,
  key: 1, wiper: 1, rocking: 1, acceleratorPedal: 1, clutchPedal: 1, brakePedal: 1, handbrake: 1, inputAngle: 1, outputAngle: 1,
  x: 1, y: 1, z: 1, yaw: 1, roll: 1, pitch: 1, roadSpeed: 1, lateral: 1, rack: 1, steeringMoment: 1, crashed: 1, placed: 1, coolantLeak: 1, oilLeak: 1, gear: 1, clutchMoment: 1, clutchHeat: 1, shaftSpeed: 1,
  // At all places along the pipes: Pa, K, shares of petrol and of burnt gas, how far a flame has come, and m/s
  gasPressure: stations, gasTemperature: stations, gasFuel: stations, gasBurnt: stations, gasFlame: stations, gasSpeed: stations,
  wheelAngle: 4, wheelSpeed: 4, wheelLift: 4, wheelTravel: 4, wheelLoad: 4, loose: 4, soil: 4, sink: 4, wheelSteer: 4, tyreDeflection: 4, tyreBulge: 4, tyrePressure: 4, tyreLateral: 4, tyreSlip: 4, brakeHeat: 4,
  wheelBack: 4, wheelIn: 4, glassBroken: 1,
} as const;
export type Field = keyof typeof FIELDS;

const places = {} as Record<Field, number>;
let count = 0;
for (const field of Object.keys(FIELDS) as Field[]) {
  places[field] = count;
  count += FIELDS[field];
}
/** Where each of them is in a row, and how long a row is. */
export const AT: Readonly<Record<Field, number>> = places;
export const WIDTH = count;

/** The positions of the key, in the order of their numbers. */
export const KEYS = ['off', 'on', 'start'] as const;

const RPM = 30 / Math.PI;
/** Radians after which the angles of shafts begin again: so many turns that a jump in what they drive is rare. */
const ROUNDS = 2000 * Math.PI;

const every = (field: Field) => Array.from({ length: FIELDS[field] }, (_, i) => AT[field] + i);
/** What goes round, and how much a turn of it is. The engine only turns forwards, the wheels go the shorter way. */
const ROUND: [at: number, turn: number, both: boolean][] = [
  ...(['crank', 'camshaft', 'distributor'] as const).map((field): [number, number, boolean] => [AT[field], 720, false]),
  [AT.yaw, 2 * Math.PI, true],
  [AT.roll, 2 * Math.PI, true],
  [AT.pitch, 2 * Math.PI, true],
  [AT.rotor, 360, false],
  ...(['inputAngle', 'outputAngle'] as const).map((field): [number, number, boolean] => [AT[field], ROUNDS, true]),
  ...every('wheelAngle').map((at): [number, number, boolean] => [at, 2 * Math.PI, true]),
];
/** What has nothing between one number and the next. */
const STEPS = (['spark', 'backfires', 'afterfires', 'pointsClosed', 'starterEngaged', 'oilLamp', 'beltJumps', 'gear', 'key', 'crashed', 'glassBroken', 'loose', 'soil'] as const).flatMap(every);
const KICKED_BACK = 0.97; // of a turn forwards is a little backwards

/** Writes into `out` what is to be seen between two moments, by so much of the way from the first to the second. */
export function blend(one: Float32Array, two: Float32Array, share: number, out: Float32Array) {
  // Between two places where it has been put down there is no way.
  if (one[AT.placed] !== two[AT.placed]) return out.set(share < 1 ? one : two);
  for (let i = 0; i < WIDTH; i++) out[i] = one[i] + (two[i] - one[i]) * share;
  for (const at of STEPS) out[at] = share < 1 ? one[at] : two[at];
  for (const [at, turn, both] of ROUND) {
    let way = (((two[at] - one[at]) % turn) + turn) % turn;
    if (way > turn * (both ? 0.5 : KICKED_BACK)) way -= turn;
    const value = one[at] + way * share;
    out[at] = at === AT.yaw || at === AT.pitch || at === AT.roll ? value : ((value % turn) + turn) % turn;
  }
}

/** Writes down what is to be seen of a car now, into `row` from `at` on. */
export function look(machine: Machine, row: Float32Array, at = 0) {
  const { engine, ignition, carburettor, petrol, electrics, cooling, oil, belt, car } = machine;
  const { motion, pipes, cylinders, shaft } = engine;
  const set = (field: Field, value: number, i = 0) => (row[at + AT[field] + i] = value);
  set('time', machine.time);
  set('crank', motion.crank);
  set('speed', motion.speed * RPM);
  set('camshaft', motion.camshaft);
  set('distributor', belt.distributor);
  set('advance', ignition.advance);
  set('torque', shaft.torque);
  for (let i = 0; i < 4; i++) {
    const cylinder = cylinders[i];
    set('pressure', cylinder.pressure, i);
    set('temperature', cylinder.temperature, i);
    set('fuel', cylinder.fuel, i);
    set('burnt', cylinder.burnt, i);
    set('flame', cylinder.fire.radius, i);
    set('burned', cylinder.fire.progress, i);
    set('inletLift', motion.lift[i], i);
    set('exhaustLift', motion.lift[i + 4], i);
    set('inflow', cylinder.net / machine.dt, i);
    set('outflow', cylinder.out / machine.dt, i);
    set('spark', ignition.sparking(i), i);
    set('knock', Math.abs(cylinder.fire.ring), i);
    const { [i]: input } = pipes.inputs;
    const { [i]: output } = pipes.outputs;
    set('portFuel', input.fuel, i);
    set('portBurnt', input.burnt, i);
    set('portFlame', input.flame, i);
    set('portTemperature', input.temperature, i);
    set('headerFuel', output.fuel, i);
    set('headerTemperature', output.temperature, i);
    set('headerPressure', output.pressure, i);
    set('headerFlame', output.flame, i);
  }
  const { inlet, collector, filter, front, rear, tail, snorkel } = pipes;
  set('manifoldPressure', inlet.pressure);
  set('manifoldFuel', inlet.fuel);
  set('manifoldTemperature', inlet.temperature);
  set('manifoldFlame', inlet.flame);
  set('filterPressure', filter.pressure);
  set('intakeFlow', snorkel.flow);
  set('collectorTemperature', collector.temperature);
  set('collectorPressure', collector.pressure);
  set('frontSilencer', front[0].pressure);
  set('rearSilencer', rear[0].pressure);
  set('tailFlow', tail.flow);
  set('tailTemperature', tail.firstCell.temperature);
  set('backfires', pipes.backfires.count);
  set('afterfires', pipes.afterfires.count);
  let spit = 0;
  carburettor.barrels.forEach((barrel, i) => {
    set('barrelAir', barrel.air, i);
    set('barrelPetrol', barrel.petrol, i);
    set('barrelMain', barrel.main + barrel.power, i);
    set('barrelIdle', barrel.idle + barrel.progression, i);
    set('barrelSquirt', barrel.squirt, i);
    set('barrelPlate', barrel.throttle, i);
    spit += barrel.spit;
  });
  set('chokePlate', carburettor.choke);
  set('spit', spit);
  set('bowl', petrol.level);
  set('film', engine.film.mass);
  set('tank', petrol.tank);
  set('pump', petrol.diaphragm);
  set('pumpFlow', petrol.delivery);
  set('linePressure', petrol.pressure);
  set('returned', petrol.returned);
  set('pointsClosed', Number(ignition.closed));
  set('primaryCurrent', ignition.primaryCurrent);
  set('secondaryVoltage', ignition.secondaryVoltage);
  set('terminal', ignition.terminal);
  set('rotor', ignition.rotor);
  set('voltage', electrics.voltage);
  set('batteryCurrent', electrics.batteryCurrent);
  set('charge', electrics.charge / electrics.capacity);
  set('starterCurrent', electrics.starterCurrent);
  set('starterEngaged', electrics.solenoid);
  set('alternatorCurrent', electrics.alternatorCurrent);
  set('alternatorSpeed', electrics.alternatorSpeed);
  set('chargeLamp', electrics.chargeLamp);
  set('lamps', electrics.brightness);
  set('mainBeam', Number(machine.controls.headlamps === 'main') * electrics.brightness);
  set('water', cooling.water);
  set('head', cooling.head);
  set('waterNeedle', cooling.needle);
  set('thermostat', cooling.thermostat);
  set('steam', cooling.lost);
  set('oilPressure', oil.pressure);
  set('oilTemperature', cooling.oil);
  set('oilLamp', Number(oil.lamp));
  set('beltSwing', belt.swing);
  set('beltJumps', belt.slipped);
  const { controls } = machine;
  set('wiper', machine.dash.wiper);
  set('signalLeft', electrics.signalLeft);
  set('signalRight', electrics.signalRight);
  set('signalFrontLeft', machine.faults.deadIndicator ? 0 : electrics.signalLeft);
  set('stalk', controls.indicators === 'left' ? 1 : controls.indicators === 'right' ? -1 : 0);
  set('key', KEYS.indexOf(controls.key));
  set('rocking', machine.mounts.lean);
  set('acceleratorPedal', controls.throttle);
  set('clutchPedal', controls.clutch);
  set('brakePedal', controls.brake);
  set('handbrake', controls.handbrake);
  set('inputAngle', car.drive.inputAngle % ROUNDS);
  set('outputAngle', car.drive.outputAngle % ROUNDS);
  // The models have their origin on the road midway between the wheels, a little behind the centre of gravity and below it.
  const { spec } = car;
  const back = (spec.frontShare - 0.5) * wheelbase;
  set('x', car.x - back * car.zx - spec.height * car.yx);
  set('y', car.y + spec.height * (1 - car.yy) - back * car.zy);
  set('z', car.z - back * car.zz - spec.height * car.yz);
  set('yaw', car.yaw);
  set('roll', car.roll);
  set('pitch', car.pitch);
  set('roadSpeed', car.speed);
  set('lateral', car.lateral);
  set('rack', car.rack);
  set('steeringMoment', car.steeringMoment);
  set('coolantLeak', car.crushed.front > 0.23 ? (machine.faults.coolant ?? 1) : 0);
  set('oilLeak', car.sumpSplit ? (machine.faults.oilLevel ?? 1) : 0);
  set('crashed', Number(car.crashed || car.yy < 0));
  set('glassBroken', Number(car.glassBroken));
  set('placed', car.placed);
  set('gear', car.drive.gear);
  set('clutchMoment', car.drive.clutch);
  set('clutchHeat', car.drive.temperature);
  set('shaftSpeed', car.drive.output * RPM);
  const { lines } = pipes;
  along(lines.snorkel, row, at, FIRST.snorkel, STATIONS.snorkel);
  for (let i = 0; i < 4; i++) {
    along(lines.runners[i], row, at, FIRST.runners + (i * STATIONS.runners) / 4, STATIONS.runners / 4);
    along(lines.primaries[i], row, at, FIRST.primaries + (i * STATIONS.primaries) / 4, STATIONS.primaries / 4);
  }
  along(lines.front, row, at, FIRST.front, STATIONS.front);
  along(lines.middle, row, at, FIRST.middle, STATIONS.middle);
  along(lines.tail, row, at, FIRST.tail, STATIONS.tail);
  car.wheels.forEach((wheel, i) => {
    set('wheelAngle', wheel.angle % (2 * Math.PI), i);
    set('wheelSpeed', wheel.speed, i);
    set('wheelLift', wheel.lift, i);
    set('wheelTravel', wheel.compression, i);
    set('loose', Number(isLoose(wheel.ground.surface)), i);
    set('soil', SURFACES.indexOf(wheel.ground.surface), i);
    set('sink', wheel.sink, i);
    set('wheelLoad', wheel.load, i);
    set('wheelSteer', wheel.steer, i);
    set('wheelBack', car.knocked[i].back, i);
    set('wheelIn', car.knocked[i].in, i);
    set('tyreDeflection', wheel.deflection, i);
    set('tyreBulge', wheel.bulge, i);
    set('tyrePressure', wheel.pressure, i);
    set('tyreLateral', wheel.lateral, i);
    set('tyreSlip', wheel.squeal, i);
    set('brakeHeat', wheel.brakeHeat, i);
  });
}

/** Looks at the gas in a line at `count` places, the first of which is number `first` among all. */
function along({ cells, faces, at: places }: Line, row: Float32Array, at: number, first: number, count: number) {
  let cell = 0;
  for (let i = 0; i < count; i++) {
    const wanted = i / (count - 1);
    while (cell < faces.length - 1 && places[cell + 1] < wanted) cell++;
    const share = (wanted - places[cell]) / (places[cell + 1] - places[cell]);
    const [one, two] = [cells[cell], cells[cell + 1]];
    const between = (field: Field, a: number, b: number) => (row[at + AT[field] + first + i] = a + (b - a) * share);
    between('gasPressure', one.pressure, two.pressure);
    between('gasTemperature', one.temperature, two.temperature);
    between('gasFuel', one.fuel, two.fuel);
    between('gasBurnt', one.burnt, two.burnt);
    between('gasFlame', one.flame, two.flame);
    const { flow, area } = faces[cell];
    const from = flow > 0 ? one : two;
    row[at + AT.gasSpeed + first + i] = (flow * from.volume) / (from.mass * area);
  }
}

/** One moment of it, to read. */
export class Sight {
  constructor(private readonly row: Float32Array, private readonly at = 0) {}

  get(field: Field, i = 0): number {
    return this.row[this.at + AT[field] + i];
  }
}

/** The last turns of the engine, a picture for every so many degrees. */
export class Film {
  /** How many degrees of the crankshaft lie between two pictures. */
  static readonly STEP = 4;
  /** Pictures for four strokes. */
  static readonly CYCLE = 720 / Film.STEP;
  private readonly rows: Float32Array;
  private taken = 0;
  private last = -1;

  constructor(private readonly cycles = 3) {
    this.rows = new Float32Array(cycles * Film.CYCLE * WIDTH);
  }

  /** Takes a picture if the crankshaft has come far enough. */
  watch(machine: Machine) {
    const now = Math.floor(machine.engine.motion.crank / Film.STEP);
    if (now === this.last) return;
    this.last = now;
    look(machine, this.rows, (this.taken % (this.cycles * Film.CYCLE)) * WIDTH);
    this.taken++;
  }

  /** The last four strokes or more, in their order. Null until there are any. */
  develop(cycles = 1): Float32Array<ArrayBuffer> | null {
    const wanted = cycles * Film.CYCLE;
    if (this.taken < wanted) return null;
    const all = this.cycles * Film.CYCLE;
    const out = new Float32Array(wanted * WIDTH);
    for (let i = 0; i < wanted; i++) {
      const from = ((this.taken - wanted + i) % all) * WIDTH;
      out.set(this.rows.subarray(from, from + WIDTH), i * WIDTH);
    }
    return out;
  }
}
