// Parts that come off the car together, such as an alternator, before they come off each other.

export interface Assembly {
  name: string;
  /** What it moves like when it comes off. */
  main: string;
  /** Its parts, by the names of their nodes. Some names occur in two groups. */
  nodes: RegExp;
  group?: string;
  /** What opens together with this part belongs to it as well. */
  opensLike?: string;
}

const SIDES = [
  ['left', "driver's side"],
  ['right', "passenger's side"],
] as const;

export const ASSEMBLIES: Assembly[] = [
  { name: "Driver's door", main: 'driver-door', nodes: /^driver-door/, opensLike: 'driver-door' },
  { name: "Passenger's door", main: 'passenger-door', nodes: /^passenger-door/, opensLike: 'passenger-door' },
  { name: 'Hood', main: 'hood', nodes: /^hood(-catch)?$/ },
  { name: 'Boot lid', main: 'boot-lid', nodes: /^(boot-lid|boot-badges|rear-plate)$/ },
  ...SIDES.flatMap(([side, where]) => [
    { name: `Front wheel, ${where}`, main: `wheel-front-${side}`, nodes: new RegExp(`^(wheel|tyre|wheel-nuts)-front-${side}$`) },
    { name: `Rear wheel, ${where}`, main: `wheel-rear-${side}`, nodes: new RegExp(`^(wheel|tyre|wheel-nuts)-rear-${side}$`) },
    { name: `Front brake caliper, ${where}`, main: `front-brake-caliper-${side}`, nodes: new RegExp(`^front-(brake-caliper|caliper-pistons|brake-pads)-${side}$`) },
    { name: `Front hub and disc, ${where}`, main: `front-hub-${side}`, nodes: new RegExp(`^front-(hub|hub-nut|wheel-studs|brake-disc|inner-bearing|outer-bearing)-${side}$`) },
    { name: `Front seat, ${where}`, main: `front-seat-cushion-${side}`, nodes: new RegExp(`^front-(headrest|seat-.*)-${side}$`) },
  ]),
  { name: 'Air filter', main: 'air-filter-housing', nodes: /^air-filter-/ },
  { name: 'Carburettor', main: 'carburettor-body', nodes: /^(carburettor-(?!base-gasket)|throttle-(valves|linkage)$|automatic-choke$)/ },
  { name: 'Distributor', main: 'distributor-housing', nodes: /^distributor-(?!clamp|vacuum-hose)/ },
  { name: 'Alternator', main: 'alternator-housing', nodes: /^alternator-(?!bracket|strap)/ },
  { name: 'Starter', main: 'starter-motor', nodes: /^starter-/ },
  { name: 'A/C compressor', main: 'ac-compressor', nodes: /^ac-(compressor|pressure-switch|clutch-.*)$/, group: 'accessories' },
  { name: 'Water pump', main: 'water-pump', nodes: /^water-pump(-shaft|-pulley)?$/ },
  { name: 'Steering pump', main: 'steering-pump', nodes: /^steering-pump(-reservoir|-pulley)?$/ },
  { name: 'Fan', main: 'fan', nodes: /^fan(-spacer)?$/ },
  { name: 'Radiator', main: 'radiator', nodes: /^radiator(-cap)?$/ },
  { name: 'Brake booster', main: 'brake-servo', nodes: /^brake-servo(-check-valve)?$/ },
  { name: 'Brake master cylinder', main: 'brake-master-cylinder', nodes: /^brake-(master-cylinder|reservoir-.*)$/ },
  { name: 'Heater', main: 'heater-case', nodes: /^heater-(case|blower-.*|core|distribution-box)$/ },
  { name: 'Wiper motor and links', main: 'wiper-motor', nodes: /^wiper-(motor|link|pivot)/ },
  { name: 'Washer tank', main: 'washer-tank', nodes: /^washer-(tank|tank-cap|pump)$/ },
  { name: 'Fuel tank', main: 'fuel-tank', nodes: /^fuel-(tank|sender)$/ },
  {
    name: 'Gearbox',
    main: 'gearbox-case',
    nodes: /^(gearbox-(case|cover|extension|rear-seal)|input-|main-shaft|gear-(first|second|third|fifth)|synchro-|baulk-|fifth-cone|layshaft|reverse-|selector-|speedometer-gear)/,
  },
  { name: 'Rear axle', main: 'rear-axle-housing', nodes: /^(rear-axle-|pinion|crown-wheel|differential-|side-gear-|cross-pin|spider-gear-|half-shaft-|wheel-bearing-)/ },
  { name: 'Cylinder head', main: 'cylinder-head', nodes: /^(cylinder-head$|cam-follower-|lash-adjuster-|valve-(keepers|spring|stem|exhaust|intake)|camshaft)/ },
  { name: 'Oil pump', main: 'oil-pump-body', nodes: /^oil-(pump-|pickup)/ },
  ...[1, 2, 3, 4].map((n) => ({
    name: `Piston and rod, cylinder ${n}`,
    main: `piston-${n}`,
    nodes: new RegExp(`^(piston|piston-pin|compression-ring|compression-ring-second|oil-ring|connecting-rod|rod-bearing-upper|rod-bearing-lower|rod-cap|rod-bolts)-${n}$`),
  })),
  { name: 'Rear seat, lower part', main: 'rear-seat-cushion', nodes: /^rear-seat-cushion/ },
  { name: 'Rear seat, backrest', main: 'rear-seat-backrest', nodes: /^rear-seat-backrest/ },
  { name: 'Instrument cluster', main: 'instrument-housing', nodes: /^(instrument-|speedometer$|fuel-gauge|temperature-gauge|tachometer|indicator-lamp-|oil-pressure-lamp|high-beam-lamp|charge-lamp)/, group: 'inside' },
  { name: 'A/C unit in the cabin', main: 'ac-housing-lower', nodes: /^ac-/, group: 'inside' },
  { name: 'Spare wheel', main: 'spare-wheel', nodes: /^spare-(tyre|wheel)$/ },
];
