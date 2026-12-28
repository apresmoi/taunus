// Estimated optical coefficients, eddy scales and colours throughout. Distances in the shader are millimetres
// in the engine frame. A repeatable tile keeps the fine folds attached to the gas even when scrubbing backwards.
import { Data3DTexture, LinearFilter, RedFormat, RepeatWrapping } from 'three';

export function turbulence(phone: boolean) {
  const side = phone ? 32 : 64;
  const values = new Uint8Array(side ** 3);
  let seed = 17;
  const lattice = Float32Array.from(values, () => {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return seed / 4294967296 - 0.5;
  });
  for (let i = 0; i < values.length; i++) {
    let sum = 128;
    for (let width = 8, weight = 170; width >= 1; width /= 2, weight *= 0.64) {
      const mask = side / width - 1;
      const x = (i % side) / width, y = (Math.floor(i / side) % side) / width, z = Math.floor(i / side ** 2) / width;
      const smooth = (part: number) => part * part * (3 - 2 * part);
      const across = smooth(x % 1), up = smooth(y % 1), along = smooth(z % 1);
      for (let corner = 0; corner < 8; corner++) {
        const at = ((x + (corner & 1)) & mask) + side * (((y + ((corner >> 1) & 1)) & mask) + side * ((z + (corner >> 2)) & mask));
        sum += lattice[at] * weight * (corner & 1 ? across : 1 - across) * (corner & 2 ? up : 1 - up) * (corner & 4 ? along : 1 - along);
      }
    }
    values[i] = Math.min(255, Math.max(0, sum));
  }
  const texture = new Data3DTexture(values, side, side, side);
  texture.format = RedFormat;
  texture.wrapS = texture.wrapT = texture.wrapR = RepeatWrapping;
  texture.minFilter = texture.magFilter = LinearFilter;
  texture.needsUpdate = true;
  return texture;
}

export const vertexShader = `
uniform vec4 cut;
uniform float crown;
varying vec3 point, eye;
varying vec4 plane;
void main() {
  point = position;
#ifndef PORT
  point.y = max(crown,point.y);
#endif
  eye = (inverse(modelViewMatrix) * vec4(0.,0.,0.,1.)).xyz;
  plane = vec4(cut.xyz,-cut.w) * modelMatrix * 1000.;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(point,1.);
}`;

