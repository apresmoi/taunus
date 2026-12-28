// Places to look at the car from.

export interface View {
  name: string;
  /** Degrees: 0 is from the front, 90 from the driver's side. */
  azimuth: number;
  /** Degrees from straight above. */
  polar: number;
  /** A ball around what it is about, in metres, if that isn't the whole car. The eye is no farther than `farthest` from its middle. */
  at?: { center: [number, number, number]; radius: number; farthest?: number };
  /** What has to be open to see it. */
  open?: string;
}

export const VIEWS: View[] = [
  { name: 'Front', azimuth: 0, polar: 82 },
  { name: 'Rear', azimuth: 180, polar: 80 },
  { name: "Driver's side", azimuth: 90, polar: 84 },
  { name: "Passenger's side", azimuth: -90, polar: 84 },
  { name: 'From above', azimuth: 90, polar: 3 },
  { name: 'From below', azimuth: 90, polar: 177 },
  { name: 'Under the engine', azimuth: 14, polar: 152, at: { center: [0, 0.3, 1.2], radius: 0.75 } },
  { name: 'Under the rear axle', azimuth: 166, polar: 148, at: { center: [0, 0.35, -1.25], radius: 0.8 } },
  { name: 'Engine', azimuth: 14, polar: 40, at: { center: [0, 0.72, 1.3], radius: 0.7 }, open: 'hood' },
  { name: 'Cabin', azimuth: 112, polar: 64, at: { center: [0.15, 0.72, -0.1], radius: 0.62 }, open: 'driver-door' },
  { name: 'Dashboard', azimuth: 182, polar: 68, at: { center: [0.14, 0.76, 0.5], radius: 0.3, farthest: 0.95 } },
  { name: 'Boot', azimuth: 180, polar: 52, at: { center: [0, 0.6, -1.7], radius: 0.7 }, open: 'boot' },
];
