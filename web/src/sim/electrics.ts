// The battery, starter, lamps and alternator share one bus. A bisection finds the voltage at which their
// currents balance, using Ford's ratings on pp. 103–105 and the field resistance on p. 286.

import { Flasher } from './flasher';
import type { Controls, Faults } from './types';

const FIELD_RESISTANCE = 4.2; // ohms, Ford p. 286
const FIELD_INDUCTANCE = 0.18; // H, estimated
const SATURATION = 125; // A, estimated starter field saturation
const INDICATOR = 21; // W, Ford p. 105

export interface Switches extends Controls {
  radio?: boolean;
}

// Ford owner's manual pp. 103–105 pairs the bigger battery and alternator on cars with
// air conditioning, heated glass or automatic transmission. All other component values
// below are engineering estimates unless a source is given.
export class Electrics {
  /** Battery capacity in Ah. */
  readonly capacity: number;
  /** Rated alternator current in A. */
  readonly rating: number;
  charge: number; // Ah remaining, initialised once from Faults.battery.
  /** Battery temperature in K. */
  temperature = 293.15;
  /** Open circuit battery voltage in V. */
  openVoltage = 0;
  /** Internal battery resistance in ohms. */
  resistance = 0;
  /** Terminal voltage in V. */
  batteryVoltage = 0;
  batteryCurrent = 0; // Positive on discharge.
  /** Bus voltage relative to the body in V. */
  voltage = 0;
  /** Switched ignition voltage in V. */
  supply = 0;
  /** Damped instrument reading in V. */
  voltmeter = 0;
  /** Charge warning brightness from zero to one. */
  chargeLamp = 0;
  /** Voltage at the headlamps in V. */
  lampVoltage = 0;
  /** Headlamp brightness relative to nominal. */
  brightness = 0;
  /** Lighting current in A. */
  lampCurrent = 0;
  /** Current in A excluding the starter. */
  loadCurrent = 0;
  /** Starter winding current in A. */
  starterCurrent = 0;
  /** Starting torque at the crank in Nm. */
  starterMoment = 0;
  /** Whether the solenoid has bypassed the ballast. */
  bridged = false;
  /** Engagement travel from zero to one. */
  solenoid = 0;
  /** Rotor field current in A. */
  fieldCurrent = 0;
  /** Whether the field supply is connected. */
  regulator = false;
  /** Rotor speed in rad/s. */
  alternatorSpeed = 0;
  /** Rectified output in A. */
  alternatorCurrent = 0;
  /** Load on the crank in Nm. */
  alternatorMoment = 0;
  /** Fraction of belt speed lost at the pulley. */
  slip = 0;
  readonly flasher = new Flasher();
  private readonly heat = new Float64Array(7);
  private phase = 0;
  private sensed = 12;
  private surface = 0;

  constructor(
    readonly faults: Faults = {},
    heavyDuty = false,
    readonly halogen = true,
  ) {
    this.capacity = heavyDuty ? 55 : 45;
    this.rating = heavyDuty ? 60 : 38;
    this.charge = (faults.battery ?? 1) * this.capacity;
    this.voltage = this.batteryVoltage = 11.8 + this.charge / this.capacity;
  }

  // A tungsten filament has about a twelfth of its hot resistance cold. Heat input is
  // V²/R and radiated power varies as T⁴. Linearise radiation implicitly for long steps.
  private filament(index: number, on: boolean, dt: number): number {
    const filamentTemperature = this.heat[index];
    const square = filamentTemperature * filamentTemperature;
    const watts = on ? (this.voltage * this.voltage) / (12 * (1 + 11 * filamentTemperature)) : 0;
    this.heat[index] = Math.max(
      0,
      filamentTemperature +
        ((watts - square * square) * dt) / (0.055 + dt * (4 * square * filamentTemperature + (11 * watts) / (1 + 11 * filamentTemperature))),
    );
    return on ? 12 / (1 + 11 * filamentTemperature) : 0;
  }

