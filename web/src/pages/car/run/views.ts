// What to look at while the car runs.

import { Vector3 } from 'three';
import { localised, type Named } from '../../../lang';
import type { CarPart, Opened } from '../../../viewer/car/car-scene';
import type { CarViewer } from '../../../viewer/car/car-viewer';
import { VIEWS as PLACES, type Place } from '../../../viewer/car/views';
import { isNarrow } from '../../../ui/narrow';
import { SYSTEMS } from './systems';

interface RunView extends Named {
  /** In the address: run/engine. The road is what one gets without any. */
  id: string;
  /** Returns how to end it, if there is something to end. */
  show: (viewer: CarViewer) => (() => void) | void;
}

/** Sawn along its cylinders, seen from the driver's side. Through the glass of the carburettor and its manifold one sees what flows. */
const ENGINE: Opened = {
  cut: /^(engine\/.*|accessories\/water-pump(-gasket)?)$/,
  whole: /^(engine\/timing-belt|accessories\/(spark-plug-\d|crankshaft-pulley|water-pump-(pulley|shaft)|fan-belt|alternator-.*|exhaust-(manifold|headers).*)|drivetrain\/clutch-(disc|pressure-plate))$/,
  glass: /^accessories\/(intake-manifold|carburettor-(body|cover|throttle-body)|distributor-(cap|housing|vacuum-unit)|fuel-pump)$/,
  plane: { facing: new Vector3(0.99970722, 0.02008338, -0.01349557), at: new Vector3(0.0075, 0.3675, 1.3025) },
};
/** And the gearbox along its shafts. */
const GEARBOX: Opened = {
  cut: /^drivetrain\/(bell-housing|gearbox-(case|extension|cover)|engine-rear-plate|input-bearing-retainer|clutch-pressure-plate)$/,
  whole: /^(drivetrain\/(?!clutch-cable|clutch-pressure|gearbox-(?!rear-seal)|input-bearing-retainer|handbrake|rear-|bell|engine-rear).*|engine\/(crankshaft|flywheel.*|ring-gear))$/,
  glass: /^$/,
  plane: { facing: new Vector3(1, 0, 0), at: new Vector3(0.004, 0, 0) },
  power: true,
};

/** Over the rim of the steering wheel, or its spokes would hide half of them. */
const INSTRUMENTS: Place = { azimuth: 180, polar: 70, at: { center: [0.33, 0.88, 0.55], radius: 0.17, farthest: 0.72 } };

const place = (id: string) => PLACES.find((one) => one.id === id)!;

export const VIEWS: RunView[] = localised<RunView>([
  {
    id: '',
    name: 'On the road',
    es: 'en la ruta',
    show: (viewer) => {
      viewer.scene.openUp(null);
      viewer.setOpen('hood', false);
      viewer.running.goOut();
      return () => viewer.running.lookInside(viewer);
    },
  },
  {
    id: 'workshop',
    name: 'In the workshop',
    es: 'en el taller',
    show: (viewer) => {
      viewer.scene.openUp(null);
      viewer.running.comeBack();
      viewer.camera.reset();
    },
  },
  {
    id: 'bay',
    name: 'Engine bay',
    es: 'vano motor',
    show: (viewer) => {
      viewer.scene.openUp(null);
      viewer.lookFrom(place('engine'));
    },
  },
  {
    id: 'engine',
    name: 'Inside the engine',
    es: 'motor por dentro',
    show: (viewer) => {
      viewer.scene.openUp(ENGINE);
      around(viewer, ({ group }) => group === 'engine', isNarrow() ? 1.2 : 1.5, { azimuth: 62, polar: 74 });
      return viewer.running.showGas();
    },
  },
  {
    id: 'gearbox',
    name: 'Gearbox',
    es: 'caja',
    show: (viewer) => {
      viewer.scene.openUp(GEARBOX);
      around(viewer, ({ like }) => /^(input-shaft|gearbox-case|main-shaft|clutch-disc)$/.test(like), 1, { azimuth: 72, polar: 74 });
    },
  },
  {
    id: 'dashboard',
    name: 'Dashboard',
    es: 'tablero',
    show: (viewer) => {
      viewer.scene.openUp(null);
      viewer.lookFrom(INSTRUMENTS);
    },
  },
]);

/** The systems of the car while they work. */
export const SYSTEM_VIEWS: RunView[] = localised<RunView>(
  SYSTEMS.map(({ id, name, es, kinds, show }) => ({
    id,
    name,
    es,
    show: (viewer) => {
      show(viewer);
      return viewer.running.showFlows(kinds);
    },
  })),
);

function around(viewer: CarViewer, which: (part: CarPart) => boolean, share: number, { azimuth, polar }: { azimuth: number; polar: number }) {
  const parts = viewer.scene.parts.filter(which);
  viewer.camera.showBall(...viewer.ballAround(parts), share, { azimuth: (azimuth * Math.PI) / 180, polar: (polar * Math.PI) / 180 });
}