export const fragmentShader = `
precision highp sampler3D;
uniform sampler3D eddies;
uniform mat4 modelViewMatrix, projectionMatrix;
uniform vec4 charge, fire, valves, inlet, outlet, runner, primary;
uniform vec2 flow, bendIn, bendOut;
uniform float radius, crown, seconds, phase, tumble, offset;
varying vec3 point, eye;
varying vec4 plane;
const vec3 gap = vec3(-26.76,227.31,-18.5);
float square(float x) { return x*x; }
float cloud(vec3 place) { return texture(eddies,place).r; }
// Two moving views of the same eddy field. The faster the jet, the farther it carries a fold
// in the short time before it is replaced. Reversing the mass flux reverses the motion.
float drift(vec3 place, vec3 velocity) {
  float age = fract(seconds*56.);
  float other = fract(age+.5);
  return mix(cloud(place-velocity*(age-.5)),cloud(place-velocity*(other-.5)),abs(2.*age-1.));
}
vec3 heat(float temperature) {
  return vec3(smoothstep(925.,1630.,temperature), .57*smoothstep(1200.,2250.,temperature),
              .23*smoothstep(1450.,2400.,temperature));
}
float jet(vec3 place, float side, float lift, float width) {
  vec3 local = place - vec3(side*10.,213.795,-side*18.5);
  local.xy = mat2(.991445,.130526*side,-.130526*side,.991445)*local.xy;
  float drop = 13.-local.y;
  float distanceToSheet = length(local.xz)-width-.47*drop;
  return smoothstep(0.,2.,drop)*exp2(-square(distanceToSheet/(1.5+.45*lift+.16*max(0.,drop)))-.052*drop);
}
void main() {
  vec3 way = normalize(point-eye);
  float start = 0., finish = 320.;
  float slope = dot(plane.xyz,way);
  float beyond = dot(plane,vec4(point,1.));
  if(slope < -0.00001) start = max(start,-beyond/slope);
  else if(slope > .00001) finish = min(finish,-beyond/slope);
  else if(beyond>0.) discard;
  vec3 inverseWay = 1./(way+vec3(1.e-7));
#ifdef PORT
  vec3 bound = vec3(117.,28.,51.);
  vec3 centre = vec3(0.,253.,0.);
#else
  vec3 bound = vec3(radius,(229.-crown)*.5,radius);
  vec3 centre = vec3(0.,crown+bound.y,0.);
  float across = max(.000001,dot(way.xz,way.xz));
  float nearAxis = -dot(point.xz,way.xz)/across;
  vec2 closest = point.xz+nearAxis*way.xz;
  float chord = sqrt(max(0.,(radius*radius-dot(closest,closest))/across));
  start = max(start,nearAxis-chord);
  finish = min(finish,nearAxis+chord);
#endif
  vec3 middle = (centre-point)*inverseWay, halfWay = bound*abs(inverseWay);
  vec3 first = middle-halfWay, last = middle+halfWay;
  start = max(start,max(first.x,max(first.y,first.z)));
  finish = min(finish,min(last.x,min(last.y,last.z)));
  if(finish<=start) discard;
  vec3 front = point+start*way;
  vec4 clip = projectionMatrix*modelViewMatrix*vec4(front,1.);
  gl_FragDepth = .5+.5*clip.z/clip.w;
  float stride = (finish-start)/float(STEPS);
  float jitter = fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584))));
  vec3 place = front+way*(stride*jitter);
  vec3 colour = vec3(0.);
  float depth = 0.;
#ifdef PORT
  float entry = -1.;
#endif
#ifndef PORT
  float height = 229.-crown;
  vec3 hot = heat(charge.y);
  vec3 exhaustHeat = heat(outlet.w);
  vec2 rotation = vec2(cos(tumble),sin(tumble));
  float intake = min(1.,abs(valves.z)*44.);
  float exhaust = min(1.,abs(valves.w)*22.);
#endif
  for(int i=0; i<STEPS; ++i,place+=way*stride) {
#ifdef PORT
    float side = place.x>0.?1.:-1.;
    float along = abs(place.x);
    float bend = smoothstep(10.,76.,along);
    vec3 axis = vec3(side*max(12.,along),mix(243.,side>0.?257.:262.,bend),
      mix(-18.5*side,side>0.?offset:38.,bend));
    axis.yz += (side>0.?bendIn:bendOut)*max(0.,along-76.)/36.;
    float distanceToPort = length(place-axis);
    // The vertical throat meets the curved runner just above the seat.
    vec3 throat = place-vec3(side*12.,clamp(place.y,229.,243.),-side*18.5);
    distanceToPort = min(distanceToPort,length(throat));
    float density = 1.-smoothstep(12.,side>0.?17.:15.,distanceToPort);
    if(density<=0.) continue;
    if(entry<0.) entry = float(i)+jitter;
    vec4 gas = mix(side>0.?inlet:outlet,side>0.?runner:primary,smoothstep(25.,112.,along));
    float folds = drift(place*.019,vec3(side>0.?flow.x:flow.y,0.,0.));
    density *= folds*(1.-smoothstep(88.,117.,along));
    float burning = smoothstep(0.,.018,gas.z);
    colour += density*(vec3(.43,.68,.95)*gas.x*.32+heat(gas.w)*.043+vec3(.23,.19,.17)*gas.y*.009+
      burning*mix(vec3(.11,.29,.73),vec3(1.,.29,.05),folds)*.18);
    depth += density*(gas.x*.32+gas.y*.009+burning*.06);
#else
    if(place.y>229.-.132*abs(place.x)) continue;
    // The chamber in the head is narrower than the bore. Measured on engine.glb.
    if(place.y>213.2 && (abs(place.x)>39. || place.z>40. || place.z<-43.3)) continue;
    float wall = smoothstep(0.,7.,radius-length(place.xz));
    float cooling = wall*smoothstep(0.,5.,place.y-crown);
    vec3 material = vec3(place.x,78.*((place.y-crown)/height-.5),place.z);
    material.xy = mat2(rotation.x,rotation.y,-rotation.y,rotation.x)*material.xy;
    material.xz += vec2(-material.z,material.x)*(.22*sin(tumble+material.y*.027));
    vec3 sampleAt = material*.012+vec3(phase,seconds*1.7,0.);
    float folds = cloud(sampleAt);
#ifdef PHONE
    float detail = folds;
#else
    float detail = cloud(sampleAt.zxy*3.7+folds*.29);
#endif
    float ripple = folds-.5+.48*(detail-.5);
    float fresh = intake>0.?jet(place,1.,valves.x,21.)*intake:0.;
    float spent = exhaust>0.?jet(place,-1.,valves.y,18.)*exhaust:0.;
    float streak = 0.;
    if(fresh+spent>.001) streak = drift(vec3(place.xz*.049,place.y*.019),vec3(0.,0.,intake>exhaust?flow.x:-flow.y));
    float eddy = max(0.,.57+2.7*ripple);
    float weight = exp2(-float(i)*stride*.052);
    fresh *= .17+4.*streak*streak;
    spent *= .38+2.*streak;
    float mist = (charge.z*(.32+eddy*.66)+fresh*max(.017,inlet.x)*35.)*charge.x;
    float ash = .004*(charge.w+spent*outlet.y*3.)*(.5+folds);
#ifdef PHONE
    float drops = 0.;
#else
    float drops = fresh>.01 ? smoothstep(.71,.96,cloud(sampleAt*11.+streak*.04))*mist*fresh*6. : 0.;
#endif
    mist *= .7+weight;
    vec3 light = (mix(vec3(.36,.62,.95),vec3(.84,.72,.54),smoothstep(400.,850.,charge.y))*mist+
      vec3(.28,.22,.18)*ash+vec3(drops*2.));
    depth += mist+ash;

    float shell = 0., inside = charge.w;
    if(fire.x>0.) {
      // Stretch the burning parcel with the descending piston while the plug stays fixed.
      float stretch = 1.+fire.y*max(0.,height-17.)*.014;
      float distanceToPlug = length((place-gap)/vec3(1.,stretch,1.));
      float behind = fire.x-distanceToPlug+ripple*min(22.,fire.x*.65);
      float thickness = max(1.3,stride*.51);
      shell = exp2(-square(behind/thickness))*1.55/thickness*(1.-smoothstep(.9,1.,fire.y));
      inside = mix(smoothstep(-2.,2.,behind),1.,smoothstep(.86,1.,fire.y));
    }
    light += vec3(.18,.46,.86)*fresh*.023*streak;
    light += vec3(.27,.18,.13)*spent*.014*streak;
    light += vec3(.28,.57,1.15)*shell*(.063+.17*detail)*(.24+weight);
    light += hot*inside*(.004+.054*eddy*eddy)*(.28+weight)*(.23+.77*cooling)+exhaustHeat*spent*.093;
    if(fire.w>0.) {
      float endGas = length(place-vec3(-7.,217.,34.));
      light += vec3(1.,.86,.65)*fire.w*exp2(-square(endGas/14.));
    }
    depth += inside*hot.r*.014+shell*.087;
    colour += light;
#endif
  }
#ifdef PORT
  if(entry<0.) discard;
  clip = projectionMatrix*modelViewMatrix*vec4(front+way*stride*entry,1.);
  gl_FragDepth = .5+.5*clip.z/clip.w;
#endif
  colour *= stride;
  depth *= stride;
#ifndef PORT
  // A little diffuse bounce from the crown and chamber near the flame.
  float bounce = exp2(-max(0.,length(front-gap)-fire.x)*.088);
  colour += hot*(fire.x>0.?bounce:charge.w)*(.045+.22*exp2(-(front.y-crown)*.27));
  // Resolve the electrode gap analytically. Even the shortest ray steps can miss it.
  if(fire.z>0.) {
    vec3 relative = front+way*clamp(dot(gap-front,way),0.,finish-start)-gap;
    float along = clamp(dot(relative,vec3(.669,-.743,0.)),-.5,.5);
    relative -= vec3(.669,-.743,0.)*along;
    relative.z += .19*sin(11.*along+seconds*18000.);
    colour += fire.z*(vec3(.48,.24,1.)*exp2(-dot(relative,relative)*.098)+vec3(3.)*exp2(-dot(relative,relative)*12.));
  }
#endif
  float alpha = 1.-exp(-depth);
  gl_FragColor = vec4(colour*(depth>.001?alpha/depth:1.),alpha);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
  gl_FragColor.rgb *= .74+.26*alpha;
}`;
