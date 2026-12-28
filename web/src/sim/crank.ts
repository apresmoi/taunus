// The slider and connecting rod in engine.json set piston motion for each crank angle.
// Cylinder forces turn the shaft against Chen-Flynn friction and the external load.

import type { Build } from './builds';
import type { Motion } from './types';

const stroke = 0.0794; // m, Ford workshop manual p. 8
const rotatingInertia = 0.19; // kg m², estimated
// Estimated Chen-Flynn coefficients for pressure in Pa and piston speed in m/s.
const baseLoss = 75000;
const pressureLoss = 0.009;
const linearLoss = 3100;
const quadraticLoss = 155;
const fanLoss = 0.000008; // Nm/(rad/s)², estimated

export const fires = [0, 540, 180, 360];
// engine.json gives the throw, rod length and weights. One third of the rod travels with the pin.
const radius = 0.0397;
const rod = 0.1322;
const mass = 0.544 + 0.142 + 0.634 / 3;
export class Piston {
  /** Metres below top dead centre. */
  height = 0;
  /** Metres of piston travel per crank radian. */
  travel = 0;
  /** Second derivative of travel distance with respect to crank angle. */
  acceleration = 0;
  /** Tangent of the rod angle from the bore axis. */
  lean = 0;
  position(angle: number) {
    const radians = (angle * Math.PI) / 180;
    const x = radius * Math.sin(radians);
    const y = radius * Math.cos(radians);
    const rodProjection = Math.sqrt(rod * rod - x * x);
    this.height = rod + radius - y - rodProjection;
    this.lean = x / rodProjection;
    this.travel = x + y * this.lean;
    this.acceleration = y + (y * y - x * x) / rodProjection + (x * x * y * y) / (rodProjection * rodProjection * rodProjection);
  }
}

export class Crank {
  /** Net Nm before the external load. */
  torque = 0;
  /** Resisting Nm at running speed. */
  friction = 0;
  private inertia = 0;
  private peak = 0;
  /** Times the friction of a warm engine, for oil that is still thick. */
  thick = 1;
  begin() {
    // Estimated kg m² for crank, flywheel, rotating ends of the rods and clutch.
    this.inertia = rotatingInertia;
    this.torque = 0;
  }

  step(dt: number, motion: Motion, build: Build, external: number, fixed: boolean) {
    const speed = motion.speed;
    const meanPistonSpeed = (stroke * speed) / Math.PI;
    // Chen-Flynn form in Pa, plus estimated fan torque proportional to shaft speed squared.
    this.peak = Math.max(this.peak * (1 - (dt * speed) / 25), motion.pressure[0], motion.pressure[1], motion.pressure[2], motion.pressure[3]);
    // The constant term includes the oil and water pumps.
    this.friction =
      (this.thick *
        (baseLoss + pressureLoss * this.peak + linearLoss * meanPistonSpeed + quadraticLoss * meanPistonSpeed * meanPistonSpeed) *
        build.swept) /
        Math.PI +
      fanLoss * speed * speed;
    this.torque -= this.friction * Math.min(1, speed / 3);
    if (!fixed) motion.speed = Math.max(0, speed + (dt * (this.torque + external)) / this.inertia);
    motion.crank = (motion.crank + (dt * motion.speed * 180) / Math.PI) % 720;
  }

  piston(piston: Piston, i: number, motion: Motion, build: Build) {
    const force = (motion.pressure[i] - 101325) * build.area - mass * piston.acceleration * motion.speed * motion.speed;
    this.torque += force * piston.travel;
    this.inertia += mass * piston.travel * piston.travel;
    motion.side[i] = force * piston.lean;
  }
}
