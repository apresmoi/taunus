// Staggered finite volumes carry mass, heat and momentum through the passages measured in builds.ts.
// Valve openings use isentropic nozzle flow. At open ends, changing mass flow and turbulent jets radiate sound after Lighthill.

import type { Gas, Faults } from './types';
import { type Build, EXHAUSTS, PORT, RUNNERS } from './builds';
import { AIR_OUTSIDE as ambient, HEAT_OF_PETROL } from './gas';

const SPEED_LIMIT = 350; // m/s, estimated limit for the low Mach approximation
const TRANSFER_LIMIT = 0.25; // maximum fraction of cell mass transferred per step for stability
// m/s past the walls in the intake's 330 K, estimated: a turbulent front eats 4 to 6 m/s into the mixture, and the gas behind
// it takes seven times the room. In the hot exhaust it eats faster, but the gas grows less.
const FLAME_SPEED = 30;
const MINIMUM_HEAT = 5; // J, estimated event threshold
const QUIET_TIME = 0.005; // s, estimated separation between burns
const BAFFLE = 0.12; // m of the tube between the chambers of a silencer
// What a sound wave of 60 Hz loses in a second to the walls of a pipe of 47 mm (Kirchhoff), and in the perforated tubes
// of a silencer, where such a system swings on for five or six times (estimated).
const WALLS = 10;
const HOLES = 85;
export class Volume implements Gas {
  /** Pressure in Pa. */
  pressure = ambient;
  /** Bulk gas temperature in K. */
  temperature: number;
  /** Petrol mass fraction. */
  fuel = 0;
  /** Combustion products as a fraction of mass. */
  burnt = 0;
  /** Total gas mass in kg. */
  mass: number;
  /** Sensible energy in J. */
  energy: number;
  /** Unburnt petrol in kg. */
  petrol = 0;
  /** Combustion products in kg. */
  products = 0;
  /** Progress across a pipe cell or flame radius in a cylinder. */
  flame = 0;
  /** Heat released in this step in J. */
  released = 0;
  /** Incoming hot gas available for ignition in kg. */
  hot = 0;

  constructor(
    public volume: number,
    public wall = 300,
    public conductance = 0,
  ) {
    this.temperature = wall;
    this.mass = this.energy = 0;
    this.fill();
  }

  /** Fills it with the air outside, as hot as its walls. */
  fill() {
    this.mass = (ambient * this.volume) / (287 * this.wall);
    this.energy = this.mass * this.wall * (700 + 0.075 * this.wall);
  }

  update() {
    this.fuel = this.petrol / this.mass;
    this.burnt = this.products / this.mass;
    // Sensible energy follows a linear fit to cv of a petrol charge, J/(kg K).
    const heatCapacity = 700 + 70 * this.burnt + 600 * this.fuel;
    this.temperature = (2 * this.energy) / this.mass / (heatCapacity + Math.sqrt(heatCapacity * heatCapacity + (0.3 * this.energy) / this.mass));
    this.pressure = (this.mass * (287 - 214 * this.fuel + 3 * this.burnt) * this.temperature) / this.volume;
  }

  burn(requestedMass: number) {
    const used = Math.min(requestedMass, this.petrol, Math.max(0, (this.mass - this.products - this.petrol) / 14.6));
    this.petrol -= used;
    this.products += 15.6 * used;
    this.energy += used * HEAT_OF_PETROL;
    return used;
  }

  step(dt: number) {
    this.energy += dt * this.conductance * (this.wall - this.temperature);
    this.update();
    if (this.fuel > 0.012 && this.burnt < 0.85) {
      const equivalenceRatio = (14.6 * this.fuel) / (1 - this.burnt - this.fuel);
      if (equivalenceRatio > 0.49 && equivalenceRatio < 1.8) {
        if (!this.flame && (this.hot > this.mass * 0.001 || this.temperature > 1050)) {
          this.flame = 0.0001;
          this.hot = 0;
        }
        if (this.flame) {
          // A turbulent front sweeps the cell in roughly one cell length divided by flame speed.
          const fraction = (dt * FLAME_SPEED * (this.temperature / 330) ** 0.7) / Math.cbrt(this.volume);
          this.released += this.burn((this.mass * fraction) / 15.6) * HEAT_OF_PETROL;
          this.flame += fraction;
          this.update();
          if (this.flame > 1) this.flame = 0;
        }
      } else this.flame = 0;
    } else this.flame = 0;
    this.hot *= 0.96;
  }
}

