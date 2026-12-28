// Places to look at the car from.

import { localised, type Named } from '../../lang';

export interface Place {
  /** Degrees: 0 is from the front, 90 from the driver's side. */
  azimuth: number;
  /** Degrees from straight above. */
  polar: number;
  /** A ball around what it is about, in metres, if that isn't the whole car. The eye is no farther than `farthest` from its middle. */
  at?: { center: [number, number, number]; radius: number; farthest?: number };
  /** What has to be open to see it. */
  open?: string;
}

export interface View extends Named, Place {
  /** In an address: ?look=engine. */
  id: string;
}

export const VIEWS: View[] = localised<View>([
  { id: 'engine', name: 'Engine bay', es: 'vano motor', azimuth: 14, polar: 40, at: { center: [0, 0.72, 1.3], radius: 0.7 }, open: 'hood' },
  { id: 'dashboard', name: 'Dashboard', es: 'tablero', azimuth: 182, polar: 68, at: { center: [0.14, 0.76, 0.5], radius: 0.3, farthest: 0.95 } },
  { id: 'cabin', name: 'Cabin', es: 'interior', azimuth: 112, polar: 64, at: { center: [0.15, 0.72, -0.1], radius: 0.62 }, open: 'driver-door' },
  { id: 'boot', name: 'Boot', es: 'baúl', azimuth: 180, polar: 52, at: { center: [0, 0.6, -1.7], radius: 0.7 }, open: 'boot' },
  { id: 'under-engine', name: 'Under the engine', es: 'debajo del motor', azimuth: 14, polar: 152, at: { center: [0, 0.3, 1.2], radius: 0.75 } },
  { id: 'under-axle', name: 'Under the rear axle', es: 'debajo del diferencial', azimuth: 166, polar: 148, at: { center: [0, 0.35, -1.25], radius: 0.8 } },
  { id: 'front', name: 'Front', es: 'frente', azimuth: 0, polar: 82 },
  { id: 'rear', name: 'Rear', es: 'cola', azimuth: 180, polar: 80 },
  { id: 'left', name: "Driver's side", es: 'lado del conductor', azimuth: 90, polar: 84 },
  { id: 'right', name: "Passenger's side", es: 'lado del acompañante', azimuth: -90, polar: 84 },
  { id: 'above', name: 'From above', es: 'desde arriba', azimuth: 90, polar: 3 },
  { id: 'below', name: 'From below', es: 'desde abajo', azimuth: 90, polar: 177 },
]);
