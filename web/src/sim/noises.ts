// Cylinder pressure, impacts and rotating loads excite damped modes of the surrounding metal.
// The separation of force and response follows Austen and Priede (SAE 590127).

import type { Motion, Voices, Faults } from './types';
import type { Oil } from './oil';
import type { Engine } from './engine';
import type { Electrics } from './electrics';

const CHOKED_DROP = 46600; // Pa, estimated pressure drop at choking
const BELT_RESONANCE = 2360; // Hz, estimated sliding belt resonance
const CANCELLATION = 1040; // Hz, estimated onset of cancellation between radiating lobes

// Separate cylinder excitation from structural response as in Austen and Priede (SAE 590127),
// Priede, Grover and Lalor (690450) and Anderton (790270). These are estimates for the coupled
// assemblies, fitted to the sound of a real engine, not measurements of individual Ford parts.
// Each row stores two displacements, two poles, radiation and signed longitudinal participation.
class Body {
  private readonly modes: Float64Array;

  constructor(dt: number, loss: number, coincidence: number, frequencies: number[]) {
    this.modes = new Float64Array(6 * frequencies.length);
    frequencies.forEach((frequency, i) => {
      const radius = Math.exp(-Math.PI * frequency * loss * dt);
      const phase = 2 * Math.PI * frequency * dt;
      // Velocity below coincidence radiates inefficiently. Normalize the impulse energy
      // so modal weight refers to RMS pressure under unit diffuse excitation.
      // Estimate a fall in coherent radiating area above 1040 Hz as adjacent lobes cancel.
      const efficiency = Math.min(1, frequency / coincidence, CANCELLATION / frequency);
      const gain = 2 * Math.sqrt(Math.PI * frequency * loss * dt) * efficiency * Math.cos(phase / 2);
      this.modes.set([0, 0, 2 * radius * Math.cos(phase), radius * radius, gain * (i % 2 ? -1 : 1), 0.65 * Math.sin(2.4 * i + 1)], i * 6);
    });
  }

  ring(force: number, moment = 0) {
    const modes = this.modes;
    let sound = 0;
    for (let i = 0; i < modes.length; i += 6) {
      const x = modes[i];
      const next = modes[i + 2] * x - modes[i + 3] * modes[i + 1] + force + modes[i + 5] * moment;
      modes[i + 1] = x;
      modes[i] = next;
      sound += modes[i + 4] * (next - x);
    }
    return sound;
  }
}

export class Noises {
  private readonly block: Body;
  private readonly head: Body;
  private readonly cover: Body;
  private readonly sump: Body;
  private readonly front: Body;
  private readonly bell: Body;
  private readonly shroud: Body;
  private readonly manifold: Body;
  private readonly silencers: Body;
  private readonly chamber: Body;
  private travel = new Float64Array(9);
  private velocity = new Float64Array(9);
  private height = new Float64Array(4);
  private previousLift = new Float64Array(8);
  private previousSpeed = new Float64Array(8);
  private seed = 731;
  private phase = 0;
  private squeal = 0;
  private slip = 0;
  private engaged = false;
  private energy = 0;
  private film = 0;
  private skirt = 0;
  private follower = 0;
  private jet = 0;
  private mixing = 0;
  private eddy = 0;
  private vibration = 0;
  private air = 0;
  private lastPressure = 0;
  private lastBox = 0;
  private roughness = 0;
  // Estimated diametral wear in metres, pump play in mm and fraction of wet belt.
  /** Extra bore diameter in metres. */
  boreWear = 0;
  /** Pump clearance in millimetres. */
  pumpPlay = 0.012;
  /** Wet fraction of the belt. */
  wetness = 0;

  constructor(
    readonly faults: Faults = {},
    readonly bore = 0.096,
    private readonly dt = 1 / 48000,
  ) {
    // Estimated loss factors for bolted iron and gasketed sheet, effective coincidence
    // frequencies and resolved modes in Hz. Higher overlapping modes share a diffuse field.
    this.block = new Body(dt, 0.035, 720, [310, 486, 584, 636, 686, 808, 943, 1025, 1084, 1480, 1940, 2630, 3140]);
    this.head = new Body(dt, 0.04, 920, [512, 658, 879, 962, 1048, 1210, 1720, 2110, 2930, 3370, 3890]);
    this.cover = new Body(dt, 0.075, 380, [186, 239, 318, 427, 531, 611, 677, 756, 989]);
    this.sump = new Body(dt, 0.09, 210, [143, 165, 208, 258, 308, 350, 477, 622]);
    this.front = new Body(dt, 0.08, 410, [223, 292, 462, 570, 735, 964, 1430]);
    this.bell = new Body(dt, 0.048, 370, [249, 328, 493, 595, 669, 925, 1019, 1830]);
    this.shroud = new Body(dt, 0.095, 230, [154, 198, 269, 322, 403, 505]);
    this.manifold = new Body(dt, 0.042, 740, [469, 628, 716, 954, 1080, 1670, 2280]);
    this.silencers = new Body(dt, 0.085, 240, [129, 168, 247, 315, 482]);
    // First transverse gas mode, estimated 1020 m/s in burnt gas (SAE 891126).
    this.chamber = new Body(dt, 0.018, 5000, [(1.841 * 1020) / (Math.PI * bore)]);
  }