export function transfer(firstCell: Volume, secondCell: Volume, massChange: number) {
  if (massChange < 0) {
    transfer(secondCell, firstCell, -massChange);
    return;
  }
  const movedMass = Math.min(massChange, TRANSFER_LIMIT * firstCell.mass);
  const heat = (movedMass * (firstCell.energy + firstCell.pressure * firstCell.volume)) / firstCell.mass;
  const fuel = movedMass * firstCell.fuel;
  const products = movedMass * firstCell.burnt;
  firstCell.mass -= movedMass;
  firstCell.energy -= heat;
  firstCell.petrol -= fuel;
  firstCell.products -= products;
  secondCell.mass += movedMass;
  secondCell.energy += heat;
  secondCell.petrol += fuel;
  secondCell.products += products;
  if ((firstCell.flame && firstCell.temperature > 680) || firstCell.temperature > 1900) secondCell.hot += movedMass;
}

export function port(firstCell: Volume, secondCell: Volume, area: number, dt: number) {
  // Isentropic nozzle with gamma 4/3. The pressure powers reduce to two square roots.
  const high = firstCell.pressure > secondCell.pressure ? firstCell : secondCell;
  const ratio = Math.max(0.539775, (high === firstCell ? secondCell : firstCell).pressure / high.pressure);
  const root = Math.sqrt(Math.sqrt(ratio));
  const movedMass = area * dt * Math.sqrt(((8 * high.pressure * high.mass) / high.volume) * ratio * root * root * (1 - root));
  transfer(firstCell, secondCell, high === firstCell ? movedMass : -movedMass);
  return high === firstCell ? movedMass : -movedMass;
}

// Staggered finite volumes. Pressure acts across the two half cells sharing a face.
// Advance momentum before mass (symplectic Euler), with implicit quadratic drag.
// Low Mach approximation neglects kinetic energy and recovers it as heat on mixing.
class Face {
  /** Mass flow in kg/s towards the second cell. */
  flow = 0;
  /** Open cross section in m². */
  area: number;
  /** Adjacent face towards the inlet. */
  previous?: Face;
  /** Adjacent face towards the outlet. */
  next?: Face;
  private momentum = 0;
  private delta = 0;

  constructor(
    public firstCell: Volume,
    public secondCell: Volume,
    public length: number,
    diameter: number,
    public loss: number,
    /** Of the speed of a sound wave that is lost in a second. */
    public drag: number,
  ) {
    this.area = (Math.PI * diameter * diameter) / 4;
  }
  // Upwind momentum flux on the dual mesh. At a mixing volume the incoming jet loses its direction.
  transport() {
    const density = this.flow > 0 ? this.firstCell.mass / this.firstCell.volume : this.secondCell.mass / this.secondCell.volume;
    this.momentum = (this.flow * this.flow) / (density * this.area);
  }

  advect() {
    const upstream = this.flow > 0 ? this.previous : this.next;
    this.delta = upstream ? (this.flow > 0 ? 1 : -1) * (upstream.momentum - this.momentum) : 0;
  }

  step(dt: number, open = 1) {
    const firstCell = this.firstCell;
    const secondCell = this.secondCell;
    const openArea = this.area * Math.max(0.001, open);
    const density = this.flow > 0 ? firstCell.mass / firstCell.volume : secondCell.mass / secondCell.volume;
    const velocity = this.flow / (density * openArea);
    const next =
      (this.flow + (dt * (openArea * (firstCell.pressure - secondCell.pressure) + this.delta)) / this.length) /
      (1 + (0.5 * dt * this.loss * Math.abs(velocity)) / this.length + dt * this.drag);
    const limit = openArea * density * SPEED_LIMIT;
    this.flow = Math.max(-limit, Math.min(limit, next));
    transfer(firstCell, secondCell, this.flow * dt);
  }
}

class Mouth {
  private last = 0;
  /** Pressure in Pa. */
  pressure = 0;
  private seed = 123;
  radiate(flow: number, dt: number, area: number) {
    // Compact monopole at one metre. Turbulent jet power scales as velocity to the eighth (Lighthill).
    this.seed = (Math.imul(this.seed, 1664525) + 1013904223) >>> 0;
    const velocity = flow / (1.177 * area);
    this.pressure =
      (flow - this.last) / (4 * Math.PI * dt) + area * 2e-7 * velocity * velocity * velocity * velocity * (this.seed / 4294967296 - 0.5);
    this.last = flow;
  }
}