  /** Speed and both moments are at the crankshaft. Subtract alternatorMoment. Pass the
   * previous ignition current, or its mean over the interval if stepping less often. */
  step(dt: number, speed: number, controls: Switches, ignition = 0): void {
    const faults = this.faults;
    const live = controls.key !== 'off';
    const start = controls.key === 'start';
    const run = controls.key === 'on';
    const level = this.charge / this.capacity;
    const cold = Math.max(0, 293.15 - this.temperature);
    // Six flooded cells, with a steep knee in the last 5% and increasing cold resistance.
    this.openVoltage = 11.8 + level - 0.003 * cold - 1.5 * Math.max(0, 1 - 20 * level);
    this.resistance = (0.009 + 0.004 / (level + 0.04)) * (45 / this.capacity) * (1 + 0.022 * cold);
    const earth = 0.001 + 0.08 * (faults.badEarth ?? 0);
    // The pull-in winding is shorted out by the main contacts. Spring force needs
    // about 8 V to pull in, 5 V to hold. Travel takes roughly 20 ms at 12 V.
    const pull = start ? this.voltage / (this.bridged ? 5 : 8) : 0;
    this.solenoid = Math.min(1, Math.max(0, this.solenoid + (dt * (pull * pull - 1)) / 0.024));
    if (this.solenoid >= 1) this.bridged = true;
    if (this.solenoid <= 0.65) this.bridged = false;

    const lights = controls.headlamps !== 'off';
    const main = controls.headlamps === 'main';
    const lamps =
      (this.filament(0, main, dt) * (this.halogen ? 120 : 90) +
        this.filament(1, lights && !main, dt) * (this.halogen ? 110 : 80) +
        this.filament(2, lights, dt) * (4 * 5 + 2 * 4 + 4 * 3.36) +
        this.filament(3, live && controls.brake > 0, dt) * 42 +
        this.filament(4, live && controls.gear === 'R', dt) * 42) /
      144;
    // Allow 40 milliohm round trip through the lighting relay, loom and body.
    const lighting = lamps / (1 + 0.04 * lamps);
    // Estimated running amperes at 12 V. Accessory feed drops out at key III
    // (circuits.json, supply). The horn and lighting relays have permanent feeds.
    const accessories = run
      ? (controls.heatedWindow ? 14 : 0) +
        controls.heaterFan * 7 +
        (controls.wipers ? 4 : 0) +
        (controls.radio ? 1 : 0) +
        (controls.compressor ? 10 : 0)
      : 0;
    const signals = this.signals(dt, controls.indicators, live);
    const loads = lighting + signals + (accessories + (controls.horn ? 9 : 0) + (live ? 0.6 : 0) + (start ? (this.bridged ? 8 : 25) : 0)) / 12;

    // The regulator chops the field supply. Winding resistance is from Ford p. 286,
    // inductance estimated at 0.18 H. The parallel wire beside the charge lamp is
    // 13–17 ohm (circuits.json, charging). The stator signal releases the lamp relay.
    const enabled = live && !faults.deadAlternator;
    this.sensed += ((this.voltage - this.sensed) * dt) / (0.001 + dt);
    this.regulator = enabled && this.sensed < (this.regulator ? 14.24 : 14.16);
    this.fieldCurrent +=
      (dt * ((this.regulator ? this.voltage : 0) - FIELD_RESISTANCE * this.fieldCurrent)) / (FIELD_INDUCTANCE + FIELD_RESISTANCE * dt);
    const belt = Math.max(0, faults.fanBelt ?? 1);
    const crank = Math.max(0, speed);
    // Estimate pulley ratio 2.4 and 12 Nm traction at normal tension. Slip dissipates
    // the difference between power drawn at the crank and power reaching the rotor.
    const demand = this.alternatorMoment / Math.max(0.01, 12 * belt);
    this.slip += (((belt === 0 ? 1 : Math.max(0, 1 - 1 / Math.max(1, demand))) - this.slip) * dt) / (0.04 + dt);
    const drive = belt === 0 ? 0 : 1 - this.slip;
    this.alternatorSpeed = 2.4 * crank * drive;
    // Six pole pairs, full-wave bridge. Average the six pulses per electrical cycle
    // for coarse steps. Allow 1.4 V for two diodes and increasing synchronous reactance.
    this.phase = (this.phase + this.alternatorSpeed * 6 * dt) % (Math.PI / 3);
    const wave = this.alternatorSpeed * 6 * dt > 0.4 ? 3 / Math.PI : Math.cos(this.phase - Math.PI / 6);
    // Estimate 0.051 V peak line-to-line per rad/s per ampere of field.
    const generated = enabled ? wave * this.alternatorSpeed * 0.051 * this.fieldCurrent : 0;
    const impedance = ((0.08 + 0.0022 * this.alternatorSpeed) * 38) / this.rating;
    const warning = live && generated < 8;
    const conductance = loads + (warning ? 1 / 15 + 3.36 / 144 : 0);
    const auxiliary = (live ? ignition : 0) + (this.regulator ? this.fieldCurrent : 0);
    this.solveBus(dt, crank, earth, level, generated, impedance, conductance, auxiliary);
    // Conventional claw-pole efficiency is about 40–60% (IEEE Trans. Energy
    // Conversion 20, 2005, p. 25). Include bearing drag and ventilation separately.
    this.alternatorMoment =
      drive * (0.12 + 0.000002 * this.alternatorSpeed * this.alternatorSpeed) +
      (this.alternatorCurrent * this.voltage) / (0.56 * Math.max(1, crank * drive));
    this.loadCurrent = conductance * this.voltage + auxiliary;
    this.batteryCurrent = this.loadCurrent + this.starterCurrent - this.alternatorCurrent;
    this.batteryVoltage = this.voltage + earth * this.batteryCurrent;
    this.surface += ((Math.min(0.45, Math.max(0, -this.batteryCurrent * 0.02)) - this.surface) * dt) / (18 + dt);
    this.charge = Math.min(this.capacity, Math.max(0, this.charge - (this.batteryCurrent * (this.batteryCurrent < 0 ? 0.85 : 1) * dt) / 3600));
    this.supply = live ? this.voltage : 0;
    this.voltmeter += ((this.supply - this.voltmeter) * dt) / (0.25 + dt);
    this.chargeLamp = warning ? Math.min(1, this.voltage / 12) : 0;
    this.lampCurrent = lighting * this.voltage;
    this.lampVoltage = lights ? this.voltage - this.lampCurrent * 0.04 : 0;
    const hot = this.heat[main ? 0 : 1];
    this.brightness = lights ? (hot * hot * hot * hot * this.lampVoltage * this.lampVoltage) / 144 : 0;
  }

