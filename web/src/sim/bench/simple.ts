// Use an ideal speed brake, rigid belt and fixed mixture to isolate the engine.
// The settling and measurement windows span the same number of four-stroke cycles.
// Run node run.mjs src/sim/bench/dyno.ts

import type { Faults, BeltNow, IgnitionNow, CarburettorNow } from '../types';
import { build, type Variant } from '../builds';
import { Engine } from '../engine';
import { massFlow } from '../gas';
import { fires } from '../crank';

export const dt = 1 / 48000;
export const variants: Variant[] = ['2.0', '2.3', '2.3 SP'];
export function simple(variant: Variant, rpm: number, faults: Faults = {}, year = 1983) {
  const dimensions = build(variant, year);
  const belt = {
    blow: 0,
    camshaft: 0,
    distributor: 0,
    step(now: BeltNow) {
      this.distributor = this.camshaft = (now.crank + 720 - ((faults.beltTeeth ?? 0) * 720) / 38) % 720;
    },
  };
  const ignition = {
    spark: new Float64Array(4),
    current: 0,
    last: 0,
    step(now: IgnitionNow) {
      // Ford manual pp. 263–265. Both distributor rpm and degrees are doubled at the crank.
      const rpm = (now.speed * 30) / Math.PI;
      const centrifugal =
        rpm < 750
          ? 0
          : rpm < 1000
            ? (rpm - 750) * 0.008
            : rpm < 1500
              ? 2 + (rpm - 1000) * 0.009
              : rpm < 2000
                ? 6.5 + (rpm - 1500) * 0.011
                : rpm < 3000
                  ? 12 + (rpm - 2000) * 0.007
                  : rpm < 4000
                    ? 19 + (rpm - 3000) * 0.0075
                    : Math.min(29.5, 26.5 + (rpm - 4000) * 0.006);
      const advance = (year < 1981 ? 10 : dimensions.sp ? 14 : 12) + centrifugal + (faults.advance ?? 0);
      const firingAngle = (now.distributor + advance + 720) % 720;
      for (let i = 0; i < 4; i++)
        this.spark[i] =
          now.supply &&
          !faults.deadPlug?.[i] &&
          (firingAngle - fires[i] + 720) % 720 < (firingAngle - this.last + 720) % 720 &&
          (firingAngle - this.last + 720) % 720 < 10
            ? 0.018
            : 0;
      this.last = firingAngle;
    },
  };
  const carb = {
    air: 0,
    vapour: 0,
    drops: 0,
    drawn: 0,
    port: 101325,
    step(now: CarburettorNow) {
      this.air = massFlow(
        (faults.idleStop ?? 1) * (variant === '2.0' ? 0.0000121 : 0.0000132) + dimensions.throat * now.throttle,
        now.above,
        now.below,
      );
      this.drawn = this.vapour = (Math.max(0, this.air) * (faults.mainJet ?? 1)) / 13.8;
    },
  };
  const engine = new Engine(dimensions, belt, ignition, carb, faults);
  engine.motion.speed = (rpm * Math.PI) / 30;
  engine.fixed = true;
  engine.carbNow.throttle = 1;
  return engine;
}

/** Ford's cranking check leaves only the first plug in place. Wall temperature and hole area are estimates. */
export function crankingPressure(variant: Variant, faults: Faults = {}, year = 1979) {
  const engine = simple(variant, 180, { ...faults, mainJet: 0 }, year);
  engine.ignitionNow.supply = 0;
  engine.plugHoles.fill(0.00012, 1);
  engine.wall = 345;
  return test(engine, 2).bar;
}

export function test(engine: Engine, cycles = 5) {
  const rpm = (engine.motion.speed * 30) / Math.PI;
  const samples = Math.round((120 / rpm / dt) * cycles);
  let torque = 0;
  let vacuum = 0;
  let temperature = 0;
  let air = 0;
  let fuel = 0;
  let exhaustPressure = 0;
  let peak = 0;
  let knocks = 0;
  let compression = 0;
  let spread = 0;
  let sum = 0;
  for (let i = -samples; i < samples; i++) {
    engine.step(dt);
    if (i < 0) continue;
    torque += engine.shaft.torque;
    vacuum += 101325 - engine.pipes.inlet.pressure;
    temperature += engine.pipes.collector.temperature;
    exhaustPressure += engine.pipes.collector.pressure;
    air += engine.carb.air;
    fuel += engine.carb.drawn;
    peak = Math.max(peak, engine.motion.pressure[0]);
    if (engine.motion.crank > 715) compression = Math.max(compression, engine.motion.pressure[0]);
    for (let cylinder = 0; cylinder < 4; cylinder++) if (engine.motion.knock[cylinder]) knocks++;
    sum += engine.shaft.torque;
    if (Math.floor(((i + 1) * cycles) / samples) !== Math.floor((i * cycles) / samples)) {
      spread += ((sum * cycles) / samples) ** 2;
      sum = 0;
    }
  }
  torque /= samples;
  return {
    rpm: Math.round(rpm),
    Nm: torque,
    kW: (torque * rpm * Math.PI) / 30000,
    VE: (100 * air) / samples / (((engine.build.swept * 4 * rpm) / 120) * 1.177),
    vacuum: vacuum / samples / 1000,
    exhaustPressure: exhaustPressure / samples / 1000,
    celsius: temperature / samples - 273,
    bar: peak / 1e5 - 1,
    tdc: compression / 1e5 - 1,
    lph: ((fuel / samples) * 3600) / 0.74,
    sd: Math.sqrt(Math.max(0, spread / cycles - torque * torque)),
    knocks,
  };
}

export function row(data: Record<string, number>) {
  console.log(
    Object.values(data)
      .map((value) => value.toFixed(1))
      .join(' '),
  );
}
