// The systems of the car, to light up everything that belongs to one of them. A part can be in several.

import { localised, type Named } from '../../lang';

export interface System extends Named {
  id: string;
  color: number;
  /** Its parts, by the names of their nodes. */
  nodes: RegExp;
}

export const SYSTEMS: System[] = localised<System>([
  {
    id: 'fuel',
    name: 'Fuel',
    es: 'nafta',
    color: 0xe8b021,
    nodes: /^(fuel-(?!gauge|flap)|carburettor-|throttle-|accelerator-|automatic-choke$)/,
  },
  {
    id: 'air',
    name: 'Air and vacuum',
    es: 'aire y vacío',
    color: 0x7cc4e8,
    nodes: /^(air-filter-|intake-manifold|pcv-|breather-(hose|filter|inlet-hose)$|oil-(separator|filler-cap)$|brake-(vacuum-hose|servo-check-valve)$|distributor-vacuum-)/,
  },
  {
    id: 'ignition',
    name: 'Ignition',
    es: 'encendido',
    color: 0xc86be0,
    nodes: /^(ignition-|distributor-|spark-plug-|coil-lead$|loom-coil$)/,
  },
  {
    id: 'starting',
    name: 'Starting and charging',
    es: 'arranque y carga',
    color: 0xe05a7a,
    nodes: /^(battery(-(?!tray).*)?$|starter-|alternator-|voltage-regulator$|fan-belt$|earth-|ignition-(lock|switch)$|charge-lamp$|voltmeter$|loom-(starter|alternator|regulator|battery-plus)$)/,
  },
  {
    id: 'lights',
    name: 'Lights and horn',
    es: 'luces y bocina',
    color: 0xf5e17a,
    nodes: /^(headlamp-|fog-lamp-|indicator-|tail-lamp-|number-plate-lamp-|interior-lamp-|high-beam-lamp$|horn-|flasher-unit$|hazard-switch$|light-wiper-stalks$|brake-light-switch$|reverse-light-switch$|door-switch-|loom-(headlamp-relay|front|lamps-.*|horns|tail|number-plate|roof-lamps|brake-light|gearbox)$)/,
  },
  {
    id: 'electrics',
    name: 'Everything electrical',
    es: 'electricidad',
    color: 0x9b8cf0,
    nodes: new RegExp(
      '^(loom-|plug-|earth-|added-|fuse-|headlamp-|fog-lamp-|indicator-|tail-lamp-|number-plate-lamp-|interior-lamp-|horn-|battery(?!-tray)|starter-|alternator-|voltage-regulator$|' +
        'ignition-|distributor-|spark-plug-|coil-lead$|flasher-unit$|wiper-(relay|motor$)|washer-pump$|heater-blower-(motor|resistor)$|ac-(fan-motor|condenser-fan|control-.*|clutch-coil|.*pressure-switch)$|' +
        'heated-window-|hazard-switch$|dash-dimmer$|cigar-lighter$|console-socket$|radio(-cassette)?$|door-(speaker|switch)-|light-wiper-stalks$|instrument-(circuit|bulbs|regulator|needles|scales)$|' +
        'fuel-(gauge|sender)$|(temperature|oil-pressure)-gauge$|oil-pressure-(switch|lamp)$|voltmeter$|tachometer$|high-beam-lamp$|charge-lamp$|brake-(warning-lamp|light-switch)$|reverse-light-switch$|aerial(-electric)?$)',
    ),
  },
  {
    id: 'brakes',
    name: 'Brakes',
    es: 'frenos',
    color: 0xe23b2e,
    nodes: /^(brake-|front-brake-|front-caliper-|front-splash-shield-|rear-brake-|rear-wheel-cylinder-|handbrake-|pedal-(bracket|shaft)$)/,
  },
  {
    id: 'cooling',
    name: 'Cooling',
    es: 'refrigeración',
    color: 0x2fa8a0,
    nodes: /^(radiator(-cap|-hose.*)?$|water-pump|fan(-belt|-shroud|-spacer)?$|thermostat|overflow-|heater-(core|pipe-.*|hose-.*)$|choke-hose-|temperature-gauge$|core-plug-)/,
  },
  {
    id: 'oil',
    name: 'Engine oil',
    es: 'aceite',
    color: 0xa8743a,
    nodes: /^(oil-(?!ring)|dipstick|auxiliary-(?!bearing)|distributor-gear$)/,
  },
  {
    id: 'timing',
    name: 'Timing belt and valves',
    es: 'distribución',
    color: 0x5fae57,
    nodes: /^(timing-|belt-guide-|tensioner-|camshaft|crankshaft-sprocket$|auxiliary-shaft-sprocket|cam-follower-|lash-adjuster-|valve-(?!cover))/,
  },
  {
    id: 'crank',
    name: 'Pistons and crankshaft',
    es: 'pistones y cigüeñal',
    color: 0xc9ccd1,
    nodes: /^(piston-|compression-ring-|oil-ring-|connecting-rod-|rod-|crankshaft$|main-(cap|bearing)|flywheel$|cylinder-(block|head)$|head-(gasket|bolts)$)/,
  },
  {
    id: 'belts',
    name: 'Belts and pulleys',
    es: 'correas y poleas',
    color: 0x74c365,
    nodes: /^(.*-belt|.*-pulley|idler-.*|ac-clutch-(pulley|plate)|tensioner-roller|.*shaft-sprocket)$/,
  },
  {
    id: 'exhaust',
    name: 'Exhaust',
    es: 'escape',
    color: 0xb0866a,
    nodes: /^exhaust-/,
  },
  {
    id: 'drive',
    name: 'Clutch, gearbox and axle',
    es: 'transmisión',
    color: 0x4f86d6,
    nodes: new RegExp(
      '^(clutch-|flywheel|ring-gear$|pilot-bearing$|bell-housing$|engine-rear-plate$|gearbox-(?!tunnel|mount-brackets)|input-|main-shaft|gear-(?!lever-cover)|synchro-|baulk-|fifth-cone$|layshaft|reverse-(idler|lever)$|' +
        'selector-|speedometer-(gear|cable)$|propshaft|rear-axle-|pinion|crown-wheel$|differential-|side-gear-|cross-pin$|spider-gear-|half-shaft-|wheel-bearing-)',
    ),
  },
  {
    id: 'steering',
    name: 'Steering',
    es: 'dirección',
    color: 0xd98cc0,
    nodes: /^(steering-|column-cover-|crankshaft-pulley$)/,
  },
  {
    id: 'suspension',
    name: 'Suspension and wheels',
    es: 'suspensión y ruedas',
    color: 0x8fa83c,
    nodes: /^(front-(crossmember|.*-arm-.*|.*ball-joint-.*|strut-rod-.*|spring-.*|shock-.*|bump-stop-.*|stabiliser.*|knuckle-.*|hub.*|inner-bearing-.*|outer-bearing-.*|wheel-studs-.*)$|crossmember-|rear-(lower-arm|upper-arm|spring|shock|bump-rubber|anti-roll)|wheel-(front|rear|nuts|cap)-|tyre-)/,
  },
  {
    id: 'climate',
    name: 'Heating and air conditioning',
    es: 'calefacción y aire',
    color: 0x59c9e6,
    nodes: /^(heater-|ac-|demister-duct-|air-vent-|vent-panel$)/,
  },
  {
    id: 'wipers',
    name: 'Wipers and washer',
    es: 'limpiaparabrisas',
    color: 0x9ad0c2,
    nodes: /^(wiper-|washer-|light-wiper-stalks$|loom-washer-pump$)/,
  },
]);
