// One pool shared by every impact. Positions are evaluated from the simulation clock, including in slow motion.
// Splinters, leaves and glass turn over in space until they lie flat. Everything else faces the eye.
// Sizes, speeds, air resistance and the time taken for dust to disperse are visual estimates in SI units.
import {
  DoubleSide, DynamicDrawUsage, InstancedBufferAttribute, InstancedBufferGeometry, Mesh, PlaneGeometry,
  ShaderMaterial, type Texture, type Vector3,
} from 'three';
import { randomSource } from '../../sim/scenery';
import type { Hit } from '../../sim/wreck';
import { sunlight } from './light';

const capacity = 1024;
const dust = 0, chip = 1, leaf = 2, glass = 3, hair = 4, soil = 5;
const shades = [
  [0xbba283, 0xa89075], [0xe1bc83, 0x875434, 0xb7834f], [0x93a34a, 0x70883a, 0x566f30],
  [0xa3cbc4, 0xe3efea, 0x759391], [0x5b3b24, 0xb79069], [0x5d452c, 0x775238, 0x403427],
];

export function debris(grain: Texture) {
  const geometry = new InstancedBufferGeometry();
  const plane = new PlaneGeometry(1, 1);
  geometry.setIndex(plane.index);
  geometry.setAttribute('position', plane.getAttribute('position'));
  function attribute(name: string) {
    const data = new InstancedBufferAttribute(new Float32Array(capacity * 4), 4).setUsage(DynamicDrawUsage);
    geometry.setAttribute(name, data);
    return data;
  }
  const birth = attribute('birth'), motion = attribute('motion'), surface = attribute('surface'), fall = attribute('fall');
  const clock = { value: 0 }, casting = { value: false };
  const material = new ShaderMaterial({
    side: DoubleSide, transparent: true, depthWrite: false, forceSinglePass: true,
    uniforms: { clock, casting, grain: { value: grain }, sun: { value: sunlight } },
    vertexShader, fragmentShader,
  });
  material.allowOverride = false;
  const mesh = new Mesh(geometry, material);
  mesh.name = 'Flying debris';
  mesh.frustumCulled = false;
  mesh.onBeforeRender = (_, scene) => { casting.value = !!scene.overrideMaterial; };
  geometry.instanceCount = 0;
  let next = 0, ends = 0;
  function scatter(hit: Hit, landing?: Vector3) {
    const { name, time, push, at, base } = hit;
    const wood = /^(tree|pole|post|gate)\//.test(name);
    const tree = /^(tree|bush)\//.test(name);
    const animal = name.startsWith('cow/');
    const parked = name.startsWith('car/');
    const impulse = Math.hypot(...push);
    const force = Math.min(1, Math.sqrt(impulse / 1800));
    const broken = hit.how === 'broken';
    const random = randomSource(Math.round((at[0] * 317 + at[2]) * 87 + time * 937));
    const crown = tree && landing;
    const floor = landing && animal ? landing.y - 0.32 : base?.[1] ?? at[1] - 0.45;
    const count = landing ? (tree ? 130 : 68) : Math.ceil((tree ? 118 : parked || animal ? 74 : 39) * (0.45 + 0.55 * force));
    for (let i = 0; i < count; i++) {
      const kind = i % (landing && animal ? 3 : 7) === 0 ? dust : tree && (crown || i % 4) ? leaf :
        parked ? glass : animal && i % 4 ? hair : wood && (i % 3 || broken) ? chip : i % 5 === 0 ? leaf : soil;
      const fromTree = kind === leaf && tree && base;
      const radius = crown ? 1.65 : fromTree ? base[4] * 0.126 : parked ? 0.76 : animal ? 0.55 : 0.14;
      const x = (landing?.x ?? (fromTree ? base[0] : at[0])) + radius * (2 * random() - 1);
      const z = (landing?.z ?? (fromTree ? base[2] : at[2])) + radius * (2 * random() - 1);
      const y = landing ? landing.y + random() * (tree ? 1 : 0.16) : fromTree ? floor + base[4] * (0.46 + random() * 0.41) :
        kind === soil ? floor + 0.05 : parked ? floor + 0.59 + random() * 0.55 : at[1] + random() * 0.2;
      const speed = (0.4 + random()) * (1 + force * 4 + (landing && animal ? 1.8 : 0)) * (kind === dust || fromTree ? 0.48 : 1);
      const forward = speed * 0.84 / (impulse || 1);
      const angle = random() * 2 * Math.PI;
      const color = shades[kind][Math.floor(random() * shades[kind].length)];
      const size = [0.68, 0.173, 0.083, 0.043, 0.056, 0.064][kind] * (0.46 + random());
      birth.setXYZW(next, x, y, z, time + random() * (fromTree ? 0.35 : 0.048));
      motion.setXYZW(next, push[0] * forward + speed * Math.cos(angle), speed * (0.23 + random() * 0.68),
        push[2] * forward + speed * Math.sin(angle), kind);
      surface.setXYZW(next, (color >> 16) / 255, ((color >> 8) & 255) / 255, (color & 255) / 255, size);
      fall.setXYZW(next, floor, random() * 6.28, 0.45 + random(), random());
      next = (next + 1) % capacity;
    }
    geometry.instanceCount = Math.min(capacity, geometry.instanceCount + count);
    for (const channel of [birth, motion, surface, fall]) channel.needsUpdate = true;
    ends = Math.max(ends, time + 9);
  }

  function update(time: number) {
    clock.value = time;
    if (time >= ends) reset();
  }
  function reset() {
    next = ends = geometry.instanceCount = 0;
  }
  function dispose() {
    geometry.dispose();
    material.dispose();
  }
  return { mesh, scatter, update, reset, dispose };
}