  private random() {
    this.seed = (Math.imul(1664525, this.seed) + 1013904223) | 0;
    return this.seed / 2147483648;
  }
  // Free travel with estimated 0.33 ms viscous relaxation. Only velocity acquired
  // before reaching the oil film contributes to the collision.
  private strike(i: number, force: number, gap: number, mass: number) {
    const velocity = this.velocity[i] / (1 + 3000 * this.dt) + (force * this.dt) / mass;
    const x = this.travel[i] + velocity * this.dt;
    if (Math.abs(x) < gap) {
      this.travel[i] = x;
      this.velocity[i] = velocity;
      return 0;
    }
    const impact = this.velocity[i];
    this.travel[i] = Math.sign(x) * gap;
    this.velocity[i] = 0;
    return impact;
  }

  step(motion: Motion, voices: Voices, index: number, blow = 0, wall = 365, oil?: Oil, starter = false, engine?: Engine, electrics?: Electrics) {
    const { dt, faults } = this;
    const speed = Math.abs(motion.speed);
    const angle = (motion.crank * Math.PI) / 180;
    const primary = Math.cos(angle);
    // Reciprocating mass, throw and estimated rod ratio as in crank.ts.
    // Estimated journal masses, clearances and pressure coupling are referenced to
    // 120 microns of radial travel and 100 MPa/s of cylinder pressure rise.
    const inertia = 0.897 * 0.0397 * speed * speed;
    const secondary = 0.3 * (2 * primary * primary - 1);
    const clearance = 3e-6 + 120e-6 * (faults.wornBearings ?? 0) + 20e-6 * (oil?.air ?? 0);
    let burn = 0;
    let moment = 0;
    let rise = 0;
    let ping = 0;
    let rear = 0;
    let slap = 0;
    let impact = 0;
    let tick = 0;
    let seat = 0;
    for (let i = 0; i < 4; i++) {
      const change = motion.rise[i] * 1e-8;
      burn += change;
      // Changing gas load scatters into roughness only while the rings sweep
      // the liner. Estimate 0.4 micron of travel to cross an asperity. Pressure
      // still drives the resolved modes while a stationary cylinder cools.
      const height = engine?.cylinders[i].piston.height ?? 0;
      const travel = Math.abs(height - this.height[i]);
      this.height[i] = height;
      rise += Math.abs(change) * (engine ? Math.min(1, travel / 0.4e-6) : 1);
      moment += change * (i / 1.5 - 1);
      ping += motion.knock[i] * 1e-6;
      // Estimated 40 microns cold, differential expansion of the controlled skirt and bore.
      const gap = Math.max(6e-6, 40e-6 - (wall - 293) * 0.43e-6) + this.boreWear + (faults.wornRings?.[i] ?? 0) * 5;
      slap += (this.strike(i, motion.side[i], gap / 2, 0.544) * gap) / 40e-6;
      const force =
        ((motion.pressure[i] - 101325) * Math.PI * this.bore * this.bore) / 4 - inertia * ((i === 0 || i === 3 ? primary : -primary) + secondary);
      impact += (this.strike(i + 4, force, clearance, 0.45) * clearance) / 120e-6;
      rear += force * (i === 3 ? 0.65 : i === 2 ? 0.25 : 0.05);
    }
    const main = (this.strike(8, rear, clearance, 3) * clearance) / 120e-6;
    for (let i = 0; i < 8; i++) {
      const play = (faults.lifterPlay?.[i % 4] ?? 0) * 0.001;
      const lash = oil?.play[i % 4] ?? play;
      const extra = Math.max(0, lash - play);
      const lift = motion.lift[i];
      const velocity = motion.valveSpeed[i];
      if (lift === 0 && this.previousLift[i] > 0) seat += Math.max(0, -this.previousSpeed[i], -velocity);
      if (this.previousLift[i] <= extra && lift > extra) tick += Math.sqrt(lash * 10000) * Math.max(0, velocity);
      this.previousLift[i] = lift;
      this.previousSpeed[i] = velocity;
    }
    // Estimated contact durations in seconds. Scale impulses for the energy-normalized modes.
    const scale = 1 / Math.sqrt(48000 * dt);
    this.film += ((scale * (impact + main) - this.film) * dt) / (0.00031 + dt);
    this.skirt += ((scale * slap - this.skirt) * dt) / (0.00014 + dt);
    this.follower += ((scale * (tick + 0.08 * seat) - this.follower) * dt) / (0.000045 + dt);
    // Diffuse vibration left by the pressure impulses and impacts. Estimated 12 ms
    // energy decay of coupled low modes. Gains below are estimates in Pa at one metre.
    this.energy += ((rise + scale * scale * (40 * Math.abs(slap) + 8 * Math.abs(impact) + 2 * seat) - this.energy) * dt) / 0.012;
    const diffuse = 0.96 * Math.sqrt(this.energy);
    const iron = diffuse * this.random();
    const sheet = diffuse * this.random();
    const hard = diffuse * this.random();
    this.roughness += ((hard - this.roughness) * dt) / (0.000078 + dt);
    // Ring gear has 132 teeth (engine.json). Estimate increasing flank clearance
    // from drive wear and excite the housing on each reversal of engagement.
    const clack = Number(starter) - Number(this.engaged);
    this.engaged = starter;
    const torque = starter ? (electrics?.starterMoment ?? 30) : 0;
    const meshLoad = Math.sqrt(Math.abs(torque * speed)) * 0.008;
    const backlash = 0.25 + 6 * (faults.wornStarter ?? 0);
    const grind = meshLoad * (Math.sin(132 * angle) + backlash * this.random());
    voices.starter[index] = grind;

    const metal =
      this.block.ring(0.09 * iron + 0.002 * burn + 5 * this.film + 15 * this.skirt, 0.002 * moment) +
      this.head.ring(0.058 * hard + 0.0005 * burn + 9 * this.follower, 0.002 * moment) +
      this.cover.ring(0.1 * sheet + 4 * this.follower) +
      this.sump.ring(0.135 * iron + 4 * this.film) +
      this.chamber.ring(14 * scale * ping) +
      0.59 * this.roughness +
      0.38 * this.follower;

    const pipes = engine?.pipes;
    const pressure = (pipes?.collector.pressure ?? 101325) - 101325;
    const box = (pipes?.front[0].pressure ?? 101325) + (pipes?.rear[0].pressure ?? 101325) - 202650;
    const walls =
      this.manifold.ring((pressure - this.lastPressure) * scale * 0.00002 + 0.053 * sheet) +
      this.silencers.ring((box - this.lastBox) * scale * 0.00004);
    this.lastPressure = pressure;
    this.lastBox = box;
    voices.engine[index] = metal + walls + this.bell.ring(0.055 * sheet + 5 * this.film + 3 * scale * clack + 0.13 * grind);

    this.airflow(voices, index, pressure, sheet, diffuse, engine);
    // The order of the noise sources matters because they draw from the same seeded generator.
    voices.belt[index] = this.accessories(motion, wall, blow, sheet, iron, scale, engine, electrics);
  }

