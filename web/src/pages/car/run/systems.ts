import { Vector3 } from 'three';
import { isNarrow } from '../../../ui/narrow';
import type { Opened } from '../../../viewer/car/car-scene';
import type { CarViewer } from '../../../viewer/car/car-viewer';
import type { Kind } from '../../../viewer/car/flows';

// Camera balls and section planes estimated from the measured assemblies, in millimetres.
function frame(x: number, y: number, z: number, radius: number, azimuth: number, polar: number) {
  return {
    ball: { at: new Vector3(x, y, z).multiplyScalar(.001), radius: radius / 1000 },
    side: { azimuth: azimuth * Math.PI / 180, polar: polar * Math.PI / 180 },
  };
}

function place(id: string, name: string, es: string, camera: ReturnType<typeof frame>, opened?: Opened) {
  return { id, name, es, ...camera, opened };
}

function section(cut: RegExp, whole: RegExp, glass: RegExp, x: number, facing = 1): Opened {
  return { cut, whole, glass, plane: { facing: new Vector3(facing, 0, 0), at: new Vector3(x / 1000, 0, 0) } };
}

function system(id: Kind, name: string, es: string, camera: ReturnType<typeof frame>, opened: Opened, places: ReturnType<typeof place>[]) {
  const kinds: Kind[] = id === 'mixture' ? ['mixture', 'petrol'] : [id];
  return {
    id, name, es, kinds, opened, places, ...camera,
    show(viewer: CarViewer, point?: ReturnType<typeof place>) {
      const fitted = point?.id === 'fuel-filter' && viewer.state.getState().sold;
      const portrait = !point && isNarrow() && (id === 'petrol' || id === 'exhaust');
      const overview = portrait ? frame(0, 450, -210, 1390, 12, 27) : camera;
      const { ball, side } = fitted ? frame(315, 375, 1470, 73, 88, 75) : point ?? overview;
      viewer.running.setFlowPlace(point?.id ?? '');
      viewer.scene.openUp(point?.opened ?? opened);
      viewer.camera.showBall(ball.at, ball.radius, .78, side);
    },
  };
}

const none = /^$/;
const plates = /^accessories\/(throttle-valves|choke-plate|automatic-choke)/;
const carb = /^accessories\/carburettor/;
const throat: Opened = {
  cut: carb, whole: plates, glass: none,
  plane: { facing: new Vector3(0, 0, -1), at: new Vector3(.195, .728, 1.268) },
};
const head = /^engine\/cylinder-head$/;
const highVoltage = /^accessories\/(spark-plug-lead-|coil-lead|ignition-module-cable|breaker-coil-wire)/;
const distributor = /^accessories\/(distributor-(cap|housing)|breaker-housing)/;
const ignition = /^accessories\/(distributor$|distributor-(?!cap|housing)|breaker-(?!housing)|ignition-module|battery$)|^engine\/spark-plug-|^inside\/ignition-switch/;
const valves = /^engine\/valve-exhaust-/;
const exhaust = /^(systems|accessories)\/exhaust-/;
const cooling = /^systems\/(radiator|heater-(hose|pipe|core)|thermostat|choke-)|^accessories\/water-pump$/;
const shaft = /^accessories\/water-pump-(shaft|pulley)/;
const shafts = /^engine\/(crankshaft|camshaft|oil-pump-.*rotor)/;
const oil = /^engine\/oil-(pickup|pump-body|pump-cover)|^accessories\/oil-filter/;
const castings = /^engine\/(cylinder-head|cylinder-block)$/;

function silencer(y: number): Opened {
  return { cut: /^systems\/exhaust-(.*silencer|system$)/, glass: /^(systems|accessories)\/exhaust-(?!.*silencer|system$)/, whole: valves,
    plane: { facing: new Vector3(0, 1, 0), at: new Vector3(0, y / 1000, 0) } };
}

