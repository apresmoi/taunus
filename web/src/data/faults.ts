// What can be wrong with the running car, to try it out. Each of them changes a size in the simulation (sim/types.ts),
// and what one sees and hears follows from that.

import { figure, localised, type Named, t } from '../lang';
import type { Controls, Faults } from '../sim/types';

export interface FaultKind extends Named {
  id: string;
  area: string;
  /** What one notices of it. */
  signs: string;
  /** The problem in the guide that leads to it. */
  problem?: string;
  /** Only for cars that have what can fail there. */
  on?: 'points';
  /** How much of it: from, to and by steps, where it is on a sound car, and where it begins when somebody switches it on. */
  amount?: { from: number; to: number; step: number; sound: number; begin: number; say: (value: number) => string };
  /** Or one of a few. */
  choices?: string[];
  /** What has to be switched on for it to show. */
  shows?: Partial<Pick<Controls, 'indicators'>>;
  /** Where one sees it best, if that isn't where its area belongs. */
  view?: string;
  /** Whether it is about one of the cylinders, or of the wheels. */
  one?: 'cylinder' | 'wheel';
  /** Puts it into the car. `which` is the cylinder or the wheel, from 0. */
  put: (faults: Faults, value: number, which: number) => void;
}

/** What somebody has switched on, by its id. */
export type FaultsChosen = Record<string, { value: number; which: number }>;

const AREAS = {
  ignition: t('Ignition'),
  belt: t('Timing belt'),
  mixture: t('Petrol and mixture'),
  compression: t('Compression'),
  exhaust: t('Exhaust'),
  heat: t('Water and oil'),
  current: t('Battery, charging and lamps'),
  running: t('Wheels and drive'),
};

const percent = (value: number) => t('{n} %', { n: figure(value * 100) });
/** What is left, said as what is lost. */
const lost = (value: number) => percent(1 - value);
/** What is right at 0, and off to either side of it by an amount that is said without its sign. */
const sideOf = (value: number, above: (amount: string) => string, below: (amount: string) => string, right: string) => (value ? (value > 0 ? above : below)(figure(Math.abs(value), Number.isInteger(value) ? 0 : 2)) : right);
const millimetres = (decimals: number) => (value: number) => `${figure(value, decimals)} mm`;
const four = <Sound = number>(value: number, which: number, sound = 0 as Sound) => [0, 1, 2, 3].map((i) => (i === which ? value : sound)) as [number | Sound, number | Sound, number | Sound, number | Sound];
const share = { from: 0, to: 1, step: 0.05, sound: 0, say: percent };
const left = { from: 0, to: 1, step: 0.05, sound: 1, say: lost };

