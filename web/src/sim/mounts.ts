// The engine and the gearbox in their rubber mounts. What turns the crankshaft leans on the block, so it rocks at idle,
// jumps when the starter catches, and leans over when somebody steps on the throttle.

// 155 kg of engine and 35 of gearbox, 0.21 m from the line along the engine that they turn about (estimated from the
// models). On its rubber such an engine swings 8 to 10 times a second, and takes a few swings to come to rest.
const INERTIA = 8.4; // kg m²
const SWINGS = 8.5; // Hz
const DAMPING = 0.09; // of what would stop it without a swing
/** Radians at which the rubber meets its stop. */
const STOP = 0.055;

const STIFFNESS = INERTIA * (2 * Math.PI * SWINGS) ** 2;
const DRAG = 2 * DAMPING * INERTIA * 2 * Math.PI * SWINGS;

export class Mounts {
  /** Radians about the line along the engine, forwards: positive when its top leans to the passenger's side. */
  lean = 0;
  private speed = 0;

  /** `moment` is what the crankshaft and the propeller shaft turn it with. */
  step(dt: number, moment: number) {
    const beyond = Math.max(0, Math.abs(this.lean) - STOP) * Math.sign(this.lean);
    this.speed += (dt * (moment - STIFFNESS * (this.lean + 12 * beyond) - DRAG * this.speed)) / INERTIA;
    this.lean += dt * this.speed;
  }
}