const vertexShader = `
uniform float clock;
uniform bool casting;
uniform vec3 sun;
attribute vec4 birth, motion, surface, fall;
varying vec4 shade;
varying vec4 local;
varying vec2 halves;
mat3 about(vec3 axis, float angle) {
  float c = cos(angle), s = sin(angle);
  vec3 a = axis*(1.-c);
  return mat3(a.x*axis+vec3(c,s*axis.z,-s*axis.y), a.y*axis+vec3(-s*axis.z,c,s*axis.x), a.z*axis+vec3(s*axis.y,-s*axis.x,c));
}
// How bright the side of a thin piece is that one sees. Some of the sun shines through a leaf.
float lit(vec3 normal, vec3 seen, float through) {
  float sunward = dot(normal,sun)*sign(dot(normal,seen));
  return .5+(sunward>0. ? .68*sunward : -through*sunward);
}
void main() {
  float age = clock-birth.w;
  float type = motion.w;
  bool mist = type==0.;
  bool foliage = type==2.;
  bool light = foliage || type==4.;
  float life = mist ? 1.85 : type==4. ? 1.45 : 8.;
  if (casting || age<0. || age>life) {
    gl_Position = vec4(2.,2.,2.,1.);
    return;
  }
  float drag = mist ? 2.1 : foliage ? 6.2 : light ? 3.1 : .44;
  float gravity = mist ? .13 : 9.81;
  float travel = (1.-exp(-drag*age))/drag;
  float drop = gravity*(age-travel)/drag;
  vec3 at = birth.xyz + motion.xyz*travel;
  at.y -= drop;
  float above = at.y-fall.x;
  float turns = fall.z*(foliage ? 7.5 : 18.);
  float spin = fall.y+age*turns;
  float after = 0.;
  if (light || mist) {
    at.x += age*.65 + .18*sin(spin*.31)*travel;
    at.z += .11*sin(spin*.63)*travel;
  }
  if (above<0. && !mist) {
    // Solve the ballistic arc for contact once, so a resting fragment cannot slide back towards its source.
    float height = max(.01,birth.y-fall.x);
    float hit = (motion.y + sqrt(motion.y*motion.y + 2.*gravity*height))/gravity;
    for (int i=0;i<3;i++) {
      float path = (1.-exp(-drag*hit))/drag;
      float over = height+motion.y*path-gravity*(hit-path)/drag;
      hit += over/max(1.,gravity*path-motion.y*exp(-drag*hit));
    }
    after = max(0.,age-hit);
    at.xz = birth.xz + motion.xz*(1.-exp(-drag*hit))/drag;
    if (light) at.x += hit*.65;
    at.y = fall.x + .009 + (light ? 0. : .05*abs(sin(after*21.))*exp(-after*8.));
    spin -= after*turns;
  }
  float scale = surface.w*(mist ? .31+age*1.16 : 1.);
  float ratio = mist ? 1. : type==1. ? .14 : foliage ? .34+.2*fall.w : type==4. ? .08 : .7;
  vec2 xy = position.xy*scale*vec2(1.,ratio);
  local = vec4(position.xy,type,fall.w);
  shade = vec4(surface.rgb,(1.-smoothstep(.47*life,life,age)));
  halves = vec2(1.);
  vec4 centre = modelViewMatrix*vec4(at,1.);
  if (type==1. || foliage || type==3.) {
    vec3 axis = normalize(vec3(sin(fall.y*5.3),.31,cos(fall.y*7.1)));
    mat3 turn = about(axis,spin)*about(vec3(0.,0.,1.),fall.y*3.7);
    float lies = smoothstep(0.,.24,after);
    // On the ground it keeps the way in which it pointed.
    vec2 way = normalize(turn[0].xz+vec2(.001));
    mat3 flat_ = mat3(vec3(way.x,0.,way.y),vec3(way.y,0.,-way.x),vec3(0.,1.,0.));
    vec3 along = mix(turn[0],flat_[0],lies), across = mix(turn[1],flat_[1],lies);
    vec3 normal = normalize(mix(turn[2]*sign(turn[2].y+.001),flat_[2],lies));
    vec3 seen = cameraPosition-at;
    // The halves of a leaf rise from its rib like an open book.
    float fold = foliage ? .42 : 0.;
    halves = vec2(lit(normalize(normal+fold*across),seen,foliage ? .5 : .1),lit(normalize(normal-fold*across),seen,foliage ? .5 : .1));
    if (type==3.) shade.rgb += 1.4*pow(max(0.,dot(normalize(sun+normalize(seen)),normal*sign(dot(normal,seen)))),90.);
    gl_Position = projectionMatrix*modelViewMatrix*vec4(at+along*xy.x+across*xy.y,1.);
  } else {
    if (!mist) xy.y *= .43+.57*abs(sin(spin));
    xy = mat2(cos(spin),sin(spin),-sin(spin),cos(spin))*xy;
    gl_Position = projectionMatrix*(centre+vec4(xy,0.,0.));
    if (mist) shade.a *= .24*fall.z;
    else shade.rgb *= .61+.4*abs(sin(spin*1.2));
  }
  // Nothing sticks to the lens.
  if (!mist) shade.a *= smoothstep(.45,1.2,-centre.z);
}`;

