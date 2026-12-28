// Each cylinder exchanges gas through its valves and leaks while the piston does work on the charge.
// Hohenberg heat transfer sets the wall loss. Combustion then changes the pressure acting on the crank.

import type { Build } from './builds';
import type { Motion, Faults } from './types';
import { Volume, port, type Pipes } from './pipes';
import { Piston, fires } from './crank';
import { opening } from './valves';
import { Flame } from './flame';

const RING_GAP = 3.4e-7; // m² of equivalent opening past sound rings, estimated

export class Cylinder extends Volume {
  /** Position and leverage at the current crank angle. */
  piston = new Piston();
  /** Flame front and knock for this cylinder. */
  fire: Flame;
  /** Kilograms entering through the inlet valve this step. */
  net = 0;
  /** Kilograms leaving through the exhaust valve this step. */
  out = 0;
  /** Watts passing from the charge to the metal. */
  heat = 0;
  private sample = 0;
  private coefficient = 0;

  constructor(
    private readonly build: Build,
    private readonly index: number,
  ) {
    super(build.clearance, 350);
    this.piston.position(-fires[index]);
    this.volume += build.area * this.piston.height;
    this.mass = (this.volume * this.pressure) / (287 * this.temperature);
    this.energy = this.mass * 350 * (700 + 0.075 * 350);
    this.fire = new Flame(1537 + index * 347);
  }

  stepCylinder(dt: number, motion: Motion, pipes: Pipes, faults: Faults, spark: number, wall: number, hole: number) {
    const index = this.index;
    const build = this.build;
    this.piston.position(motion.crank - fires[index]);
    const volume = build.clearance + build.area * this.piston.height;
    this.energy -= this.pressure * (volume - this.volume);
    this.volume = volume;
    const inletArea = opening(motion.lift[index], true);
    const exhaustArea = opening(motion.lift[index + 4], false) + (faults.burntValve?.[index] ?? 0);
    this.net = inletArea ? port(pipes.inputs[index], this, inletArea, dt) : 0;
    this.out = exhaustArea ? port(this, pipes.outputs[index], exhaustArea, dt) : 0;
    port(this, pipes.outside, RING_GAP + (faults.wornRings?.[index] ?? 0) + hole, dt);
    // Hohenberg heat transfer, V in m³, p in bar, mean piston speed in m/s.
    if (!(this.sample++ & 7))
      this.coefficient = 130 * volume ** -0.06 * (this.pressure / 1e5) ** 0.8 * this.temperature ** -0.4 * (1.4 + 0.0253 * motion.speed) ** 0.8;
    this.heat = this.coefficient * (2.25 * build.area + Math.PI * build.bore * this.piston.height) * (this.temperature - wall);
    this.energy -= dt * this.heat;
    this.update();
    this.fire.step(this, dt, spark, motion.speed, build.bore, faults.octane ?? build.octane);
    this.update();
    const pressure = this.pressure + this.fire.ring;
    motion.rise[index] = (pressure - motion.pressure[index]) / dt;
    motion.pressure[index] = pressure;
    motion.knock[index] = this.fire.knock;
  }
}