const KINDS = localised<FaultKind>([
  // Ignition
  {
    id: 'timing', area: AREAS.ignition, name: 'Ignition timing', es: 'avance del encendido', problem: 'no-power',
    signs: t('Late, it is lazy and hot, and it pops in the exhaust. Far too late, the flame still burns when the inlet valve opens, and it bangs through the carburettor. Early, it pinks under load and kicks back when starting.'),
    amount: { from: -50, to: 40, step: 1, sound: 0, begin: -20, say: (value) => sideOf(value, (n) => t('{n}° early', { n }), (n) => t('{n}° late', { n }), t('right')) },
    put: (faults, value) => (faults.advance = value),
  },
  {
    id: 'lead-off', area: AREAS.ignition, name: 'A plug lead is off', es: 'un cable de bujía suelto', problem: 'misfire', one: 'cylinder',
    signs: t('It shakes and puffs unevenly, and vacuum falls each time that cylinder should have fired. Its petrol goes out unburnt.'),
    put: (faults, _, which) => (faults.deadPlug = [0, 1, 2, 3].map((i) => i === which)),
  },
  {
    id: 'leads-swapped', area: AREAS.ignition, name: 'Two plug leads are swapped', es: 'dos cables de bujía cambiados', problem: 'backfire',
    signs: t('Two cylinders get their spark at the wrong stroke: it limps on the other two, with bangs in the carburettor and the exhaust.'),
    choices: ['1-3', '3-4', '4-2', '2-1'],
    put: (faults, value) => {
      const order = [1, 3, 4, 2] as [number, number, number, number];
      const next = (value + 1) % 4;
      [order[value], order[next]] = [order[next], order[value]];
      faults.leads = order;
    },
  },
  {
    id: 'plug-gap', area: AREAS.ignition, name: 'Gap of the spark plugs', es: 'luz de las bujías', problem: 'misfire',
    signs: t('Too wide, the coil can’t jump it when the cylinder is full: it misfires at full throttle first. Too narrow, idle suffers.'),
    amount: { from: 0.2, to: 2.4, step: 0.05, sound: 0.85, begin: 1.6, say: millimetres(2) },
    put: (faults, value) => (faults.plugGap = four(value / 1000, -1, value / 1000)),
  },
  {
    id: 'fouled-plug', area: AREAS.ignition, name: 'A fouled spark plug', es: 'una bujía empastada', problem: 'rough-idle', one: 'cylinder',
    signs: t('Soot leads the voltage away before it can jump: now it fires, now it doesn’t.'),
    amount: { ...share, begin: 0.7 },
    put: (faults, value, which) => (faults.fouledPlug = four(value, which)),
  },
  {
    id: 'points-gap', area: AREAS.ignition, name: 'Gap of the breaker points', es: 'luz de los platinos', problem: 'hard-start-cold', on: 'points',
    signs: t('Too small, the coil is cut off late and the points burn. Too large, the coil has no time to fill at high revs.'),
    amount: { from: 0.1, to: 1, step: 0.05, sound: 0.4, begin: 0.8, say: millimetres(2) },
    put: (faults, value) => (faults.pointsGap = value / 1000),
  },
  {
    id: 'condenser', area: AREAS.ignition, name: 'Dead condenser', es: 'condensador muerto', problem: 'cranks-no-start', on: 'points',
    signs: t('The current arcs across the points instead of stopping at once, and the spark is thin. It hardly starts.'),
    put: (faults) => (faults.deadCondenser = true),
  },
  {
    id: 'coil', area: AREAS.ignition, name: 'Weak coil', es: 'bobina débil', problem: 'misfire',
    signs: t('It idles, but misfires when the cylinders are full: under load and at high revs.'),
    amount: { ...left, begin: 0.65 },
    put: (faults, value) => (faults.weakCoil = value),
  },
  {
    id: 'advance-stuck', area: AREAS.ignition, name: 'The centrifugal advance is stuck', es: 'avance centrífugo trabado', problem: 'no-power',
    signs: t('Idle is right, and the higher it revs the later comes the spark: no power at the top.'),
    put: (faults) => (faults.stuckAdvance = true),
  },
  {
    id: 'capsule', area: AREAS.ignition, name: 'Torn diaphragm in the vacuum advance', es: 'membrana del avance por vacío rota', problem: 'high-consumption',
    signs: t('At a steady speed the spark comes too late for the thin charge: it uses more petrol, and runs hotter.'),
    put: (faults) => (faults.leakyVacuumCapsule = true),
  },
  // Timing belt
  {
    id: 'belt-teeth', area: AREAS.belt, name: 'The timing belt is off its marks', es: 'correa de distribución corrida', problem: 'no-power',
    signs: t('Valves and spark are late or early together. Compression and vacuum fall, it idles badly and has no strength.'),
    amount: { from: -4, to: 4, step: 1, sound: 0, begin: 1, say: (value) => sideOf(value, (n) => t('teeth late: {n}', { n }), (n) => t('teeth early: {n}', { n }), t('on its marks')) },
    put: (faults, value) => (faults.beltTeeth = value),
  },
  {
    id: 'belt-slack', area: AREAS.belt, name: 'Loose timing belt', es: 'correa de distribución floja', problem: 'steady-knock',
    signs: t('It slaps against its cover, most of all when the revs fall. Very loose, it jumps a tooth.'),
    amount: { ...left, begin: 0.15 },
    put: (faults, value) => (faults.beltTension = value),
  },
  {
    id: 'belt-torn', area: AREAS.belt, name: 'The timing belt tears', es: 'se corta la correa de distribución', problem: 'cranks-no-start',
    signs: t('It dies at once. The starter turns it fast and evenly, because no valve holds the pressure.'),
    put: (faults) => (faults.beltTorn = true),
  },
  // Petrol and mixture
  {
    id: 'air-leak', area: AREAS.mixture, name: 'Air leak at the intake manifold', es: 'toma de aire en el múltiple', problem: 'rough-idle',
    signs: t('It hisses. The idle mixture gets too lean, idle hunts and vacuum stays low. With more throttle it hardly matters.'),
    amount: { from: 0, to: 60, step: 1, sound: 0, begin: 5, say: (value) => `${figure(value)} mm²` },
    put: (faults, value) => (faults.vacuumLeak = value * 1e-6),
  },
  {
    id: 'idle-mixture', area: AREAS.mixture, name: 'Idle mixture screw', es: 'tornillo de mezcla de ralentí', problem: 'rough-idle',
    signs: t('In, it gets lean, shakes and stalls. Out, it gets rich, soot and drops of water come out of the tail pipe.'),
    amount: { from: -2, to: 4, step: 0.25, sound: 0, begin: -0.5, say: (value) => sideOf(value, (n) => t('turns out: {n}', { n }), (n) => t('turns in: {n}', { n }), t('right')) },
    put: (faults, value) => (faults.idleMixture = value),
  },
  {
    id: 'idle-speed', area: AREAS.mixture, name: 'Idle speed screw', es: 'tornillo de marcha lenta', problem: 'fast-idle',
    signs: t('Holds the throttle a little open. Too much, and it runs on the main jet instead of the idle jet.'),
    amount: { from: 0.4, to: 4, step: 0.1, sound: 1, begin: 2, say: (value) => t('{n} % open', { n: figure(value * 100) }) },
    put: (faults, value) => (faults.idleStop = value),
  },
  {
    id: 'main-jet', area: AREAS.mixture, name: 'Size of the main jet', es: 'medida del chicler principal', problem: 'no-power',
    signs: t('Smaller, it is lean under load: hot, flat, it coughs. Larger, it is thirsty and sooty.'),
    amount: { from: 0.5, to: 1.6, step: 0.05, sound: 1, begin: 0.7, say: percent },
    put: (faults, value) => (faults.mainJet = value),
  },
  {
    id: 'float', area: AREAS.mixture, name: 'The float is set too high', es: 'flotante demasiado alto', problem: 'smell-petrol',
    signs: t('Petrol runs over into the manifold: it idles rich, smells and smokes black, and is hard to start when hot.'),
    amount: { from: 0, to: 12, step: 0.5, sound: 0, begin: 7.5, say: millimetres(1) },
    put: (faults, value) => (faults.floatHigh = value / 1000),
  },
  {
    id: 'choke', area: AREAS.mixture, name: 'The choke is stuck shut', es: 'cebador trabado', problem: 'black-smoke',
    signs: t('Warm, it drowns: black smoke, a lumpy idle, petrol in the oil.'),
    amount: { ...share, begin: 0.8 },
    put: (faults, value) => (faults.stuckChoke = value),
  },
  {
    id: 'squirt', area: AREAS.mixture, name: 'The accelerator pump gives nothing', es: 'el pique no inyecta', problem: 'hesitation',
    signs: t('Step on it quickly: it hesitates, coughs through the carburettor or stalls. Slowly, all is well.'),
    put: (faults) => (faults.deadAcceleratorPump = true),
  },
  {
    id: 'filter', area: AREAS.mixture, name: 'Clogged air filter', es: 'filtro de aire tapado', problem: 'no-power',
    signs: t('It gets less air and more petrol at once: weak at high revs, and rich.'),
    amount: { ...left, to: 1, from: 0.02, step: 0.02, begin: 0.1 },
    put: (faults, value) => (faults.airFilter = value),
  },
  {
    id: 'petrol-pump', area: AREAS.mixture, name: 'Weak petrol pump', es: 'bomba de nafta débil', problem: 'no-power',
    signs: t('It idles well and starves at full throttle, once the bowl is empty.'),
    amount: { ...left, begin: 0.1 },
    put: (faults, value) => (faults.weakFuelPump = value),
  },
  {
    id: 'petrol-filter', area: AREAS.mixture, name: 'Clogged petrol filter', es: 'filtro de nafta tapado', problem: 'no-power',
    signs: t('The same as with a weak pump: the faster, the emptier the bowl.'),
    amount: { ...share, step: 0.01, begin: 0.96 },
    put: (faults, value) => (faults.cloggedFuelFilter = value),
  },
  {
    id: 'water', area: AREAS.mixture, name: 'Water in the petrol', es: 'agua en la nafta', problem: 'cranks-no-start',
    signs: t('It stutters and dies, whatever the ignition does.'),
    amount: { ...share, begin: 0.35 },
    put: (faults, value) => (faults.waterInFuel = value),
  },
  {
    id: 'octane', area: AREAS.mixture, name: 'Octane of the petrol', es: 'octanaje de la nafta', problem: 'pinking',
    signs: t('Too low for its compression, the last of the charge goes off by itself: it pinks at full throttle and low revs, like marbles in a tin.'),
    amount: { from: 60, to: 100, step: 1, sound: 95, begin: 78, say: (value) => figure(value) },
    put: (faults, value) => (faults.octane = value),
  },
  // Compression
  {
    id: 'rings', area: AREAS.compression, name: 'Worn piston rings', es: 'aros gastados', problem: 'blue-smoke', one: 'cylinder',
    signs: t('Gas blows past the piston: less compression on that cylinder, oil that gets up, blue smoke, a piston that slaps.'),
    amount: { from: 0, to: 6, step: 0.2, sound: 0, begin: 2.4, say: (value) => t('a gap of {n} mm²', { n: figure(value, 1) }) },
    put: (faults, value, which) => (faults.wornRings = four(value * 1e-6, which)),
  },
  {
    id: 'valve', area: AREAS.compression, name: 'A burnt exhaust valve', es: 'una válvula de escape quemada', problem: 'misfire', one: 'cylinder',
    signs: t('It no longer seals. That cylinder pulls little, and one hears a puff in the exhaust at each of its turns.'),
    amount: { from: 0, to: 30, step: 1, sound: 0, begin: 12, say: (value) => t('a gap of {n} mm²', { n: figure(value) }) },
    put: (faults, value, which) => (faults.burntValve = four(value * 1e-6, which)),
  },
  {
    id: 'gasket', area: AREAS.compression, name: 'Head gasket blown between cylinders', es: 'junta de tapa soplada entre cilindros', problem: 'misfire',
    signs: t('The fire of one cylinder gets into the next: both are weak, and the vacuum needle swings.'),
    amount: { from: 0, to: 20, step: 0.5, sound: 0, begin: 1, say: (value) => t('a gap of {n} mm²', { n: figure(value, 1) }) },
    put: (faults, value) => (faults.headGasket = value * 1e-6),
  },
  {
    id: 'adjuster', area: AREAS.compression, name: 'A lash adjuster without oil', es: 'un botador sin aceite', problem: 'left-tick', one: 'cylinder',
    signs: t('A light tick at half the engine’s speed, from under the valve cover.'),
    amount: { from: 0, to: 1.5, step: 0.05, sound: 0, begin: 0.6, say: millimetres(2) },
    put: (faults, value, which) => (faults.lifterPlay = four(value, which)),
  },
  {
    id: 'bearings', area: AREAS.compression, name: 'Worn big end bearings', es: 'cojinetes de biela gastados', problem: 'deep-knock',
    signs: t('A dull knock under load and when lifting off, and little oil pressure when it is hot.'),
    amount: { ...share, begin: 0.8 },
    put: (faults, value) => (faults.wornBearings = value),
  },
  // Exhaust
  {
    id: 'exhaust-leak', area: AREAS.exhaust, name: 'Leak at the exhaust manifold', es: 'fuga en el múltiple de escape', problem: 'exhaust-blowing',
    signs: t('Sharp puffs from the engine bay at each firing, loudest when cold and under load.'),
    amount: { from: 0, to: 200, step: 5, sound: 0, begin: 60, say: (value) => `${figure(value)} mm²` },
    put: (faults, value) => (faults.exhaustLeak = value * 1e-6),
  },
  {
    id: 'exhaust-blocked', area: AREAS.exhaust, name: 'Blocked silencer', es: 'silenciador tapado', problem: 'no-power',
    signs: t('It can’t breathe out: it idles, but does not rev, and vacuum falls the longer one holds it.'),
    amount: { ...left, from: 0.01, step: 0.01, begin: 0.05 },
    put: (faults, value) => (faults.exhaust = value),
  },
  // Water and oil
  {
    id: 'thermostat', area: AREAS.heat, name: 'Stuck thermostat', es: 'termostato trabado', problem: 'runs-hot',
    signs: t('Shut, the engine boils while the radiator stays cold. Open, it never gets warm.'),
    choices: [t('shut'), t('open')],
    put: (faults, value) => (faults.thermostat = value ? 'stuck open' : 'stuck shut'),
  },
  {
    id: 'radiator', area: AREAS.heat, name: 'Clogged radiator', es: 'radiador tapado', problem: 'runs-hot',
    signs: t('It gets hot on the road and under load, less when idling.'),
    amount: { ...left, begin: 0.2 },
    put: (faults, value) => (faults.radiator = value),
  },
  {
    id: 'coolant', area: AREAS.heat, name: 'Coolant is missing', es: 'falta refrigerante', problem: 'loses-coolant',
    signs: t('The pump moves air: the needle climbs, and steam comes out at the cap.'),
    amount: { ...left, begin: 0.45 },
    put: (faults, value) => (faults.coolant = value),
  },
  {
    id: 'oil', area: AREAS.heat, name: 'Oil is missing', es: 'falta aceite', problem: 'low-oil-pressure',
    signs: t('The pump sucks air: the lamp flickers, first in bends and at high revs, and the valves begin to tick.'),
    amount: { ...left, begin: 0.15 },
    put: (faults, value) => (faults.oilLevel = value),
  },
  {
    id: 'fan-belt', area: AREAS.heat, name: 'Slack fan belt', es: 'correa del ventilador floja', problem: 'belt-squeal',
    signs: t('It squeals when the revs rise, charges little and cools badly.'),
    amount: { ...left, begin: 0.2 },
    put: (faults, value) => (faults.fanBelt = value),
  },
  // Battery and charging
  {
    id: 'battery', area: AREAS.current, name: 'Discharged battery', es: 'batería descargada', problem: 'starter-slow',
    signs: t('The starter turns slowly or only clicks. Meanwhile little is left for the spark.'),
    amount: { ...left, begin: 0.12 },
    put: (faults, value) => (faults.battery = value),
  },
  {
    id: 'alternator', area: AREAS.current, name: 'The alternator does not charge', es: 'el alternador no carga', problem: 'not-charging',
    signs: t('The red lamp stays on, and the voltage sinks from 14 to 12 and below.'),
    put: (faults) => (faults.deadAlternator = true),
  },
  {
    id: 'earth', area: AREAS.current, name: 'Bad earth', es: 'masa floja', problem: 'starter-slow',
    signs: t('The battery is full, and yet the starter crawls: the volts are lost on the way.'),
    amount: { ...share, begin: 0.5 },
    put: (faults, value) => (faults.badEarth = value),
  },
  {
    id: 'starter', area: AREAS.current, name: 'Worn starter', es: 'burro de arranque gastado', problem: 'starter-slow',
    signs: t('It turns slowly although it gets its volts, and grinds.'),
    amount: { ...share, begin: 0.6 },
    put: (faults, value) => (faults.wornStarter = value),
  },
  {
    id: 'dead-indicator', area: AREAS.current, name: 'A burnt-out turn signal bulb', es: 'una lámpara de guiño quemada', problem: 'indicators', shows: { indicators: 'left' }, view: 'workshop',
    signs: t('The front left one stays dark, and that side flashes twice as fast: with half the current the flasher lets go early. The green arrow and the ticking tell it from the driver’s seat.'),
    put: (faults) => (faults.deadIndicator = true),
  },
  // Wheels and drive
  {
    id: 'tyre', area: AREAS.running, name: 'Pressure in a tyre', es: 'presión de una cubierta', problem: 'pulls-to-side', one: 'wheel',
    signs: t('It sinks onto its shoulders, gets hot, drags to its side and floats in bends.'),
    amount: { from: 0, to: 3.5, step: 0.05, sound: 1.8, begin: 0.7, say: (value) => t('{n} bar ({psi} psi)', { n: figure(value, 2), psi: figure(value * 14.504) }) },
    put: (faults, value, which) => (faults.tyrePressure = four(value * 1e5, which, null)),
  },
  {
    id: 'clutch', area: AREAS.running, name: 'Worn clutch', es: 'embrague gastado', problem: 'clutch-slips',
    signs: t('In a high gear the revs rise and the car does not, and it smells.'),
    amount: { ...share, begin: 0.8 },
    put: (faults, value) => (faults.wornClutch = value),
  },
  {
    id: 'dampers', area: AREAS.running, name: 'Worn shock absorbers', es: 'amortiguadores gastados', problem: 'wallows',
    signs: t('It goes on bouncing after a bump, and the wheels leave the road.'),
    amount: { ...share, begin: 0.9 },
    put: (faults, value) => (faults.wornDampers = value),
  },
  {
    id: 'gearbox', area: AREAS.running, name: 'Worn gearbox', es: 'caja gastada', problem: 'gearbox-whines',
    signs: t('It whines, and grinds when a gear goes in.'),
    amount: { ...share, begin: 0.8 },
    put: (faults, value) => (faults.wornGearbox = value),
  },
  {
    id: 'axle', area: AREAS.running, name: 'Play in the rear axle', es: 'juego en el diferencial', problem: 'driveline-clunk',
    signs: t('It clunks when one steps on the throttle or lifts off, and howls at a steady speed.'),
    amount: { ...share, begin: 0.8 },
    put: (faults, value) => (faults.axlePlay = value),
  },
  {
    id: 'brakes', area: AREAS.running, name: 'Weak brakes', es: 'frenos flojos', problem: 'pedal-sinks',
    signs: t('The pedal goes down and the car hardly slows.'),
    amount: { ...share, begin: 0.7 },
    put: (faults, value) => (faults.brakes = value),
  },
  {
    id: 'discs', area: AREAS.running, name: 'Warped brake discs', es: 'discos alabeados', problem: 'brakes-pulse',
    signs: t('Pedal and steering wheel shake when one brakes from speed.'),
    amount: { ...share, begin: 0.8 },
    put: (faults, value) => (faults.warpedDiscs = value),
  },
]);