  /** How brightly the turn signals of each side burn, 1 being right. A filament glows on for a moment. */
  get signalLeft(): number {
    return this.heat[5] ** 4;
  }
  get signalRight(): number {
    return this.heat[6] ** 4;
  }

  /** The stalk gets its current by way of the key, the hazard lights in any case. Returns what the lamps conduct. */
  private signals(dt: number, indicators: Controls['indicators'], live: boolean): number {
    const flashes = indicators === 'both' || (live && indicators !== 'off');
    const [left, right] = [flashes && indicators !== 'right' ? 2 - Number(this.faults.deadIndicator ?? false) : 0, flashes && indicators !== 'left' ? 2 : 0];
    const { flasher } = this;
    flasher.step(dt, flashes ? this.voltage : 0, ((left + right) * INDICATOR) / 12);
    const lit = flasher.isClosed;
    return ((this.filament(5, lit && left > 0, dt) * left + this.filament(6, lit && right > 0, dt) * right) * INDICATOR) / 144;
  }

  private solveBus(
    dt: number,
    crank: number,
    earth: number,
    level: number,
    generated: number,
    impedance: number,
    conductance: number,
    auxiliary: number,
  ) {
    const faults = this.faults;
    // Solve the bus and motor together. A series field gives flux proportional to
    // current until saturation. The same constant produces back EMF and torque.
    // Fit the geared motor to Denton, Advanced Automotive Fault Diagnosis, ch. 6,
    // p. 243 (roughly 150 A running, over 500 A stalled for a light car).
    // Estimate 16 milliohm windings, 125 A saturation, 0.42 Nm/A at the ring
    // gear before 16% transmission losses. Wear adds up to 80 milliohm at the brushes.
    const motor = 0.016 + 0.08 * (faults.wornStarter ?? 0);
    const constant = 0.42;
    const source = this.openVoltage + this.surface;
    const internal = this.resistance + earth;
    // A depleted battery cannot continue supplying current indefinitely.
    const available = (this.charge * 3600) / dt;
    const charging = internal + 0.025 + 0.18 * level * level * level;
    let low = 0;
    let high = 24;
    for (let iteration = 0; iteration < 16; iteration++) {
      const bus = (low + high) / 2;
      const battery = Math.min(available, (source - bus) / (source >= bus ? internal : charging));
      const output = Math.min(this.rating, Math.max(0, (generated - 1.4 - bus) / impedance));
      const starterCurrent = this.bridged ? Math.max((bus - constant * crank) / motor, bus / (motor + (constant * crank) / SATURATION)) : 0;
      if (battery + output > starterCurrent + conductance * bus + auxiliary) low = bus;
      else high = bus;
      this.starterCurrent = starterCurrent;
      this.alternatorCurrent = output;
      this.voltage = bus;
    }
    this.starterMoment = 0.84 * constant * Math.min(1, this.starterCurrent / SATURATION) * this.starterCurrent;
  }
}
