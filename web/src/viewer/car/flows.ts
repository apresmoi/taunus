// Each material reads a row per passage. A row has one texel per sample along the pipe.
import {
  CylinderGeometry, BufferAttribute, CatmullRomCurve3, DataTexture, FloatType, Group, Mesh,
  RGBAFormat, TubeGeometry, Vector3, type BufferGeometry,
} from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { mergeGeometries, mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';
import { CAPACITY, DEPTH, PETROL } from '../../sim/petrol';
import { FIRST, type Sight } from '../../sim/sight';
import type { Show } from './running';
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
  repeat?: [number, number];
  versions?: string[];
}
const FIRING = [0, 2, 3, 1];
// Negative passage codes distinguish moving or unusually shaped surfaces from ordinary tube walls.
const SURFACE: Record<string, number> = {
  spark: -1, field: -2, diaphragm: -3, crankpin: -4, valve: -5, drain: -6, barrel: -7, runner: -8, rotor: -9, plunger: -10, spring: -11, float: -12, needle: -13,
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
  if (reservoir) {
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
    const steps = points.length === 2 ? 1 : Math.ceil(Math.max(points.length, length / 0.025) * (phone ? 1.3 : 2.6));
    if (name === 'valve' || name === 'diaphragm' || name === 'filter' || name === 'field' || name === 'float' || name === 'needle' || name === 'plunger') {
      const centre = first.clone().lerp(last, 0.5);
      geometry = new CylinderGeometry(radius, radius, length, phone ? 8 : 24);
      geometry.rotateX(Math.PI / 2).lookAt(last.clone().sub(first)).translate(centre.x, centre.y, centre.z);
    } else {
      geometry = new TubeGeometry(curve, steps, radius, phone ? 5 : 12);
      if (name === 'core') {
        // The radiator tubes are flat, 2 by 32 mm in systems/cooling.py.
        const centre = first.clone().lerp(last, 0.5);
        const along = last.clone().sub(first).normalize();
        const across = new Vector3(1, 0, 0).cross(along);
        const point = new Vector3();
        const position = geometry.attributes.position;
        for (let i = 0; i < position.count; i++) {
          point.fromBufferAttribute(position, i).sub(centre);
          point.addScaledVector(across, point.dot(across) * (0.015 / radius - 1)).add(centre);
          position.setXYZ(i, point.x, point.y, point.z);
        }
        geometry.computeVertexNormals();
      }
    }
  }
  const count = geometry.attributes.position.count;
  const mounted = MOUNTED.test(line.part);
  geometry.setAttribute('mounted', new BufferAttribute(new Float32Array(count).fill(Number(mounted)), 1));
  const attributes = new Float32Array(count * 4);
  for (let i = 0; i < count; i++) {
    const along = geometry.attributes.uv.getX(i);
    attributes[4 * i] = row;
    attributes[4 * i + 1] = along * (samples - 1);
    attributes[4 * i + 2] = length * along;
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
      return { first, count, height: line.path[4] - line.path[1], name: line.name, index: line.index ?? 0, area: Math.PI * line.radius ** 2 };
    });
    const shapes = lines.map((line, row) => shape(line, row, this.rows[row].count, phone));
    this.mesh = new Mesh(mergeGeometries(shapes), material(kind, this.texture));
    for (const geometry of shapes) geometry.dispose();
    this.mesh.name = kind;
    this.mesh.renderOrder = 2;
  }

  follow(sight: Sight) {
    const data = this.data;
    const speed = sight.get('speed');
    const pressure = sight.get('oilPressure');
    const thermostat = sight.get('thermostat');
    const uniforms = this.mesh.material.uniforms;
    uniforms.rocking.value = sight.get('rocking');
    uniforms.time.value = sight.get('time');
    uniforms.film.value = sight.get('film');
    uniforms.rotor.value = sight.get('rotor') * Math.PI / 180;
    uniforms.crank.value = sight.get('crank') * Math.PI / 180;
    uniforms.throttle.value.set(sight.get('barrelPlate', 0), sight.get('barrelPlate', 1), sight.get('chokePlate'));
    for (let row = 0; row < this.rows.length; row++) {
      const { first, count, index, name, area } = this.rows[row];
      let at = row * WIDTH * 4;
      if (first >= 0) {
        for (let i = first; i < first + count; i++) {
          data[at++] = sight.get('gasSpeed', i);
          data[at++] = sight.get('gasTemperature', i);
          data[at++] = this.kind === 'exhaust' ? sight.get('gasPressure', i) / 101325 : sight.get('gasFuel', i);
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
          if (name === 'float' || name === 'needle') extra = sight.get('bowl');
          if (name === 'idle' || name === 'main' || name === 'squirt') {
            mass = sight.get(name === 'idle' ? 'barrelIdle' : name === 'main' ? 'barrelMain' : 'barrelSquirt', index);
            strength = clamp(mass * 50000); // Estimated visible atomisation threshold, kg/s.
          }
          velocity = mass / (area * PETROL);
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
          const split = name === 'heater' ? 0.1 : name === 'jacket' ? 0.5 : thermostat / (name === 'core' ? 48 : 1);
          velocity = speed / 3000000 * split / (name === 'core' ? 0.0014 * 0.030 : area);
          heat = sight.get(name === 'jacket' ? 'head' : 'water');
          extra = sight.get('steam');
          break;
        }
        case 'oil':
          heat = sight.get('oilTemperature');
          strength = name === 'sump' || name === 'pickup' ? 1 : clamp(pressure / 250000);
          // Pump displacement from sim/oil. Estimated split between bearings, cam and drain holes.
          velocity = (12e-6 * speed / 120) * strength / (area * (name === 'bearing' || name === 'drain' ? 5 : 1));
          break;
        case 'current': {
          const amperes = name.startsWith('starter') ? sight.get('starterCurrent')
            : name.startsWith('alternator') || name === 'regulatorWire' ? sight.get('alternatorCurrent')
            : name === 'coilWire' || name === 'columnWire' ? sight.get('primaryCurrent')
            : name === 'earth' || name === 'battery-plusWire' || name === 'bulkheadWire' || name === 'engine-bay-passengerWire' ? sight.get('batteryCurrent') : 10 * sight.get('lamps');
          velocity = amperes / 100; // Visual scale for charge drift, metres per ampere second.
          strength = Math.sqrt(Math.abs(amperes) / 200);
          break;
        }
        case 'ignition': {
          const spark = sight.get('spark', index);
          const voltage = Math.abs(sight.get('secondaryVoltage')) / 15000;
          strength = name === 'field' || name === 'coilWire' ? Math.abs(sight.get('primaryCurrent')) / 4
            : name === 'spark' ? spark : name === 'coil' || FIRING[sight.get('terminal')] === index ? voltage : 0;
          if (name === 'points' || name === 'module') {
            strength = Math.abs(sight.get('primaryCurrent')) / 4;
            if (name === 'points') strength *= sight.get('pointsClosed');
          }
          if (name === 'lead') strength = Math.max(strength, spark);
          if (name === 'coil' || name === 'rotor') {
            const firing = sight.get('spark', 0) + sight.get('spark', 1) + sight.get('spark', 2) + sight.get('spark', 3);
            strength = Math.max(voltage, firing);
          }
          if (name === 'columnWire' || name === 'battery-plusWire' || name === 'bulkheadWire' || name === 'engine-bay-passengerWire') {
            strength = Math.abs(sight.get('primaryCurrent')) / 4;
            velocity = strength;
          }
          velocity = 0;
          break;
        }
      }
      data[at] = velocity;
      data[at + 1] = heat;
      data[at + 2] = strength;
      data[at + 3] = extra;
    }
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

  setShown(kinds: Kind[]) {
    this.shown = kinds;
    for (const bundle of this.active) bundle.mesh.visible = false;
    this.active = kinds.map((kind) => {
      const jets = kind === 'petrol' && kinds.includes('mixture');
      const key = jets ? 'jets' : kind;
      let bundle = this.bundles.get(key);
      if (!bundle) {
        const lines = this.lines.filter((line) => (line.kind === kind || (kind === 'ignition' && ['coilWire', 'battery-plusWire', 'engine-bay-passengerWire', 'bulkheadWire', 'columnWire'].includes(line.name)))
          && (!jets || ['idle', 'main', 'squirt', 'bowl', 'float', 'needle'].includes(line.name))
          && (!line.versions || line.versions.includes(this.version ?? 'own')));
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
    // Running.show attaches to the ground or engine. Keep these mixed meshes in the car frame.
    if (this.group.parent) {
      this.group.matrix.copy(this.group.parent.matrix).invert();
      this.group.matrixWorldNeedsUpdate = true;
    }
    for (let i = 0; i < this.active.length; i++) this.active[i].follow(sight);
  }

  dispose() {
    for (const bundle of this.bundles.values()) bundle.dispose();
    this.bundles.clear();
    this.active = [];
    this.shown = [];
  }
}