const fragmentShader = `
uniform sampler2D grain;
varying vec4 shade;
varying vec4 local;
varying vec2 halves;
void main() {
  vec2 p = local.xy;
  vec3 color = shade.rgb;
  float alpha = shade.a;
  if (local.z==0.) {
    float grainAt = texture2D(grain,p*.028).g*.6+texture2D(grain,p*.082).b*.4;
    alpha *= (1.-smoothstep(.07,.5,length(p)))*(.27+grainAt);
  } else if (local.z==2.) {
    // Rounded at the stalk and pointed at the tip
    float t = clamp(p.x+.5,0.,1.);
    float inside = 1.31*pow(t,.62)*pow(1.-t,.95)-abs(p.y);
    float soft = max(.012,fwidth(p.y));
    alpha *= smoothstep(-.5*soft,soft,inside);
    if (alpha<.02) discard;
    float vein = abs(fract((t-abs(p.y)*.75)*7.)-.5);
    color *= p.y>0. ? halves.x : halves.y;
    color *= (.92+.16*smoothstep(.02,.16,vein))*(1.+.34*(1.-smoothstep(.008,.03+soft,abs(p.y))));
    color *= .86+.3*texture2D(grain,p*.011+local.w).r;
  } else {
    if (abs(p.y)+abs(p.x)*(.61-.28*sign(p.y))>.51) discard;
    if (local.z==1.) color *= .72+.5*texture2D(grain,vec2(p.x*.012,p.y*.05)+local.w).r;
    color *= halves.x;
  }
  gl_FragColor = vec4(color,alpha);
}`;
