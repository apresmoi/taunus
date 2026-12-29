// Air passes through the choke, venturi and butterfly in series. The pressure drops draw petrol from the
// main and idle circuits following Ford workshop pp. 132–143. Each barrel keeps its own spray between pulses.

import { densityOf, massFlow } from './gas';
import { DEPTH, PETROL } from './petrol';
import type { Carburettor, CarburettorNow, Faults } from './types';

// Dimensions in mm. Argelite table at clubtaunus.com.ar/Mecanica/Especificaciones/Carburador.htm.
// Solex jet markings are hundredths of a mm. The last tube number is used as an estimate of air correction
// (the separate air column is blank). All venturis and the Galileo bore and hydraulic equivalents are estimates.
// The SP5 model has 34 mm bores. Club Taunus SP Inside gives 36 mm for the earlier simultaneous pair.
export const sizes = {
  galileo: { bore: 42, venturi: [30], main: [1.65], idle: [0.5], correction: [1.6] }, // 1979 on, stamps 24/15, not diameters.
  solex: { bore: 34, venturi: [24, 25], main: [1.3, 1.425], idle: [0.45, 1], correction: [1.6, 1.5] }, // 104,000,002, tubes 114.
  sp: { bore: 36, venturi: [27, 27], main: [1.45, 1.45], idle: [0.45, 0.45], correction: [1.5, 1.5] }, // 029, tubes 147.
  sp5: { bore: 34, venturi: [26, 26], main: [1.375, 1.375], idle: [0.55, 0.55], correction: [1.15, 1.15] }, // 070, tubes 111.
};
export type Model = keyof typeof sizes;
const area = (millimetres: number) => Math.PI * 0.25e-6 * millimetres * millimetres;
const fraction = (x: number) => Math.max(0, Math.min(1, x));

const HORN_VOLUME = 60e-6; // m³, estimated
const WELL_TIME = 0.032; // s, estimated
const FAST_IDLE = 0.1; // of the pedal's way with the choke shut, for 1000 to 1500 rpm. Its cam has steps that soon let go
const PULLED_DOWN = 0.3; // of the way that the plate opens then, estimated
const SQUIRT = 0.5; // s, estimated

/** Flows in kg/s, pressures in Pa and plate travel from zero to one. */
class Barrel {
  /** Butterfly travel from shut to fully open. */
  throttle = 0;
  /** Signed air flow in kg/s. */
  air = 0;
  /** Pressure at the throat in Pa. */
  venturi = 0;
  /** Idle outlet flow in kg/s. */
  idle = 0;
  /** Flow through the progression holes in kg/s. */
  progression = 0;
  /** Main jet flow in kg/s. */
  main = 0;
  /** Air bleed flow in kg/s. */
  correction = 0;
  /** Additional flow under load in kg/s. */
  power = 0;
  /** Accelerator pump delivery in kg/s. */
  squirt = 0;
  /** Total petrol flow in kg/s. */
  petrol = 0;
  /** Air to petrol mass ratio. */
  ratio = Infinity;
  /** Vapour carried by the air in kg/s. */
  vapour = 0;
  /** Entrained droplets in kg/s. */
  mist = 0;
  /** Petrol wetting the walls in kg/s. */
  drops = 0;
  /** Petrol blown back in kg/s. */
  spit = 0;
  // Kilograms remaining in the air horn after a reverse pulse.
  suspended = 0;
  /** Venturi area in m². */
  readonly throat: number;
  /** Main jet area in m². */
  readonly jet: number;
  /** Idle jet area in m². */
  readonly slow: number;
  /** Air correction area in m². */
  readonly bleed: number;

  constructor(model: Model, i: number) {
    const size = sizes[model];
    this.throat = area(size.venturi[i]);
    this.jet = area(size.main[i]);
    this.slow = area(size.idle[i]);
    this.bleed = area(size.correction[i]);
  }
}

export class Carb implements Carburettor {
  /** Primary followed by the secondary where fitted. */
  readonly barrels: Barrel[];
  /** Area of one bore in m². */
  readonly bore: number;
  /** Signed air flow in kg/s. */
  air = 0;
  /** Flow from the bowl in kg/s. */
  drawn = 0;
  /** Vapour carried by the air in kg/s. */
  vapour = 0;
  /** Petrol wetting the walls in kg/s. */
  drops = 0;
  /** Pressure at the vacuum advance port in Pa. */
  port = 0;
  /** Closure after the diaphragm pulls the plate open. */
  choke = 0;
  /** Petrol held by the accelerator pump. */
  pump = 0;
  private relief = 0;
  private previous = 0;