export { KINDS as FAULTS };

/** Those that a car can have. */
export function faultsOf({ hasPoints }: { hasPoints: boolean }): FaultKind[] {
  return KINDS.filter(({ on }) => on !== 'points' || hasPoints);
}

/** Those that lead to a problem of the guide. */
export function faultsFor(problem: string, car: { hasPoints: boolean }): FaultKind[] {
  return faultsOf(car).filter((kind) => kind.problem === problem);
}

/** Where one sees best what it does, among the views of the running car (pages/car/run/views.ts). */
export function viewOf({ area, view }: FaultKind): string {
  if (view !== undefined) return view;
  const views = { [AREAS.ignition]: 'ignition', [AREAS.mixture]: 'mixture', [AREAS.exhaust]: 'exhaust', [AREAS.heat]: 'water', [AREAS.current]: 'current', [AREAS.running]: '' };
  return views[area] ?? 'engine';
}

/** What was chosen, as the car takes it. */
export function faultsFrom(chosen: FaultsChosen): Faults {
  const faults: Faults = {};
  for (const kind of KINDS) {
    const one = chosen[kind.id];
    if (one) kind.put(faults, one.value, one.which);
  }
  return faults;
}

/** What has to be switched on for what has been chosen just now to show. */
export function shownWith(chosen: FaultsChosen, before: FaultsChosen): FaultKind['shows'] {
  return KINDS.find(({ id, shows }) => shows && id in chosen && !(id in before))?.shows;
}

export function newlyChosen({ amount }: FaultKind): FaultsChosen[string] {
  return { value: amount?.begin ?? 0, which: 0 };
}
