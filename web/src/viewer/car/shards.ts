// One draw for the fragments, whether airborne, left beside the road or lying on the dash.
// Sizes, scatter, restitution and drag are estimates. Time is the simulation's, including in slow motion.

import { BufferAttribute, Color, type Data3DTexture, DoubleSide, InstancedBufferAttribute, InstancedBufferGeometry, Matrix4, Mesh, ShaderMaterial, Vector3 } from 'three';
import type { Ground, Road } from '../../sim/car';
import { randomSource } from '../../sim/scenery';
import type { Sight } from '../../sim/sight';
import { PUSHED } from '../look/folds';
import type { outdoorUniforms } from '../look/outdoors';
import type { Burst, Fragment } from './breakage';

const CAPACITY = 896;
// Number of pieces, half length, half width and thickness, in metres.
const sizes: Record<Fragment, [number, number, number, number]> = {
  screen: [204, .008, .006, .004], window: [86, .007, .005, .004], lamp: [32, .026, .013, .005],
  grille: [19, .061, .013, .008], cap: [1, .103, .103, .032], mirror: [1, .087, .065, .041],
  trim: [1, .205, .012, .008], paint: [12, .012, .005, .001],
};

interface Piece {
  at: Vector3;
  velocity: Vector3;
  spin: number;
  turn: number;
  tilt: number;
  height: number;
  inside: boolean;
  moving: boolean;
  bounce: number;
  ground: Ground;
  last: Vector3;
}

function attribute() {
  return new InstancedBufferAttribute(new Float32Array(CAPACITY*4), 4);
}

export class Shards {
  private readonly centres = attribute();
  private readonly turns = attribute();
  private readonly size = attribute();
  private readonly tint = attribute();
  private readonly toCar = new Matrix4();
  private readonly pieces = Array.from({ length: CAPACITY }, (): Piece => ({
    at: new Vector3(), velocity: new Vector3(), last: new Vector3(), spin: 0, turn: 0, tilt: 0,
    height: 0, inside: false, moving: false, bounce: 0, ground: { height: 0, nx: 0, ny: 1, nz: 0, surface: 'asphalt' },
  }));
  private readonly showers: { burst: Burst; pose: Matrix4; speed: number; left: number }[] = [];
  private readonly origin = new Vector3();
  private readonly foot = new Vector3();
  private readonly ground: Ground = { height: 0, nx: 0, ny: 1, nz: 0, surface: 'asphalt' };
  private readonly color = new Color();
  private random = randomSource(1974);
  private next = 0;
  private time = 0;
  readonly mesh: Mesh<InstancedBufferGeometry, ShaderMaterial>;

