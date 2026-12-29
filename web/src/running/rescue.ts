// Puts the car down somewhere, whole again and ready to go. After a crash, too, its engine runs on as it did while all was
// well: nobody wants to wait for a starter first.

import { level } from '../sim/car';
import type { Machine } from '../sim/machine';
import { remember } from '../sim/memory';
import { route, type Spot, standing } from '../sim/road';
import type { Faults } from '../sim/types';

const RPM = 30 / Math.PI;
const [RUNS, IDLES] = [620, 1000]; // rpm of the slowest engine that runs well, and of the fastest one that only idles

export class Rescue {
  /** How the engine ran while all was well, and whether it idled. */
  private well: { idles: boolean; again: () => void } | null = null;

  constructor(private readonly machine: Machine) {}

  private get rpm(): number {
    return this.machine.engine.motion.speed * RPM;
  }

  /** Keeps how the engine runs now, if all is well: rather one that idles, as it is to stand still where it is put down. To be asked about once a second. */
  keep() {
    const { rpm, machine } = this;
    const { car, controls, engine, belt, ignition, carburettor, petrol, electrics, oil, cooling, noises, mounts, build, faults } = machine;
    if (car.crashed || controls.key !== 'on' || rpm < RUNS) return;
    const idles = controls.gear === 'N' && rpm < IDLES;
    if (this.well?.idles && !idles) return;
    this.well = { idles, again: remember([engine, belt, ignition, carburettor, petrol, electrics, oil, cooling, noises, mounts], [build, faults]) };
  }

  /** Puts it in its lane, or for null on the flat floor of the workshop, with nothing wrong but these. */
  put(spot: Spot | null, faults: Faults) {
    const { machine, well } = this;
    const { car, controls } = machine;
    const hasStalled = this.rpm < RUNS && controls.key !== 'start';
    if (well && (car.crashed || (spot && hasStalled))) {
      well.again();
      controls.key = 'on';
    }
    car.repair();
    machine.change(faults);
    car.road = spot ? route : level;
    const { x, z, heading } = spot ? standing(spot) : { x: 0, z: 0, heading: 0 };
    car.put(x, z, heading);
    Object.assign(controls, { gear: 'N', throttle: 0, clutch: 1, brake: 0, steering: 0 });
  }
}