export const SYSTEMS = [
  system('petrol', 'Petrol', 'Nafta', frame(0, 483, -180, 1230, 87, 64),
    section(/^systems\/fuel-tank$/, plates, /^(accessories|systems)\/(fuel-(?!tank)|carburettor)/, -330), [
      place('tank', 'Tank', 'Tanque', frame(-334, 390, -1760, 370, 64, 62)),
      place('pump', 'Pump', 'Bomba', frame(238, 437, 1457, 73, 91, 77), section(/^accessories\/fuel-pump$/, none, /^systems\/fuel-/, 238)),
      place('fuel-filter', 'Filter', 'Filtro', frame(418, 570, 1600, 84, 111, 61)),
      place('bowl', 'Bowl and jets', 'Cuba y surtidores', frame(195, 725, 1310, 64, 54, 61), section(carb, plates, none, 188)),
      place('venturis', 'Venturis', 'Venturis', frame(195, 728, 1268, 83, 166, 78), throat),
    ]),
  system('mixture', 'Air and mixture', 'Aire y mezcla', frame(151, 711, 1310, 317, 104, 64),
    section(head, /^(accessories\/(throttle-valves|choke-plate)|engine\/valve-intake-)/, /^accessories\/(air-filter|intake-manifold|carburettor)/, 6), [
      place('air', 'Air filter', 'Filtro de aire', frame(224, 795, 1330, 268, 54, 39)),
      place('throats', 'Throats', 'Gargantas', frame(195, 728, 1268, 94, 166, 78), throat),
      place('manifold', 'Manifold', 'Múltiple', frame(135, 620, 1300, 215, 109, 108)),
      place('valves', 'Valves', 'Válvulas', frame(23, 638, 1398, 119, 68, 82)),
    ]),
  system('ignition', 'Ignition', 'Encendido', frame(30, 685, 1140, 612, -22, 48),
    section(distributor, ignition, /^accessories\/(spark-plug-lead-|coil-lead|ignition-module-cable|breaker-coil-wire|ignition-coil)|^wiring\/loom-(coil|column|battery-plus|engine-bay-passenger|bulkhead)/, 215, -1), [
      place('switch', 'Battery and switch', 'Batería y contacto', frame(0, 735, 1070, 710, -52, 31)),
      place('coil', 'Coil', 'Bobina', frame(341, 830, 936, 101, 15, 58), { cut: /^accessories\/ignition-coil$/, whole: /^accessories\/ignition-coil-(top|bracket)/, glass: highVoltage, plane: { facing: new Vector3(0, 0, 1), at: new Vector3(0, 0, .937) } }),
      place('distributor', 'Distributor', 'Distribuidor', frame(208, 596, 1400, 73, 85, 39), section(distributor, /^accessories\/(distributor$|distributor-(?!cap|housing)|breaker-(?!housing|moving-point))/, highVoltage, 208)),
      place('plug', 'Plug', 'Bujía', frame(-24, 605, 1429, 54, 123, 108), section(head, /^engine\/spark-plug-/, highVoltage, -35)),
    ]),
  system('exhaust', 'Exhaust', 'Escape', frame(80, 405, -270, 1250, -97, 68), section(head, valves, exhaust, 5, -1), [
    place('valves', 'Valves', 'Válvulas', frame(-45, 640, 1420, 126, -72, 81)),
    place('manifold', 'Manifold', 'Múltiple', frame(-139, 550, 1300, 311, -100, 64)),
    place('first', 'First silencer', 'Primer silenciador', frame(115, 200, 55, 275, -86, 35), silencer(195)),
    place('second', 'Second silencer', 'Segundo silenciador', frame(568, 322, -1820, 265, -85, 37), silencer(324)),
    place('tail', 'Tailpipe', 'Salida', frame(545, 330, -2070, 151, -143, 71)),
  ]),
  system('water', 'Cooling', 'Refrigeración', frame(0, 557, 1410, 502, -59, 64), section(castings, shaft, cooling, 7, -1), [
    place('pump', 'Pump', 'Bomba', frame(-61, 487, 1540, 148, -53, 78)),
    place('block', 'Block and head', 'Block y tapa', frame(0, 570, 1300, 296, -94, 54)),
    place('thermostat', 'Thermostat', 'Termostato', frame(-42, 646, 1533, 83, -75, 67), section(/^systems\/thermostat/, none, /^systems\/(radiator-hose|heater-hose)/, -42, -1)),
    place('radiator', 'Radiator', 'Radiador', frame(0, 521, 1745, 354, 23, 77)),
    place('heater', 'Heater', 'Calefacción', frame(-251, 740, 1080, 205, -124, 68)),
  ]),
  system('oil', 'Lubrication', 'Lubricación', frame(44, 473, 1300, 424, 78, 77),
    section(/^engine\/(oil-pan|cylinder-block|cylinder-head)$/, shafts, oil, 6), [
      place('sump', 'Sump and pickup', 'Cárter y chupador', frame(32, 260, 1240, 224, 78, 65), section(/^engine\/oil-pan$/, /^engine\/oil-pump-/, oil, 69)),
      place('pump', 'Pump', 'Bomba', frame(105, 339, 1382, 74, 9, 149), section(none, /^engine\/oil-pump-.*rotor/, /^engine\/oil-(pump-body|pickup)/, 102)),
      place('filter', 'Filter', 'Filtro', frame(169, 450, 1200, 133, 40, 63)),
      place('bearings', 'Bearings', 'Cojinetes', frame(25, 393, 1300, 279, 92, 69)),
      place('cam', 'Camshaft', 'Árbol de levas', frame(0, 745, 1300, 272, 89, 62)),
    ]),
  system('current', 'Electric current', 'Corriente eléctrica', frame(0, 602, 1270, 844, 9, 34),
    section(none, /^accessories\/(battery|starter|alternator|ignition-coil|voltage-regulator|headlamp-relay)|^body\/headlamp/, /^accessories\/battery-(earth|starter|cable)/, 0), [
      place('battery', 'Battery', 'Batería', frame(-459, 671, 1545, 232, -14, 42)),
      place('starter', 'Starter', 'Burro', frame(-164, 375, 1178, 184, -85, 77), section(none, /^accessories\/starter/, none, 0)),
      place('alternator', 'Alternator', 'Alternador', frame(-218, 471, 1490, 173, -65, 67), section(none, /^accessories\/alternator/, none, 0)),
      place('regulator', 'Regulator', 'Regulador', frame(-488, 672, 1105, 122, 28, 62), section(none, /^accessories\/voltage-regulator/, none, 0)),
      place('lamps', 'Lamps', 'Faros', frame(0, 629, 1740, 534, 7, 45)),
    ]),
];
