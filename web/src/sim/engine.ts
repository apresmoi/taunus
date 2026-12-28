// One sample begins at the belt and ends with a new crank speed. The four cylinders share the pipes,
// so each sees the gas left by its predecessors in cylinder number order. Geometry comes from builds.ts.

import type { Build } from './builds';
import type { Belt, Ignition, Carburettor, Faults, Motion, BeltNow, IgnitionNow, CarburettorNow } from './types';
import { Pipes, port, transfer } from './pipes';
import { Cylinder } from './cylinder';
import { Crank } from './crank';
import { valves } from './valves';
import { WallFilm } from './petrol';

const VAPOUR_HEAT = 1300; // J/(kg K), estimated for petrol vapour
const EVAPORATION = 180000; // J/kg drawn from the gas, estimated

export class Engine {
  /** Intake and exhaust passages shared by all cylinders. */
  pipes: Pipes;
  /** In cylinder number order, starting at zero. */
  cylinders: Cylinder[];
  /** Crank torque and friction. */
  shaft = new Crank();
  /** State shared with the belt, sound and instruments. */
  motion: Motion = {
    speed: 0,
    crank: 0,
    camshaft: 0,
    pressure: new Float64Array(4).fill(101325),
    rise: new Float64Array(4),
    side: new Float64Array(4),
    lift: new Float64Array(8),
    valveSpeed: new Float64Array(8),
    knock: new Float64Array(4),
  };
  /** Shaft positions and opposing torques passed to the belt. */
  beltNow: BeltNow = { dt: 0, crank: 0, speed: 0, camshaftMoment: 0, auxiliaryMoment: 2 };
  /** Electrical supply, timing and cylinder conditions. */
  ignitionNow: IgnitionNow;
  /** Throttle, choke and gas on both sides of the carburettor. */
  carbNow: CarburettorNow;
  private first = true;
  /** Of the metal that the gas in the cylinders touches. */
  wall = 410;
  /** Liquid petrol on the inlet walls. */
  readonly film = new WallFilm();
  /** Petrol that runs into the manifold because the bowl is too full, kg/s. */
  spilt = 0;
  /** Whether a dynamometer holds the crank speed constant. */
  fixed = false;
  /** Open area in m² for each removed spark plug. */
  plugHoles = new Float64Array(4);
  /** Sound pressure in Pa one metre from the tailpipe. */
  tailpipe = 0;
  /** Sound pressure in Pa one metre from the snorkel. */
  intake = 0;
  /** Sound pressure in Pa one metre from an exhaust leak. */
  exhaust = 0;

  constructor(
    public build: Build,
    public belt: Belt,
    public ignition: Ignition,
    public carb: Carburettor,
    public faults: Faults = {},
  ) {
    this.pipes = new Pipes(build);
    this.cylinders = [0, 1, 2, 3].map((i) => new Cylinder(build, i));
    this.ignitionNow = { dt: 0, speed: 0, distributor: 0, vacuum: 0, supply: 13.8, bridged: false, cylinders: this.cylinders };
    this.carbNow = {
      dt: 0,
      throttle: 0,
      choke: 0,
      above: this.pipes.filter,
      below: this.pipes.inlet,
      temperature: 320,
      level: 0,
    };
  }

  /** Somebody has put the shafts into another place: the valves are where they are now, and did not get there in one step. */
  takeUp() {
    this.first = true;
  }

  step(dt: number, external = 0) {
    const { motion, pipes, beltNow, ignitionNow, carbNow, faults } = this;
    beltNow.dt = carbNow.dt = ignitionNow.dt = dt;
    beltNow.crank = motion.crank;
    beltNow.speed = ignitionNow.speed = motion.speed;
    this.belt.step(beltNow);
    motion.camshaft = this.belt.camshaft;
    beltNow.camshaftMoment = valves(motion, dt, this.build.duration, faults);
    // There is no spring impulse when we first take up the position of the shafts.
    if (this.first) {
      beltNow.camshaftMoment = 0;
      motion.valveSpeed.fill(0);
      this.first = false;
    }
    this.carb.step(carbNow);
    ignitionNow.distributor = this.belt.distributor;
    ignitionNow.vacuum = 101325 - this.carb.port;
    this.ignition.step(ignitionNow);
    this.fillInlet(dt);
    this.shaft.begin();

    for (let i = 0; i < 4; i++) {
      const cylinder = this.cylinders[i];
      if (i < 3 && faults.headGasket) port(cylinder, this.cylinders[i + 1], faults.headGasket, dt);
      cylinder.stepCylinder(dt, motion, pipes, faults, this.ignition.spark[i], this.wall, this.plugHoles[i]);
      this.shaft.piston(cylinder.piston, i, motion, this.build);
    }
    pipes.step(dt, faults);
    this.tailpipe = pipes.tailpipe.pressure;
    this.intake = pipes.intake.pressure;
    this.exhaust = pipes.exhaust.pressure;
    this.shaft.step(dt, motion, this.build, external, this.fixed);
  }

  private fillInlet(dt: number) {
    const { pipes, carbNow } = this;
    const inlet = pipes.inlet;
    transfer(pipes.filter, inlet, this.carb.air * dt);
    const petrol = dt * (this.film.step(dt, this.carb.drops + this.spilt, carbNow.temperature) + Math.max(0, this.carb.vapour));
    inlet.mass += petrol;
    inlet.petrol += petrol;
    inlet.energy += petrol * (VAPOUR_HEAT * carbNow.temperature - EVAPORATION);
  }
}
