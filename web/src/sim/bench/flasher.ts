// How fast the turn signals flash, how soon and how loudly they begin, with the engine off and on, and with a dead bulb.
// Ford's owner's manual (p. 34) gives the sign: faster than normal means a bulb has burnt out. 60 to 120 flashes a minute are allowed.
// node run.mjs src/sim/bench/flasher.ts

import { Driver } from '../../running/driver';
import { Machine, makeVoices } from '../machine';
import type { Controls, Faults } from '../types';

const RATE = 48000;
const [BEGINS, ENDS] = [4, 9]; // seconds

function flash(name: string, indicators: Controls['indicators'], runs: boolean, faults: Faults = {}) {
  const machine = new Machine({ version: 'ar-1983-gt-sp5-coupe', rate: RATE, faults });
  const driver = new Driver(machine);
  const voices = makeVoices(1);
  machine.controls.key = 'on';
  if (runs) driver.startUp();
  const { electrics } = machine;
  const closes: number[] = [];
  let [wasClosed, loudest, brightest] = [false, 0, 0];
  for (let i = 0; i < ENDS * RATE; i++) {
    if (i === BEGINS * RATE) machine.controls.indicators = indicators;
    if (runs) driver.step(machine.dt);
    machine.step(voices, 0);
    const { isClosed } = electrics.flasher;
    if (isClosed && !wasClosed) closes.push(i / RATE);
    wasClosed = isClosed;
    loudest = Math.max(loudest, Math.abs(voices.dash[0]));
    brightest = Math.max(brightest, electrics.signalLeft, electrics.signalRight);
  }
  const rate = (60 * (closes.length - 2)) / (closes.at(-1)! - closes[1]);
  console.log(`${name.padEnd(28)} ${rate.toFixed(0).padStart(4)} a minute, the first after ${(closes[0] - BEGINS).toFixed(2)} s, brightness ${brightest.toFixed(2)}, clicks of ${loudest.toFixed(3)} Pa, ${electrics.voltage.toFixed(1)} V`);
}

flash('engine off', 'left', false);
flash('engine on', 'left', true);
flash('hazard lights', 'both', true);
flash('a dead bulb', 'left', true, { deadIndicator: true });
flash('a weak battery, engine off', 'left', false, { battery: 0.1 });