  constructor(
    readonly model: Model,
    readonly faults: Faults = {},
  ) {
    this.barrels = sizes[model].main.map((_, i) => new Barrel(model, i));
    this.bore = area(sizes[model].bore);
  }

  step(now: CarburettorNow) {
    const { above, below, dt, level, throttle } = now;
    const vacuum = above.pressure - below.pressure;
    const density = densityOf(vacuum >= 0 ? above : below);
    const flux = massFlow(1, above, below);
    const single = this.model === 'galileo';
    const progressive = this.model === 'solex';
    const count = this.barrels.length;
    const wet = fraction((DEPTH - level) / 0.001);
    const knob = this.faults.stuckChoke ?? now.choke;
    this.choke = knob * (1 - this.relief);
    const chokeArea = this.bore * (1.4 - 1.3 * Math.sin((this.choke * Math.PI) / 2));
    // 0.8 to 1.5 ml for a full stroke (Ford pp.133–134, 139–141), which the spring in the linkage spreads. When the pedal
    // comes up, the lever takes its diaphragm along, and what has not been pressed out by then stays in it.
    const push = this.faults.deadAcceleratorPump ? 0 : (throttle - this.previous) * (progressive ? 8e-7 : 1.5e-6) * PETROL;
    const stroke = push > 0 ? wet * push : -Math.min(this.pump, -push);
    this.previous = throttle;
    this.pump += stroke;
    const squirt = this.pump / (SQUIRT + dt);
    this.pump -= squirt * dt;
    this.drawn = stroke / dt;
    this.air = this.drops = this.vapour = 0;
    let pull = 0;
    for (let i = 0; i < count; i++) {
      const barrel = this.barrels[i];
      const secondary = progressive && i === 1;
      const travel = secondary ? fraction((throttle - 0.45) / 0.55) : throttle;
      // A cam on the choke holds the throttle ajar, for the fast idle of a cold engine.
      barrel.throttle = Math.max(travel, secondary ? 0 : FAST_IDLE * knob * knob * knob);
      // Project the butterfly on its bore. Estimated effective stop opening for 750 rpm, in m².
      const ajar = secondary ? 0 : single ? 12.4e-6 : progressive ? 13.1e-6 : this.model === 'sp' ? 7.1e-6 : 6.8e-6;
      const stop = ajar * (this.faults.idleStop ?? 1);
      const plate = stop + 0.76 * this.bore * (1 - Math.cos(Math.min(Math.PI / 2 - 0.13, (Math.PI / 2) * barrel.throttle) + 0.13) / Math.cos(0.13));
      // Add the pressure losses of three restrictions in series. The diffuser recovers part of the throat head.
      const effective = plate <= 0 ? 0 : 1 / Math.sqrt(1 / (plate * plate) + 1 / (chokeArea * chokeArea) + 0.52 / (barrel.throat * barrel.throat));
      barrel.air = effective * flux;
      this.air += barrel.air;
      const speed = Math.abs(barrel.air) / (density * barrel.throat);
      const dynamic = (density * speed * speed) / 2;
      const chokeDrop = (dynamic * barrel.throat * barrel.throat) / (chokeArea * chokeArea);
      pull = Math.max(pull, chokeDrop);
      barrel.venturi = Math.max(0, Math.max(above.pressure, below.pressure) - dynamic - chokeDrop);
      if (!i) this.port = above.pressure - vacuum * fraction((barrel.throttle - 0.012) / 0.045);
      // Bernoulli head at the booster, including the estimated 6 mm lift. The bleed reduces suction as the
      // emulsion holes uncover (Ford pp.132,137). The following discharge and recovery factors are estimates.
      const booster = fraction((dynamic - (progressive ? 50 : single ? 30 : 12)) / (progressive ? 175 : single ? 76 : 65));
      const head = Math.max(0, dynamic * booster * 2.45 + chokeDrop + Math.min(0, vacuum) - PETROL * 9.81 * (0.006 + level));
      const bleed = head / (head + 600);
      barrel.correction = 0.65 * barrel.bleed * Math.sqrt(2 * density * head) * bleed;
      const diameter = this.faults.mainJet ?? 1;
      const main =
        wet *
        (single ? 0.59 : progressive ? 0.635 : this.model === 'sp5' ? 0.626 : 0.638) *
        barrel.jet *
        diameter *
        diameter *
        Math.sqrt((2 * PETROL * head) / (1 + (0.38 * bleed * barrel.bleed) / barrel.jet));
      // The column in the well takes an estimated 32 ms to follow a change of suction.
      barrel.main += ((main - barrel.main) * dt) / (WELL_TIME + dt);
      if (!wet) barrel.main = 0;
      // Galileo uses a vacuum piston. The Solex high-speed injector sees the air horn depression (pp.134,139).
      const enrichment = single ? fraction((30000 - vacuum) / 18000) : Math.sqrt(Math.max(0, 1 - 850 / Math.max(1, dynamic)));
      barrel.power = barrel.main * (single ? 0.26 : progressive ? 0.23 : 0.265) * enrichment;
      const idleSize = this.faults.idleJet ?? 1;
      const slow = wet * barrel.slow * idleSize * idleSize * Math.sqrt(2 * PETROL * Math.max(0, vacuum - PETROL * 9.81 * level));
      // The first outlet is below the edge, the progression holes straddle it. They drink from the well of the main jet,
      // so they get less as soon as its nozzle flows. The secondary has only a transition outlet.
      const signal = slow / (1 + head / 180);
      const screw = Math.max(0, 1 + (this.faults.idleMixture ?? 0) * 0.45);
      const trim = single ? 0.143 : progressive ? 0.188 : this.model === 'sp' ? 0.101 : 0.0635;
      barrel.idle = secondary ? 0 : signal * trim * screw;
      // The idle speed screw moves the edge along these holes as the pedal does, by the slope of the plate's area above.
      const edge = barrel.throttle + (stop - ajar) / (0.156 * this.bore);
      // All three are open where the main nozzle begins to flow, about a fifteenth of the pedal's way.
      const holes = fraction(edge / 0.035) + fraction((edge - 0.03) / 0.025) + fraction((edge - 0.05) / 0.02);
      const width = single ? 0.315 : progressive ? 0.153 : this.model === 'sp' ? 0.45 : 0.4;
      barrel.progression = signal * holes * (secondary ? 0.02 : trim * width);
      barrel.squirt = progressive ? (i ? 0 : squirt) : squirt / count;
      const metered = barrel.main + barrel.power + barrel.idle + barrel.progression;
      this.drawn += metered;
      this.spray(barrel, now, metered, vacuum, density, speed);
    }
    // The draught turns the plate open against its spring, and as soon as the engine runs, a diaphragm on the manifold's
    // vacuum pulls it to its first gap (Ford pp. 134, 143).
    this.relief += ((Math.max(0.42 * fraction(pull / 5500), PULLED_DOWN * fraction((vacuum - 12000) / 18000)) - this.relief) * dt) / (0.035 + dt);
  }