  private airflow(voices: Voices, index: number, pressure: number, sheet: number, diffuse: number, engine?: Engine) {
    const { dt, faults } = this;
    const pipes = engine?.pipes;
    // Lighthill jet power varies as area times velocity to the eighth. Eliminate area
    // with mass flow. Estimate choked speed at 0.54 pressure ratio and booster throat at 26 mm.
    const flow = Math.abs(engine?.carb.air ?? 0);
    const drop = Math.abs((pipes?.filter.pressure ?? 101325) - (pipes?.inlet.pressure ?? 101325));
    const upstream = Math.max(pipes?.filter.pressure ?? 101325, pipes?.inlet.pressure ?? 101325);
    const mach = Math.min(1, drop / (0.46 * upstream));
    const booster = Math.min(1, flow / 0.19);
    const jet = Math.sqrt(flow * mach * mach * mach * Math.sqrt(mach)) + booster * booster * booster * booster;
    const vacuum = Math.min(1, Math.abs(101325 - (pipes?.inlet.pressure ?? 101325)) / CHOKED_DROP);
    const leak = Math.sqrt(faults.vacuumLeak ?? 0) * vacuum * vacuum;
    const exhaustJet = Math.min(1, Math.abs(pressure) / CHOKED_DROP);
    voices.engine[index] += 240 * Math.sqrt(faults.exhaustLeak ?? 0) * exhaustJet * exhaustJet * this.random();
    // Estimate 35 ms for large recirculating eddies in the cleaner. Their velocity
    // modulates the smaller eddies reaching the snorkel.
    this.eddy += (((50 * sheet) / Math.max(1, diffuse) - this.eddy) * dt) / 0.035;
    const hiss = this.random() * Math.sqrt(48000 * dt);
    this.jet += ((hiss - this.jet) * dt) / (0.00057 + dt);
    this.mixing += ((this.jet - this.mixing) * dt) / (0.001 + dt);
    // The cleaner attenuates short eddies. A manifold leak bypasses the element.
    voices.intake[index] = (engine?.intake ?? 0) + jet * (67 * (1 + this.eddy) * this.mixing + 0.3 * this.jet) + 65 * leak * hiss;
  }