// For the bench, group heat released in neighbouring cells into one event.
// Ignore kernels below 5 J and separate events by at least 5 ms without burning.
class Events {
  /** Number of separate burns above the energy threshold. */
  count = 0;
  /** Of the burn that goes on, in J. 0 if there is none. */
  heat = 0;
  private quiet = 0;
  step(dt: number, joules: number) {
    if (joules > 0) {
      if (this.heat < MINIMUM_HEAT && this.heat + joules >= MINIMUM_HEAT) this.count++;
      this.heat += joules;
      this.quiet = 0;
    } else if ((this.quiet += dt) > QUIET_TIME) this.heat = 0;
  }
}

/** The cells along one way of the gas, from its beginning to its end, and how far along it each of them is, from 0 to 1. */
export interface Line {
  cells: Volume[];
  /** The openings between them, one less. */
  faces: Face[];
  at: number[];
}

export class Pipes {
  /** The ways that can be looked at: to the filter, to each cylinder and from it to the collector, and on to the tail. */
  readonly lines: Record<'snorkel' | 'front' | 'middle' | 'tail', Line> & Record<'runners' | 'primaries', Line[]>;
  /** Burns in the intake. */
  backfires = new Events();
  /** Burns in the exhaust. */
  afterfires = new Events();

  /** Atmospheric reservoir shared by the open ends. */
  outside = new Volume(1000);
  /** Air cleaner volume. */
  filter: Volume;
  /** Plenum beneath the carburettor. */
  inlet = new Volume(0.00037, 330, 2);
  /** Junction before the front exhaust pipe. */
  collector = new Volume(0.00032, 600, 1);
  /** Inlet ports by cylinder. */
  inputs: Volume[] = [];
  /** Exhaust ports by cylinder. */
  outputs: Volume[] = [];
  private inletCells: Volume[] = [];
  private cells: Volume[] = [];
  private faces: Face[] = [];
  /** Radiation from the tailpipe. */
  tailpipe = new Mouth();
  /** Radiation from the snorkel. */
  intake = new Mouth();
  /** Radiation from the manifold leak. */
  exhaust = new Mouth();
  /** The two chambers of each silencer. */
  readonly front = [new Volume(0.002, 510, 3), new Volume(0.002, 500, 3)];
  /** Rear silencer chambers. */
  readonly rear = [new Volume(0.002, 420, 3), new Volume(0.002, 400, 3)];
  /** Last opening into the filter. */
  snorkel: Face;
  /** Outlet into the atmosphere. */
  tail: Face;

  constructor(build: Build) {
    this.filter = new Volume(build.remote ? 0.003 : 0.004);
    this.cells.push(this.filter, this.inlet, this.collector);
    this.snorkel = this.pipe(this.outside, this.filter, build.remote ? 0.62 : 0.21, 0.058, 2, 305, build.remote ? 4 : 2);
    const snorkel = this.lineTo(this.outside, this.snorkel);
    const runners: Line[] = [];
    const primaries: Line[] = [];
    const seconds: (Line | undefined)[] = [];
    this.inletCells.push(this.inlet, this.filter);
    const sizes = build.sp ? EXHAUSTS.headers : EXHAUSTS.cast;
    const pairs = sizes.pairs.map((length) => {
      if (!length) {
        seconds.push(undefined);
        return this.collector;
      }
      const pair = new Volume(0.00019, 640, 1);
      this.cells.push(pair);
      seconds.push(this.lineTo(pair, this.pipe(pair, this.collector, length, sizes.pair, length > 0.2 ? 4 : 1, 620, 0.5)));
      return pair;
    });
    for (let i = 0; i < 4; i++) {
      const which = i === 0 || i === 3 ? 0 : 1;
      const input = new Volume(0.00009, 345, 1);
      const output = new Volume(0.000095, 650, 1);
      this.cells.push(input, output);
      this.inputs.push(input);
      this.outputs.push(output);
      this.inletCells.push(input);
      const start = this.cells.length;
      runners.push(this.lineTo(this.inlet, this.pipe(this.inlet, input, RUNNERS[i] + PORT, 0.04, 2, 335, 0.85)));
      this.inletCells.push(...this.cells.slice(start));
      const length = sizes.primaries[i] + PORT;
      // The bends of the short cast branches cost more than those of the tubes.
      const primary = this.pipe(output, pairs[which], length, build.sp ? 0.037 : 0.035, length > 0.3 ? 4 : 2, 620, build.sp ? 0.4 : 1.2);
      primaries.push(this.lineTo(output, primary, seconds[which]));
    }
    // Both silencers have a wall inside with a tube through it, estimated.
    const { front, rear } = this;
    front[0].volume = front[1].volume = sizes.frontBox / 2;
    rear[0].volume = rear[1].volume = sizes.rearBox / 2;
    for (const chamber of [...front, ...rear]) chamber.fill();
    this.cells.push(...front, ...rear);
    const first = this.lineTo(this.collector, this.pipe(this.collector, front[0], sizes.front, 0.047, sizes.front > 1 ? 5 : 4, 540, 0.85));
    this.pipe(front[0], front[1], BAFFLE, 0.047, 1, 510, 1, HOLES);
    const middle = this.lineTo(front[1], this.pipe(front[1], rear[0], sizes.middle, 0.047, 8, 445, 0.9));
    this.pipe(rear[0], rear[1], BAFFLE, 0.044, 1, 410, 1, HOLES);
    this.tail = this.pipe(rear[1], this.outside, sizes.tail, sizes.end, 2, 380, 1, HOLES);
    this.lines = { snorkel, runners, primaries, front: first, middle, tail: this.lineTo(rear[1], this.tail) };
  }