  private spray(barrel: Barrel, now: CarburettorNow, metered: number, vacuum: number, density: number, speed: number) {
    const { dt, below } = now;
    // The next induction pulse picks up spray left in an estimated 60 cm³ of air horn.
    const fresh = (metered + barrel.squirt) * (1 - (this.faults.waterInFuel ?? 0));
    const sweep = Math.abs(barrel.air) / (density * HORN_VOLUME);
    const cleared = (barrel.suspended * sweep) / (1 + dt * sweep);
    barrel.suspended += dt * ((vacuum < 0 ? fresh : 0) - cleared);
    barrel.petrol = fresh + (vacuum < 0 ? 0 : cleared);
    barrel.ratio = barrel.petrol ? Math.abs(barrel.air) / barrel.petrol : Infinity;
    // Estimated flash fraction and shear breakup. Reverse flow carries new spray out into the cleaner.
    barrel.vapour = barrel.petrol * fraction(0.2 + (now.temperature - 273) * 0.0065);
    barrel.mist = (barrel.petrol - barrel.vapour) * fraction(0.17 + speed * 0.006);
    barrel.drops = barrel.petrol - barrel.vapour - barrel.mist;
    barrel.spit = vacuum < 0 ? cleared : 0;
    if (vacuum < 0) this.vapour += barrel.air * below.fuel;
    else {
      this.vapour += barrel.vapour + barrel.mist;
      this.drops += barrel.drops;
    }
  }
}
