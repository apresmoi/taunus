import { Vector3 } from 'three';
import type { Opened } from '../../../viewer/car/car-scene';
import type { CarViewer } from '../../../viewer/car/car-viewer';
import type { Kind } from '../../../viewer/car/flows';

// Camera framing estimated from the measured car. Keep the small parts at the centre of the first view.
function system(id: Kind, name: string, es: string, kinds: Kind[], centre: number[], radius: number,
  azimuth: number, polar: number, glass: RegExp, whole: RegExp, cut: RegExp, faint: RegExp) {
  const at = new Vector3().fromArray(centre);
  const side = { azimuth: azimuth * Math.PI / 180, polar: polar * Math.PI / 180 };
  const plane = id === 'exhaust'
    ? { facing: new Vector3(0, 1, 0), at: new Vector3(0, .63, 0) }
    : { facing: new Vector3(Math.sign(azimuth), 0, 0), at: new Vector3(id === 'petrol' ? -.33 : 0, 0, 0) };
  const opened: Opened = { glass, whole, cut, faint, plane };
  return {
    id, name, es, kinds, opened, at, radius, ...side,
    show(viewer: CarViewer) {
      viewer.scene.openUp(opened);
      viewer.camera.showBall(at, radius, 0.86, side);
    },
  };
}

const engine = /^engine\/(cylinder-block|cylinder-head|valve-cover|crankshaft|oil-pan)$/;
export const SYSTEMS = [
  system('petrol', 'Petrol', 'Nafta', ['petrol'], [.204,.57,1.36], .32, 103, 68,
    /^(accessories|systems)\/(fuel-(?!tank$)|carburettor)/, /^accessories\/(throttle-valves|choke-plate|automatic-choke)/,
    /^systems\/fuel-tank$/, engine),
  system('mixture', 'Air and mixture', 'Aire y mezcla', ['mixture','petrol'], [.124,.715,1.31], .305, 104, 74,
    /^accessories\/(air-filter|intake-manifold|carburettor)/, /^(accessories\/(throttle-valves|choke-plate)|engine\/valve-intake-)/,
    /^engine\/cylinder-head$/, engine),
  system('ignition', 'Ignition', 'Encendido', ['ignition'], [.08,.694,1.23], .46, -18, 57,
    /^accessories\/(spark-plug-lead-|coil-lead|distributor-(cap|housing)|ignition-coil|ignition-module-cable|breaker-housing|breaker-coil-wire)|^wiring\/loom-(coil|column|battery-plus|engine-bay-passenger|bulkhead)/,
    /^(engine\/spark-plug-|accessories\/(distributor-|breaker-|ignition-module|battery$))/, /^$/, engine),
  system('exhaust', 'Exhaust', 'Escape', ['exhaust'], [.06,.4,-.27], 1.25, -97, 69,
    /^(systems|accessories)\/exhaust-/, /^engine\/valve-exhaust-/, /^engine\/cylinder-head$/, engine),
  system('water', 'Cooling', 'Refrigeración', ['water'], [0,.57,1.43], .51, -52, 68,
    /^systems\/(radiator|heater-(hose|pipe|core)|thermostat|choke-)|^accessories\/water-pump$/, /^accessories\/water-pump-(shaft|pulley)/,
    /^engine\/(cylinder-head|cylinder-block)$/, engine),
  system('oil', 'Lubrication', 'Lubricación', ['oil'], [.042,.46,1.3], .39, 63, 73,
    /^(engine\/(oil-(?!pan$|pump-.*rotor)|cylinder-)|accessories\/oil-filter)/, /^engine\/(crankshaft|camshaft|oil-pump-.*rotor)/,
    /^engine\/oil-pan$/, engine),
  system('current', 'Electric current', 'Corriente eléctrica', ['current'], [0,.62,1.32], .81, 8, 32,
    /^wiring\/loom-(engine-bay|bulkhead|battery|starter|alternator|coil|lamps|front|regulator|headlamp|column)|^accessories\/battery-(earth|starter|cable)/,
    /^accessories\/(battery|starter|alternator|ignition-coil|voltage-regulator|headlamp-relay)|^body\/headlamp/,
    /^$/, engine),
];