  /** From a volume to behind the last face of a pipe, and through another pipe that follows. */
  private lineTo(from: Volume, last: Face, more?: Line): Line {
    const faces = [last];
    while (faces[0].firstCell !== from) faces.unshift(faces[0].previous!);
    const cells = [from, ...faces.map(({ secondCell }) => secondCell), ...(more?.cells.slice(1) ?? [])];
    faces.push(...(more?.faces ?? []));
    const whole = faces.reduce((sum, { length }) => sum + length, 0);
    let gone = 0;
    return { cells, faces, at: [0, ...faces.map(({ length }) => (gone += length) / whole)] };
  }

  private pipe(
    firstCell: Volume,
    secondCell: Volume,
    length: number,
    diameter: number,
    sections: number,
    wall: number,
    lossCoefficient: number,
    drag = WALLS,
  ) {
    const spacing = length / sections;
    const start = this.faces.length;
    let last = firstCell;
    for (let i = 1; i < sections; i++) {
      const cell = new Volume((spacing * Math.PI * diameter * diameter) / 4, wall, Math.PI * diameter * spacing * 75);
      this.cells.push(cell);
      this.faces.push(new Face(last, cell, spacing, diameter, lossCoefficient / sections + (0.025 * spacing) / diameter, drag));
      last = cell;
    }
    const end = new Face(last, secondCell, spacing, diameter, lossCoefficient / sections + (0.025 * spacing) / diameter, drag);
    this.faces.push(end);
    for (let i = start + 1; i < this.faces.length; i++) {
      this.faces[i].previous = this.faces[i - 1];
      this.faces[i - 1].next = this.faces[i];
    }
    return end;
  }

  step(dt: number, faults: Faults) {
    for (let i = 0; i < this.faces.length; i++) this.faces[i].transport();
    for (let i = 0; i < this.faces.length; i++) this.faces[i].advect();
    for (let i = 0; i < this.faces.length; i++) {
      const face = this.faces[i];
      face.step(dt, face === this.tail ? faults.exhaust : face === this.snorkel ? faults.airFilter : 1);
    }
    const leak = faults.exhaustLeak ? port(this.collector, this.outside, faults.exhaustLeak, dt) / dt : 0;
    if (faults.vacuumLeak) port(this.outside, this.inlet, faults.vacuumLeak, dt);
    this.burnCells(dt);
    this.radiate(dt, leak, faults);
  }

  private burnCells(dt: number) {
    let total = 0;
    let back = 0;
    for (let i = 0; i < this.cells.length; i++) {
      const cell = this.cells[i];
      cell.released = 0;
      cell.step(dt);
      total += cell.released;
    }
    if (total) for (let i = 0; i < this.inletCells.length; i++) back += this.inletCells[i].released;
    this.backfires.step(dt, back);
    this.afterfires.step(dt, Math.max(0, total - back - 1e-9));
  }

  private radiate(dt: number, leak: number, faults: Faults) {
    // Convert mouth velocity to volume flow, then multiply by ambient density for radiation.
    const tip = this.tail.firstCell;
    this.tailpipe.radiate((this.tail.flow * 1.177 * tip.volume) / tip.mass, dt, this.tail.area);
    this.intake.radiate(-this.snorkel.flow, dt, this.snorkel.area);
    this.exhaust.radiate(leak, dt, faults.exhaustLeak || 1);
    // The far field is a reservoir at fixed composition, pressure and temperature.
    this.outside.mass = (ambient * this.outside.volume) / (287 * 300);
    this.outside.energy = this.outside.mass * 300 * (700 + 0.075 * 300);
    this.outside.hot = this.outside.products = this.outside.petrol = 0;
  }
}