  constructor({ sunWay, sunLight }: Pick<ReturnType<typeof outdoorUniforms>, 'sunWay' | 'sunLight'>, bend: { value: Data3DTexture }) {
    // A shallow crown with a turned edge for the caps. Other pieces reuse the same fan.
    const geometry = new InstancedBufferGeometry();
    const corners = [0,1,0], indices: number[] = [];
    for (let i = 0; i < 12; i++) {
      const angle = 2*Math.PI*i/12;
      const x = Math.cos(angle), z = Math.sin(angle);
      corners.push(x*.87,.65,z*.87, x,0,z);
      const one = 1+2*i, two = 1+2*((i+1)%12);
      indices.push(0,one,two, one,one+1,two, two,one+1,two+1);
    }
    geometry.setIndex(indices);
    geometry.setAttribute('position', new BufferAttribute(new Float32Array(corners), 3));
    geometry.setAttribute('centre', this.centres);
    geometry.setAttribute('turn', this.turns);
    geometry.setAttribute('size', this.size);
    geometry.setAttribute('tint', this.tint);
    geometry.instanceCount = 0;
    this.mesh = new Mesh(geometry, new ShaderMaterial({
      side: DoubleSide,
      uniforms: { bend, toCar: { value: this.toCar }, sunWay, sunLight },
      vertexShader: /* glsl */ `
        ${PUSHED}
        attribute vec4 centre, turn, size, tint;
        uniform mat4 toCar;
        varying vec3 point, colour;
        varying float gloss;
        void main() {
          vec3 shape = position;
          float seed = float(gl_InstanceID) * 2.39996;
          if (size.w > 0.) {
            // Cut a polygon from the disk. A mirror has a rectangular back and a bright centre.
            vec2 edge = shape.xz;
            if (size.w == 1.) {
              float length_ = .74+.24*sin(dot(floor(edge*2.),vec2(11.,17.))+seed);
              edge *= length_;
            } else edge = clamp(1.37*edge,-1.,1.);
            shape.xz = edge;
          }
          vec3 local = shape*size.xyz;
          local.yz = mat2(cos(turn.x),sin(turn.x),-sin(turn.x),cos(turn.x))*local.yz;
          local.xz = mat2(cos(turn.y),sin(turn.y),-sin(turn.y),cos(turn.y))*local.xz;
          local.y -= dot(local.xz,turn.zw);
          point = centre.xyz + local;
          if (centre.w < .5) point = (toCar*vec4(point,1.)).xyz;
          else point += pushed(centre.xyz).xyz;
          colour = tint.rgb * (.91 + .09*cos(seed));
          if (size.w == 2. && shape.y > .5) colour = vec3(.54,.62,.66);
          gloss = tint.a;
          gl_Position = projectionMatrix*viewMatrix*vec4(point,1.);
        }`,
      fragmentShader: /* glsl */ `
        uniform vec3 sunWay, sunLight;
        varying vec3 point, colour;
        varying float gloss;
        void main() {
          vec3 normal = normalize(cross(dFdx(point),dFdy(point)));
          vec3 eye = normalize(cameraPosition-point);
          float gleam = pow(max(0.,dot(normal,normalize(eye+sunWay))),68.);
          vec3 light = vec3(.23,.26,.32) + sunLight*max(0.,dot(normal,sunWay))*.72;
          gl_FragColor = vec4(colour*light + gloss*(gleam*2.4+.19*abs(normal.y)),1.);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`,
    }));
    this.mesh.visible = this.mesh.frustumCulled = false;
  }

  clear() {
    this.mesh.visible = false;
    this.showers.length = 0;
    this.mesh.geometry.instanceCount = this.next = 0;
    this.random = randomSource(1974);
  }

  private scatter({ at, fragment, tint }: Burst, pose: Matrix4, speed: number, road: Road | null, count: number) {
    const [many, length, width, thickness] = sizes[fragment];
    const { random } = this;
    const glass = fragment === 'screen' || fragment === 'window';
    const heavy = many === 1;
    const color = this.color.setHex(tint);
    // Share the first tangent plane of the road within a shower. Refresh it near each landing.
    const foot = this.foot.copy(at).applyMatrix4(pose);
    road?.(foot.x, foot.z, this.ground);
    foot.y = this.ground.height;
    for (let i = 0; i < count; i++) {
      const slot = this.next++ % CAPACITY;
      const piece = this.pieces[slot];
      const size = heavy ? 1 : .37 + random()**2;
      this.size.setXYZW(slot, length*size, thickness, width*size, fragment === 'cap' ? 0 : fragment === 'mirror' ? 2 : 1);
      this.tint.setXYZW(slot, color.r, color.g, color.b, glass || heavy || fragment === 'lamp' ? .85 : .06);
      piece.moving = true;
      piece.spin = (random()-.5)*31;
      piece.turn = random()*6.28;
      piece.tilt = random()*3.14;
      piece.last.copy(foot);
      piece.ground.nx = this.ground.nx;
      piece.ground.ny = this.ground.ny;
      piece.ground.nz = this.ground.nz;
      piece.bounce = 0;
      piece.inside = glass && pose.elements[5] > .54 && random() < .76;
      piece.at.copy(at);
      if (fragment === 'screen') {
        piece.at.x += (random()-.5)*1.19;
        piece.at.z += (random()-.5)*.26;
      } else if (fragment === 'window') piece.at.z += (random()-.5)*.42;
      if (piece.inside) {
        piece.velocity.set(-piece.at.x*random(), random()*.35, fragment === 'screen' ? .37-random()*1.89 : (random()-.5)*.89);
      } else {
        const out = Math.sign(piece.at.x);
        piece.velocity.set((random()-.5)*4.1 + out*(heavy ? 1.6 : .9), random()*3.6-.54, speed*(.08+.32*random()) + (random()-.43)*5.);
        piece.velocity.applyMatrix4(pose).sub(this.origin);
        piece.at.applyMatrix4(pose);
      }
    }
    this.size.needsUpdate = this.tint.needsUpdate = true;
    this.mesh.geometry.instanceCount = Math.min(CAPACITY,this.next);
  }