  private accessories(
    motion: Motion, wall: number, blow: number,
    sheet: number, iron: number, scale: number, engine?: Engine, electrics?: Electrics,
  ) {
    const { dt, faults } = this;
    const speed = Math.abs(motion.speed);
    // Pulley radii from accessories/measurements.py, six 200 mm radius blades from
    // systems/measurements.py. Dipole pressure scales with the cube of tip speed.
    const tension = Math.max(0, faults.fanBelt ?? 1) * (1 - 0.7 * this.wetness);
    const load = (electrics?.alternatorMoment ?? 1) + 0.000008 * speed * speed;
    const grip = 12 * tension * Math.min(1, wall / 350);
    this.slip += ((1 - Math.min(1, grip / Math.max(0.01, load)) - this.slip) * dt) / 0.04;
    const drive = speed * (1 - this.slip);
    this.phase = (this.phase + drive * dt) % (Math.PI * 2 * 1510);
    const pump = (this.phase * 78.5) / 75.5;
    const fan = (((drive * 78.5) / 75.5) * 0.2) / 65;
    const wind = this.random();
    this.air += ((wind - this.air) * dt) / (0.00016 + dt);
    const roar = fan * fan * fan * (0.21 * Math.sin(6 * pump) + 1.95 * this.air);
    // Estimated slipping belt resonance, excited by frictional power, and pump bearing roughness.
    this.squeal = (this.squeal + dt * 2 * Math.PI * (BELT_RESONANCE + 190 * this.slip + 130 * this.air)) % (2 * Math.PI);
    // Stick while the rubber stretches, then release as friction falls. Estimate
    // 0.35 mm of elastic travel and a 4 ms decay after the pulley regains grip.
    const sliding = speed * 0.0785 * this.slip;
    const threshold = Math.min(1, sliding / (0.00035 * BELT_RESONANCE));
    this.vibration += ((threshold * Math.sqrt(grip * speed * this.slip) - this.vibration) * dt) / 0.004;
    const squeak = 0.055 * this.vibration * Math.sin(this.squeal);
    const whine = fan * (0.033 * Math.sin(14.4 * this.phase) + this.pumpPlay * (wind + 0.6) * Math.sin(4.1 * pump));
    // Ten alternator fan vanes (accessories/charging.py), six pump blades (fluids.py).
    const alternator = fan * fan * fan * (0.039 * Math.sin(24 * this.phase) + 0.052 * wind);
    const water = 0.017 * fan * fan * Math.sin(6 * pump);
    // 38 cam teeth (engine.json), 16 on the distributor shaft (engine/dimensions.json).
    const cam = (motion.camshaft * Math.PI) / 360;
    const auxiliary = ((engine?.belt.distributor ?? motion.camshaft) * Math.PI) / 360;
    const mesh = (engine?.beltNow.auxiliaryMoment ?? 1) * (Math.sin(38 * cam) + 0.5 * Math.sin(16 * auxiliary));
    // Once the cover yields, extra work goes into flexing it. Estimate 100 N
    // over 2 mm before it deflects clear of the belt.
    const contact = Math.sqrt(blow / (1 + blow / 0.2));
    return (
      roar +
      alternator +
      water +
      squeak +
      whine +
      this.shroud.ring(0.12 * roar + 0.061 * sheet) +
      this.front.ring(0.041 * iron + 24 * scale * contact + 0.000015 * speed * mesh)
    );
  }
}
