// Each material reads a row per passage. A row has one texel per sample along the pipe.
import {
  BoxGeometry, CylinderGeometry, SphereGeometry, BufferAttribute, CatmullRomCurve3, DataTexture, FloatType, Group, Mesh,
  RGBAFormat, TubeGeometry, Vector3, type BufferGeometry,
} from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { mergeGeometries, mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';
import { CAPACITY, DEPTH, PETROL } from '../../sim/petrol';
import { FIRST, type Sight } from '../../sim/sight';
import type { Faults } from '../../sim/types';
import type { Show } from './running';
import { jacket, vessel } from './flow/cavities';
import { material } from './flow/material';

export type Kind = 'petrol' | 'mixture' | 'exhaust' | 'ignition' | 'water' | 'oil' | 'current';
// As in Works, the leads and pump move with the engine. Hoses to the body stay on the car.
const MOUNTED = /^(engine\/|accessories\/(?!battery|ignition-coil|ignition-module|coil-lead|breaker-coil-wire)|systems\/(thermostat|exhaust-front-(pipe|collector)|choke-hose-))/;
interface Passage {
  part: string;
  kind: Kind;
  name: string;
  radius: number;
  index?: number;
  path: number[];
  rings?: number[][];
  repeat?: [number, number];
  versions?: string[];
}
const FIRING = [0, 2, 3, 1];
// Negative passage codes distinguish moving or unusually shaped surfaces from ordinary tube walls.
const SURFACE: Record<string, number> = {
  spark: -1, field: -2, diaphragm: -3, crankpin: -4, valve: -5, drain: -6, barrel: -7, runner: -8, rotor: -9, plunger: -10, spring: -11, float: -12, needle: -13,
  check: -14, spray: -15, corona: -16, frontBox: -17, rearBox: -17, liners: -18, coil: -19, lead: -20, points: -21,
  contact: -22, condenser: -23, chamber: -24, drop: -25, flux: -26,
};
const WIDTH = 9; // Longest line in sim/sight.
const clamp = (value: number) => Math.max(0, Math.min(1, value));

function stations({ name, index = 0 }: Passage): [number, number] {
  switch (name) {
    case 'snorkel': return [FIRST.snorkel, 2];
    case 'runner': return [FIRST.runners + 3 * index, 3];
    case 'port': return [FIRST.primaries + 6 * index, 6];
    case 'pair14': return [FIRST.primaries + 4, 2];
    case 'pair23': return [FIRST.primaries + 10, 2];
    case 'outlet': return [FIRST.primaries + 5, 1];
    case 'front': return [FIRST.front, 6];
    case 'frontBox': return [FIRST.middle, 1];
    case 'middle': return [FIRST.middle, 5];
    case 'arch': return [FIRST.middle + 4, 5];
    case 'rearBox': return [FIRST.tail, 1];
    case 'tail': return [FIRST.tail, 3];
    default: return [-1, 1];
  }
}

function shape(line: Passage, row: number, samples: number, phone: boolean) {
  const { path, name, radius } = line;
  const points = [];
  for (let i = 0; i < path.length; i += 3) points.push(new Vector3().fromArray(path, i));
  const first = points[0];
  const last = points.at(-1)!;
  let geometry: BufferGeometry;
  const reservoir = name === 'bowl' || name === 'tank' || name === 'sump';
  let length = 0;
  if (line.rings) {
    geometry = vessel(line.rings);
  } else if (name === 'liners') {
    geometry = jacket(radius, phone);
  } else if (name === 'chamber') {
    const axis = last.clone().sub(first);
    const centre = first.clone().lerp(last, .5);
    length = axis.length();
    geometry = new BoxGeometry(radius * 2, .001, length).rotateY(Math.atan2(axis.x, axis.z)).translate(centre.x, centre.y, centre.z);
  } else if (name === 'drop') {
    geometry = new SphereGeometry(radius, phone ? 5 : 9, phone ? 3 : 6).scale(1, 1.8, 1).translate(last.x, last.y, last.z);
  } else if (name === 'flux') {
    // Estimated return paths of the field in axial planes around the coil.
    const centre = first.clone().lerp(last, .5);
    const angle = (line.index ?? 0) * Math.PI / 3;
    const loop = [];
    for (let i = 0; i < 24; i++) {
      const phase = i * Math.PI / 12;
      const reach = .022 * (1 + Math.sin(phase));
      loop.push(centre.clone().add(new Vector3(.07 * Math.cos(phase), reach * Math.cos(angle), reach * Math.sin(angle))));
    }
    geometry = new TubeGeometry(new CatmullRomCurve3(loop, true), phone ? 16 : 36, radius, phone ? 3 : 5, true);
  } else if (name === 'corona') {
    geometry = new SphereGeometry(radius, phone ? 8 : 16, phone ? 5 : 10).translate(first.x, first.y, first.z);
  } else if (reservoir) {
    const size = last.clone().sub(first);
    const centre = first.clone().lerp(last, 0.5);
    geometry = mergeVertices(new RoundedBoxGeometry(size.x, size.y, size.z, phone ? 1 : 3, size.y * 0.15)).translate(centre.x, centre.y, centre.z);
  } else {
    if (name === 'spring') {
      // Estimated six turns inside the measured pump housing.
      points.length = 0;
      for (let i = 0; i <= 72; i++) {
        const angle = i * Math.PI / 6;
        points.push(first.clone().lerp(last, i / 72).add(new Vector3(0.012 * Math.cos(angle), 0, 0.012 * Math.sin(angle))));
      }
    }
    const curve = new CatmullRomCurve3(points);
    length = curve.getLength();
    const steps = points.length === 2 ? (samples > 1 || name.endsWith('Box') ? 12 : 1) : Math.ceil(Math.max(points.length, length / 0.025) * (phone ? 1.3 : 2.6));
    if (name === 'contact' || name === 'check' || name === 'valve' || name === 'diaphragm' || name === 'filter' || name === 'field' || name === 'float' || name === 'needle' || name === 'plunger') {
      const centre = first.clone().lerp(last, 0.5);
      geometry = new CylinderGeometry(radius, radius, length, phone ? 8 : 24);
      geometry.rotateX(Math.PI / 2).lookAt(last.clone().sub(first)).translate(centre.x, centre.y, centre.z);
    } else {
      geometry = new TubeGeometry(curve, steps, radius, phone ? 5 : 12);
      if (name.endsWith('Box') || name === 'spray') {
        const position = geometry.attributes.position;
        const point = new Vector3();
        const centre = new Vector3();
        for (let i = 0; i < position.count; i++) {
          const along = geometry.attributes.uv.getX(i);
          centre.lerpVectors(first, last, along);
          // Estimated jet cone angle and expansion into the silencer chambers.
          const expansion = name === 'spray' ? .06 + along : 1 + 1.55 * Math.sin(Math.PI * along);
          point.fromBufferAttribute(position, i).sub(centre).multiplyScalar(expansion).add(centre);
          position.setXYZ(i, point.x, point.y, point.z);
        }
        geometry.computeVertexNormals();
      }
      if (name === 'core' || name === 'head') {
        // The radiator tubes are flat, 2 by 32 mm in systems/cooling.py.
        const centre = first.clone().lerp(last, 0.5);
        const along = last.clone().sub(first).normalize();
        // Ford manual p. 113 gives widths of 25 and 26 mm in the head.
        const across = name === 'core' ? new Vector3(1, 0, 0).cross(along) : new Vector3(.99970722, .02008338, -.01349557);
        const half = name === 'core' ? .015 : line.index === 2 ? .013 : .0125;
        const point = new Vector3();
        const position = geometry.attributes.position;
        for (let i = 0; i < position.count; i++) {
          point.fromBufferAttribute(position, i).sub(centre);
          point.addScaledVector(across, point.dot(across) * (half / radius - 1)).add(centre);
          position.setXYZ(i, point.x, point.y, point.z);
        }
        geometry.computeVertexNormals();
      }
    }
  }
  const count = geometry.attributes.position.count;
  const mounted = MOUNTED.test(line.part);
  geometry.setAttribute('mounted', new BufferAttribute(new Float32Array(count).fill(Number(mounted)), 1));
  const floor = new Float32Array(count * 3);
  if (line.rings) {
    // Project each ring down its own wall, including the sloping front of the pan.
    const rings = line.rings;
    for (let i = 0; i < count; i++) {
      const offset = i * 3 % rings[0].length;
      const ring = Math.floor(i * 3 / rings[0].length);
      const below = rings[Math.max(0, ring - 1)];
      for (let axis = 0; axis < 3; axis++) floor[3 * i + axis] = below[offset + axis];
    }
  }
  geometry.setAttribute('below', new BufferAttribute(floor, 3));
  const attributes = new Float32Array(count * 4);
  for (let i = 0; i < count; i++) {
    const along = geometry.attributes.uv.getX(i);
    attributes[4 * i] = row;
    attributes[4 * i + 1] = along * (samples - 1);
    attributes[4 * i + 2] = name === 'chamber' ? (geometry.attributes.position.getZ(i) - first.z) / (last.z - first.z)
      : name === 'drop' ? last.z : name === 'liners' ? geometry.attributes.position.getY(i)
      : name === 'field' ? geometry.attributes.position.getX(i) : length * along;
    attributes[4 * i + 3] = reservoir ? first.y : SURFACE[name] ?? 0;
  }
  geometry.setAttribute('passage', new BufferAttribute(attributes, 4));
  return geometry;
}

class Bundle {
  readonly mesh: Mesh<BufferGeometry, ReturnType<typeof material>>;
  private readonly data: Float32Array;
  private readonly texture: DataTexture;
  private readonly rows;

  constructor(private readonly kind: Kind, lines: Passage[], phone: boolean) {
    this.data = new Float32Array(WIDTH * lines.length * 4);
    this.texture = new DataTexture(this.data, WIDTH, lines.length, RGBAFormat, FloatType);
    this.rows = lines.map((line) => {
      const [first, count] = stations(line);
      // Estimated effective area through the curved jacket and the cast head slots.
      const area = line.name === 'liners' ? .003 : line.name === 'head' ? .05 * line.radius : Math.PI * line.radius ** 2;
      return { first, count, height: line.path[4] - line.path[1], name: line.name, index: line.index ?? 0, area };
    });
    const shapes = lines.map((line, row) => shape(line, row, this.rows[row].count, phone));
    this.mesh = new Mesh(mergeGeometries(shapes), material(kind, this.texture));
    for (const geometry of shapes) geometry.dispose();
    this.mesh.name = kind;
    this.mesh.renderOrder = 2;
  }

  private lastTime = -1;
  private speed = 0;
  private lateral = 0;
  private yaw = 0;
  private diaphragm = 0;
  private readonly flashes = new Float32Array(4);

  follow(sight: Sight, faults: Faults, place: string) {
    const oil = faults.oilLevel ?? 1;
    const data = this.data;
    const speed = sight.get('speed');
    const pressure = sight.get('oilPressure');
    const thermostat = sight.get('thermostat');
    const uniforms = this.mesh.material.uniforms;
    uniforms.throats.value = place === 'throats' || place === 'venturis';
    uniforms.section.value = place === 'sump' || place === 'pump' ? .069 : .006;
    uniforms.rocking.value = sight.get('rocking');
    const time = sight.get('time');
    const elapsed = time - this.lastTime;
    const continuous = elapsed > 0 && elapsed < .2 && this.lastTime >= 0;
    uniforms.time.value = time;
    uniforms.revs.value = speed;
    if (this.kind === 'petrol' || this.kind === 'oil') {
      const slope = uniforms.slope.value;
      const forward = sight.get('roadSpeed');
      const left = sight.get('lateral');
      const angle = sight.get('yaw') - this.yaw;
      if (continuous) {
        // Free surface normal follows effective gravity. Estimated damping and tilt limits.
        const response = 1 - Math.exp(-elapsed * 7);
        const across = (left - this.lateral + forward * Math.sin(angle)) / (9.81 * elapsed);
        const along = (forward - this.speed) / (9.81 * elapsed);
        slope.x += response * (Math.max(-.4, Math.min(.4, -across - sight.get('roll'))) - slope.x);
        slope.y += response * (Math.max(-.4, Math.min(.4, -along + sight.get('pitch'))) - slope.y);
      } else if (elapsed !== 0) slope.set(0, 0);
      this.speed = forward;
      this.lateral = left;
      this.yaw = sight.get('yaw');
    }
    if (this.kind === 'ignition') {
      // A short visual persistence in simulation time keeps a sampled arc visible.
      for (let i = 0; i < 4; i++) {
        const previous = continuous || elapsed === 0 ? this.flashes[i] * Math.exp(-elapsed / .012) : 0;
        this.flashes[i] = Math.max(previous, sight.get('spark', i));
      }
    }
    this.lastTime = time;
    uniforms.film.value = sight.get('film');
    uniforms.rotor.value = sight.get('rotor') * Math.PI / 180;
    uniforms.crank.value = sight.get('crank') * Math.PI / 180;
    uniforms.throttle.value.set(sight.get('barrelPlate', 0), sight.get('barrelPlate', 1), sight.get('chokePlate'));
    for (let row = 0; row < this.rows.length; row++) {
      const { first, count, index, name, area } = this.rows[row];
      let at = row * WIDTH * 4;
      if (this.kind === 'oil' && (place === 'pump' || place === 'sump') &&
          name !== 'pump' && name !== 'pickup' && !(place === 'sump' && name === 'sump')) {
        data[at + 2] = -1;
        continue;
      }
      if (name === 'chamber') {
        data[at + 2] = Number(place === (index ? 'second' : 'first'));
        continue;
      }
      if (first >= 0) {
        for (let i = first; i < first + count; i++) {
          data[at++] = sight.get('gasSpeed', i);
          data[at++] = sight.get('gasTemperature', i);
          const gasPressure = name === 'frontBox' ? sight.get('frontSilencer') : name === 'rearBox' ? sight.get('rearSilencer') : sight.get('gasPressure', i);
          data[at++] = this.kind === 'exhaust' ? gasPressure / 101325 : sight.get('gasFuel', i);
          data[at++] = sight.get('gasFlame', i);
        }
        continue;
      }
      let velocity = 0, heat = 0, strength = 1, extra = 0;
      switch (this.kind) {
        case 'petrol': {
          let mass = sight.get(name === 'return' || name === 'back' ? 'returned' : 'pumpFlow');
          if (name === 'tank') strength = clamp(sight.get('tank') / CAPACITY);
          if (name === 'bowl') strength = clamp((DEPTH - sight.get('bowl')) / this.rows[row].height);
          if (name === 'diaphragm' || name === 'plunger' || name === 'spring') extra = sight.get('pump');
          if (name === 'check') {
            const intake = continuous ? (sight.get('pump') - this.diaphragm) / elapsed : 0;
            extra = index ? clamp(mass * 400) : clamp(intake * .2);
          }
          if (name === 'spray') {
            mass = sight.get('barrelPetrol', index);
            strength = clamp(mass * 12000);
            velocity = sight.get('barrelAir', index) / (1.2 * area);
            break;
          }
          if (name === 'float' || name === 'needle') extra = sight.get('bowl') + (name === 'needle' ? faults.floatHigh ?? 0 : 0);
          if (name === 'idle' || name === 'main' || name === 'squirt') {
            mass = sight.get(name === 'idle' ? 'barrelIdle' : name === 'main' ? 'barrelMain' : 'barrelSquirt', index);
            strength = clamp(mass * 50000); // Estimated visible atomisation threshold, kg/s.
          }
          velocity = name === 'tank' || name === 'bowl' ? 0 : mass / (area * PETROL);
          break;
        }
        case 'mixture':
          velocity = sight.get('barrelAir', index) / (1.2 * area); // Estimated ambient air density.
          strength = sight.get('barrelPetrol', index) / Math.max(1e-7, Math.abs(sight.get('barrelAir', index)));
          extra = sight.get('manifoldFlame');
          break;
        case 'water': {
          // Estimated 60 litres/min at 3000 rpm, split across the core and bypass.
          if (name === 'valve') strength = thermostat;
          const inside = name === 'head' || name === 'deck' || name === 'riser' || name === 'outletNeck';
          const split = name === 'heater' ? .1 : name === 'deck' ? 1 / 16 : name === 'riser' ? .1
            : name === 'head' ? (index === 2 ? .1 : .45) : name === 'jacket' || name === 'liners' || inside ? .5
            : thermostat / (name === 'core' ? 48 : 1);
          velocity = speed / 3000000 * split / (name === 'core' ? 0.0014 * 0.030 : area);
          heat = sight.get('water');
          if (inside) heat += .35 * (sight.get('head') - heat);
          if (name === 'core' || name === 'upper' || name === 'header' || name === 'lower') {
            // Estimated cold radiator temperature when circulation stops.
            heat = 293 + (heat - 293) * Math.min(1, thermostat * 6);
          }
          extra = sight.get('steam');
          break;
        }
        case 'oil':
          heat = sight.get('oilTemperature');
          strength = name === 'sump' ? oil : name === 'pickup' ? clamp(oil * 3) : clamp(pressure / 250000);
          // Pump displacement from sim/oil. Estimated split between bearings, cam and drain holes.
          velocity = name === 'sump' ? 0 : (12e-6 * speed / 120) * strength / (area * (name === 'bearing' || name === 'drain' ? 5 : 1));
          break;
        case 'current': {
          const amperes = name.startsWith('starter') ? sight.get('starterCurrent')
            : name.startsWith('alternator') || name === 'regulatorWire' ? sight.get('alternatorCurrent')
            : name === 'coilWire' || name === 'columnWire' ? sight.get('primaryCurrent')
            : name === 'earth' || name === 'battery-plusWire' || name === 'bulkheadWire' || name === 'engine-bay-passengerWire' ? sight.get('batteryCurrent') : 10 * sight.get('lamps');
          // Estimated visual scale for charge drift. Integrate signed current
          // so a change in load doesn't move all the highlights at once.
          velocity = amperes / 100;
          const drift = Math.sign(amperes) * (.055 + .55 * Math.sqrt(Math.abs(amperes) / 200));
          extra = continuous ? (data[at + 3] + drift * elapsed) % 1 : elapsed === 0 ? data[at + 3] : 0;
          strength = Math.sqrt(Math.abs(amperes) / 200);
          break;
        }
        case 'ignition': {
          const spark = this.flashes[index] ?? 0;
          const terminal = Math.round(sight.get('terminal')) & 3;
          const plug = faults.leads ? faults.leads[terminal] - 1 : FIRING[terminal];
          const voltage = Math.abs(sight.get('secondaryVoltage')) / 15000;
          strength = name === 'field' || name === 'flux' || name === 'coilWire' ? Math.abs(sight.get('primaryCurrent')) / 4
            : name === 'spark' || name === 'corona' ? spark : name === 'coil' || plug === index ? voltage : 0;
          if (name === 'points' || name === 'module') {
            strength = Math.abs(sight.get('primaryCurrent')) / 4;
            if (name === 'points') strength *= sight.get('pointsClosed');
          }
          if (name === 'contact') {
            strength = 1;
            extra = 1 - sight.get('pointsClosed');
          }
          if (name === 'condenser') strength = (1 - sight.get('pointsClosed')) * voltage;
          if (name === 'lead') {
            strength = Math.max(strength, spark);
            extra = spark;
          }
          if (name === 'coil' || name === 'rotor') {
            const firing = Math.max(this.flashes[0], this.flashes[1], this.flashes[2], this.flashes[3]);
            strength = Math.max(voltage, firing);
          }
          if (name === 'columnWire' || name === 'battery-plusWire' || name === 'bulkheadWire' || name === 'engine-bay-passengerWire') {
            strength = Math.abs(sight.get('primaryCurrent')) / 4;
            velocity = strength;
          }
          if (name === 'coilWire' || name === 'points' || name === 'module') velocity = strength;
          break;
        }
      }
      data[at] = velocity;
      data[at + 1] = heat;
      data[at + 2] = strength;
      data[at + 3] = extra;
    }
    this.diaphragm = sight.get('pump');
    this.texture.needsUpdate = true;
  }

  dispose() {
    this.texture.dispose();
    this.mesh.geometry.dispose();
    this.mesh.material.dispose();
    this.mesh.removeFromParent();
  }
}

export class Flows implements Show {
  static async load(folder: string, signal: AbortSignal) {
    const response = await fetch(folder + 'models/flows.json', { signal });
    if (!response.ok) throw new Error(response.statusText);
    const systems: Record<Kind, Passage[]> = await response.json();
    const lines = (Object.keys(systems) as Kind[]).flatMap((kind) => systems[kind].map((line) => ({ ...line, kind })));
    return new Flows(lines.flatMap((line) => {
      if (!line.repeat) return line;
      const [count, pitch] = line.repeat;
      return Array.from({ length: count }, (_, index) => ({
        ...line, index, path: line.path.map((value, i) => i % 3 === 0 ? value + index * pitch : value),
      }));
    }));
  }

  readonly group = new Group();
  private version: string | null = null;
  private readonly bundles = new Map<string, Bundle>();
  /** Millimetres, for the water around the cylinders. */
  private bore = 96;
  private faults: Faults = {};
  /** Which of its places one looks at: some are sawn open in another way. */
  private place = '';
  private shown: Kind[] = [];
  private active: Bundle[] = [];

  private constructor(private readonly lines: Passage[]) {
    this.group.matrixAutoUpdate = false;
  }

  setVersion(version: string | null) {
    if (this.version === version) return;
    const shown = this.shown;
    this.dispose();
    this.version = version;
    this.setShown(shown);
  }

  setPlace(place: string) {
    this.place = place;
  }

  /** What is wrong with the car, as far as the readings don't tell. */
  setFaults(faults: Faults) {
    this.faults = faults;
  }

  setBore(bore: number) {
    if (bore === this.bore) return;
    this.bore = bore;
    this.bundles.get('water')?.dispose();
    this.bundles.delete('water');
    this.setShown(this.shown);
  }

  setShown(kinds: Kind[]) {
    this.shown = kinds;
    for (const bundle of this.active) bundle.mesh.visible = false;
    this.active = kinds.flatMap((kind) => {
      const jets = kind === 'petrol' && kinds.includes('mixture');
      const key = jets ? 'jets' : kind;
      let bundle = this.bundles.get(key);
      if (!bundle) {
        const lines = this.lines.filter((line) => (line.kind === kind || (kind === 'ignition' && ['coilWire', 'battery-plusWire', 'engine-bay-passengerWire', 'bulkheadWire', 'columnWire'].includes(line.name)))
          && (!jets || ['idle', 'main', 'squirt', 'bowl', 'float', 'needle'].includes(line.name))
          && (!line.versions || line.versions.includes(this.version ?? 'own')));
        // The fitted version arrives after setShown. A single-barrel car can
        // have no common jet geometry before its version has been selected.
        if (!lines.length) return [];
        for (const line of lines.slice()) {
          // The published cans are solid. Inset an estimated three-chamber
          // interior just inside the sawn edge. Dimensions from systems/measurements
          // and fitted/engine/exhausts, in the planes chosen by systems.ts.
          if (line.name.endsWith('Box')) {
            const rear = line.name === 'rearBox';
            const own = this.version === null;
            const path = rear ? [.572, .325, -1.67, .584, .325, -1.99]
              : own ? [.151, .196, .23, .138, .196, -.095] : [.122, .196, .274, .097, .196, -.179];
            lines.unshift({ ...line, name: 'chamber', radius: rear ? .048 : .065, index: Number(rear), path });
          }
          if (line.name === 'drain' || line.name === 'bearing') {
            lines.push({ ...line, name: 'drop', radius: .0017 });
          }
          if (line.name === 'field') {
            for (let i = 0; i < 6; i++) lines.push({ ...line, name: 'flux', index: i, radius: .00036 });
          }
          if (line.name === 'spark') lines.push({ ...line, name: 'corona', radius: .009 });
          if (line.name === 'main') {
            const [x, y, z] = line.path.slice(-3);
            lines.push({ ...line, name: 'spray', radius: .013, path: [x, y, z, x, y - .07, z] });
          }
          if (line.name === 'jacket' && !line.index) lines.push({ ...line, name: 'liners', radius: this.bore });
        }
        bundle = new Bundle(kind, lines, matchMedia('(pointer: coarse)').matches);
        this.bundles.set(key, bundle);
        this.group.add(bundle.mesh);
      }
      bundle.mesh.visible = true;
      return bundle;
    });
  }

  follow(sight: Sight, _seconds: number) {
    if (!this.active.length) return;
    for (let i = 0; i < this.active.length; i++) this.active[i].follow(sight, this.faults, this.place);
  }

  dispose() {
    for (const bundle of this.bundles.values()) bundle.dispose();
    this.bundles.clear();
    this.active = [];
    this.shown = [];
  }
}