  follow(bursts: Burst[], pose: Matrix4, road: Road | null, sight: Sight) {
    const time = sight.get('time');
    const elapsed = Math.min(.15,Math.max(0,time-this.time));
    this.time = time;
    if (!this.next && !bursts.length) return;
    // Glass continues to spill out for several frames. Keep the position of the blow even as the car goes on.
    for (const burst of bursts) this.showers.push({ burst, pose: pose.clone(), speed: sight.get('roadSpeed'), left: sizes[burst.fragment][0] });
    bursts.length = 0;
    let remaining = 160;
    while (this.showers.length && remaining > 0) {
      const shower = this.showers[0];
      const count = Math.min(remaining, shower.left);
      this.origin.setFromMatrixPosition(shower.pose);
      this.scatter(shower.burst, shower.pose, shower.speed, road, count);
      remaining -= count;
      shower.left -= count;
      if (!shower.left) this.showers.shift();
    }
    this.mesh.visible = this.next > 0;
    if (!this.mesh.visible) return;
    this.toCar.copy(pose).invert();
    let changed = false;
    const steps = Math.max(1,Math.ceil(elapsed*60));
    for (let i = 0; i < this.mesh.geometry.instanceCount; i++) {
      const piece = this.pieces[i];
      if (!piece.moving) continue;
      for (let j = 0; j < steps && piece.moving; j++) advance(piece, road, elapsed/steps);
      const { at, ground, inside, turn, tilt } = piece;
      this.centres.setXYZW(i, at.x,at.y,at.z,Number(inside));
      this.turns.setXYZW(i, tilt,turn,inside ? 0 : ground.nx/ground.ny,inside ? 0 : ground.nz/ground.ny);
      changed = true;
    }
    if (changed) this.centres.needsUpdate = this.turns.needsUpdate = true;
  }

  dispose() {
    this.mesh.geometry.dispose();
    this.mesh.material.dispose();
    this.mesh.removeFromParent();
  }
}

function advance(piece: Piece, road: Road | null, seconds: number) {
  const { at, velocity, last, ground, inside } = piece;
  velocity.y -= 9.81*seconds;
  at.addScaledVector(velocity,seconds);
  piece.turn += seconds*piece.spin;
  piece.tilt += seconds*piece.spin*.77;
  if (inside) {
    // Approximate the pad and the crowns of the seats from inside/measurements.py.
    if (at.z >= .46) {
      at.z = Math.min(at.z, .63);
      piece.height = (at.x < -.14 ? .964 : .973) - Math.max(0,at.z-.56)*.17;
    } else if (at.z < -.47) piece.height = .535;
    else if (at.z < .25 && at.z > -.19 && Math.abs(at.x) > .12) piece.height = .493 + .26*at.z;
    else piece.height = .23;
  } else {
    // While a chip is close to the ground take short chords along the bank of the road.
    if (at.y-last.y < .28 && Math.abs(at.x-last.x)+Math.abs(at.z-last.z) > .24) {
      road?.(at.x,at.z,ground);
      last.set(at.x,ground.height,at.z);
    }
    piece.height = last.y - ((at.x-last.x)*ground.nx + (at.z-last.z)*ground.nz)/ground.ny;
  }
  if (at.y > piece.height+.003) return;
  at.y = piece.height+.003;
  if (velocity.y >= 0) return;
  piece.bounce++;
  velocity.y *= inside ? -.14 : -.36;
  velocity.x *= .63;
  velocity.z *= .63;
  piece.spin *= .56;
  if (velocity.y < .44 || piece.bounce >= 4) {
    piece.moving = false;
    piece.tilt = 0;
  }
}
