// Parts that come off the car together, such as an alternator, before they come off each other.

import { localised, type Named } from '../../lang';

export interface Assembly extends Named {
  /** What it moves like when it comes off. */
  main: string;
  /** Its parts, by the names of their nodes. Some names occur in two groups. */
  nodes: RegExp;
  group?: string;
  /** What opens together with this part belongs to it as well. */
  opensLike?: string;
}

const SIDES = [
  ['left', "driver's side", 'lado del conductor'],
  ['right', "passenger's side", 'lado del acompañante'],
] as const;

export const ASSEMBLIES: Assembly[] = localised<Assembly>([
  { name: "Driver's door", es: 'puerta del conductor', main: 'driver-door', nodes: /^driver-door/, opensLike: 'driver-door' },
  { name: "Passenger's door", es: 'puerta del acompañante', main: 'passenger-door', nodes: /^passenger-door/, opensLike: 'passenger-door' },
  { name: 'Hood', es: 'capot', main: 'hood', nodes: /^hood(-catch)?$/ },
  { name: 'Boot lid', es: 'tapa de baúl', main: 'boot-lid', nodes: /^(boot-lid|boot-badges|rear-plate)$/ },
  ...SIDES.flatMap(([side, where, lado]) => [
    { name: `Front wheel, ${where}`, es: `rueda delantera, ${lado}`, main: `wheel-front-${side}`, nodes: new RegExp(`^(wheel|tyre|wheel-nuts)-front-${side}$`) },
    { name: `Rear wheel, ${where}`, es: `rueda trasera, ${lado}`, main: `wheel-rear-${side}`, nodes: new RegExp(`^(wheel|tyre|wheel-nuts)-rear-${side}$`) },
    { name: `Front brake caliper, ${where}`, es: `cáliper delantero, ${lado}`, main: `front-brake-caliper-${side}`, nodes: new RegExp(`^front-(brake-caliper|caliper-pistons|brake-pads)-${side}$`) },
    { name: `Front hub and disc, ${where}`, es: `maza y disco delanteros, ${lado}`, main: `front-hub-${side}`, nodes: new RegExp(`^front-(hub|hub-nut|wheel-studs|brake-disc|inner-bearing|outer-bearing)-${side}$`) },
    { name: `Front seat, ${where}`, es: `asiento delantero, ${lado}`, main: `front-seat-cushion-${side}`, nodes: new RegExp(`^front-(headrest|seat-.*)-${side}$`) },
  ]),
  { name: 'Air filter', es: 'filtro de aire', main: 'air-filter-housing', nodes: /^air-filter-/ },
  { name: 'Carburettor', es: 'carburador', main: 'carburettor-body', nodes: /^(carburettor-(?!base-gasket)|throttle-(valves|linkage)$|automatic-choke$)/ },
  { name: 'Distributor', es: 'distribuidor', main: 'distributor-housing', nodes: /^distributor-(?!clamp|vacuum-hose)/ },
  { name: 'Alternator', es: 'alternador', main: 'alternator-housing', nodes: /^alternator-(?!bracket|strap)/ },
  { name: 'Starter', es: 'burro de arranque', main: 'starter-motor', nodes: /^starter-/ },
  { name: 'A/C compressor', es: 'compresor de aire acondicionado', main: 'ac-compressor', nodes: /^ac-(compressor|pressure-switch|clutch-.*)$/, group: 'accessories' },
  { name: 'Water pump', es: 'bomba de agua', main: 'water-pump', nodes: /^water-pump(-shaft|-pulley)?$/ },
  { name: 'Steering pump', es: 'bomba de dirección hidráulica', main: 'steering-pump', nodes: /^steering-pump(-reservoir|-pulley)?$/ },
  { name: 'Fan', es: 'ventilador', main: 'fan', nodes: /^fan(-spacer)?$/ },
  { name: 'Radiator', es: 'radiador', main: 'radiator', nodes: /^radiator(-cap)?$/ },
  { name: 'Brake booster', es: 'servofreno', main: 'brake-servo', nodes: /^brake-servo(-check-valve)?$/ },
  { name: 'Brake master cylinder', es: 'bomba de freno', main: 'brake-master-cylinder', nodes: /^brake-(master-cylinder|reservoir-.*)$/ },
  { name: 'Heater', es: 'calefactor', main: 'heater-case', nodes: /^heater-(case|blower-.*|core|distribution-box)$/ },
  { name: 'Wiper motor and links', es: 'mecanismo de limpiaparabrisas', main: 'wiper-motor', nodes: /^wiper-(motor|link|pivot)/ },
  { name: 'Washer tank', es: 'depósito del lavaparabrisas', main: 'washer-tank', nodes: /^washer-(tank|tank-cap|pump)$/ },
  { name: 'Fuel tank', es: 'tanque de nafta', main: 'fuel-tank', nodes: /^fuel-(tank|sender)$/ },
  {
    name: 'Gearbox', es: 'caja de cambios',
    main: 'gearbox-case',
    nodes: /^(gearbox-(case|cover|extension|rear-seal)|input-|main-shaft|gear-(first|second|third|fifth)|synchro-|baulk-|fifth-cone|layshaft|reverse-|selector-|speedometer-gear)/,
  },
  { name: 'Rear axle', es: 'eje trasero, diferencial', main: 'rear-axle-housing', nodes: /^(rear-axle-|pinion|crown-wheel|differential-|side-gear-|cross-pin|spider-gear-|half-shaft-|wheel-bearing-)/ },
  { name: 'Cylinder head', es: 'tapa de cilindros', main: 'cylinder-head', nodes: /^(cylinder-head$|cam-follower-|lash-adjuster-|valve-(keepers|spring|stem|exhaust|intake)|camshaft)/ },
  { name: 'Oil pump', es: 'bomba de aceite', main: 'oil-pump-body', nodes: /^oil-(pump-|pickup)/ },
  ...[1, 2, 3, 4].map((n) => ({
    name: `Piston and rod, cylinder ${n}`,
    es: `pistón y biela, cilindro ${n}`,
    main: `piston-${n}`,
    nodes: new RegExp(`^(piston|piston-pin|compression-ring|compression-ring-second|oil-ring|connecting-rod|rod-bearing-upper|rod-bearing-lower|rod-cap|rod-bolts)-${n}$`),
  })),
  { name: 'Rear seat, lower part', es: 'asiento trasero', main: 'rear-seat-cushion', nodes: /^rear-seat-cushion/ },
  { name: 'Rear seat, backrest', es: 'respaldo trasero', main: 'rear-seat-backrest', nodes: /^rear-seat-backrest/ },
  { name: 'Instrument cluster', es: 'tablero de instrumentos', main: 'instrument-housing', nodes: /^(instrument-|speedometer$|fuel-gauge|temperature-gauge|tachometer|indicator-lamp-|oil-pressure-lamp|high-beam-lamp|charge-lamp)/, group: 'inside' },
  { name: 'A/C unit in the cabin', es: 'equipo de aire del interior', main: 'ac-housing-lower', nodes: /^ac-/, group: 'inside' },
  { name: 'Spare wheel', es: 'rueda de auxilio', main: 'spare-wheel', nodes: /^spare-(tyre|wheel)$/ },
]);
