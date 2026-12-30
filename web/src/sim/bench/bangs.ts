// How strong and how loud the burns in the pipes are, against the exhaust of a sound engine at the same pedal: joules, and
// pascals at one metre from the tailpipe and from the air filter.
// node run.mjs src/sim/bench/bangs.ts [pedal]

import { Driver } from '../../running/driver';
import { NO_WISHES } from '../../running/orders';
import { Machine, makeVoices } from '../machine';
import type { Faults } from '../types';

const RATE = 24000;
const [pedal = '0.12'] = process.argv.slice(2);

function listen(name: string, faults: Faults) {
  const machine = new Machine({ version: 'ar-1983-gt-sp5-coupe', rate: RATE });
  const driver = new Driver(machine);
  const voices = makeVoices(1);
  const { pipes, motion } = machine.engine;
  const ways = { back: { events: pipes.backfires, burns: [] as number[], loudest: 0, most: 0 }, after: { events: pipes.afterfires, burns: [] as number[], loudest: 0, most: 0 } };
  const peaks = { tail: 0, intake: 0 };
  let turns = 0;
  driver.startUp();
  for (let i = 0; i < 14 * RATE; i++) {
    const time = i / RATE;
    if (i === 5 * RATE) machine.change(faults);
    // Up to the wanted pedal, held, and at the end let go of
    driver.wishes = { ...NO_WISHES, throttle: time < 3 ? 0 : time < 12 ? Number(pedal) : 0 };
    driver.step(machine.dt);
    machine.step(voices, 0);
    if (time < 5) continue;
    if (time < 12) turns += (motion.speed * machine.dt) / (2 * Math.PI);
    peaks.tail = Math.max(peaks.tail, Math.abs(voices.tailpipe[0]));
    peaks.intake = Math.max(peaks.intake, Math.abs(voices.intake[0]));
    for (const way of Object.values(ways)) {
      way.most = Math.max(way.most, way.events.heat);
      if (!way.events.heat && way.most) {
        if (way.most > 20) way.burns.push(Math.round(way.most));
        way.most = 0;
      }
    }
  }
  const say = ({ burns }: { burns: number[] }) => `${burns.length}, up to ${Math.max(0, ...burns)} J`;
  console.log(`${name.padEnd(18)} ${((turns / 7) * 60).toFixed(0).padStart(5)} rpm   intake ${say(ways.back).padEnd(20)} ${peaks.intake.toFixed(1).padStart(6)} Pa   exhaust ${say(ways.after).padEnd(20)} ${peaks.tail.toFixed(1).padStart(6)} Pa`);
}

listen('sound', {});
for (const advance of [-20, -35, -50, -65, 20, 35, 50, 65]) listen(`spark ${advance}°`, { advance });
for (const beltTeeth of [1, 2, 3, -1, -2, -3]) listen(`belt ${beltTeeth} teeth`, { beltTeeth });
listen('dead plug', { deadPlug: [false, true] });
listen('air leak', { vacuumLeak: 30e-6 });
listen('lean', { mainJet: 0.75, idleJet: 0.75 });
listen('rich', { mainJet: 1.35, idleJet: 1.35 });
listen('leads 1-3', { leads: [3, 1, 4, 2] });
listen('leads 3-4', { leads: [1, 4, 3, 2] });
listen('burnt valve', { burntValve: [6e-6, 0, 0, 0] });
listen('weak coil', { weakCoil: 0.5 });
