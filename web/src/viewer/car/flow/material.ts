import { ShaderMaterial, Vector3, type DataTexture } from 'three';
import type { Kind } from '../flows';

// The normal and view direction are in camera space, like the soft overhead light on the car.
const vertexShader = /* glsl */ `
  attribute vec4 passage;
  attribute float mounted;
  uniform sampler2D readings;
  uniform float crank, rotor, rocking;
  varying vec4 sampleAt;
  varying vec3 surface, eye, place;
  varying vec2 wall;

  void main() {
    place = position;
    ivec2 cell = ivec2(passage.y, passage.x);
    sampleAt = mix(texelFetch(readings, cell, 0), texelFetch(readings, ivec2(min(cell.x+1,8),cell.y), 0), fract(passage.y));
    if (passage.w > 0.) place.y = mix(passage.w, place.y, sampleAt.z);
    if (passage.w == -3. || passage.w == -10.) place.y += .004 * sampleAt.w;
    if (passage.w == -11.) place.y += .004 * sampleAt.w * (1.-uv.x);
    if (passage.w == -12.) place.y -= clamp(sampleAt.w,-.009,.012);
    if (passage.w == -13.) place.y -= clamp(sampleAt.w,0.,.002);
    if (passage.w == -5.) place.z += sampleAt.z*.009;
    if (passage.w == -9.) {
      // Cap centre from accessories/measurements and the distributor axis of works.ts.
      vec3 axis = vec3(.351716,.933924,-.063877);
      vec3 offset = place-vec3(.215804,.62176,1.402484);
      place += (cos(rotor)-1.)*(offset-axis*dot(axis,offset))-sin(rotor)*cross(axis,offset);
    }
    if (passage.w == -4.) {
      // The measured crankshaft frame in engine.json, clockwise from the nose.
      vec3 axis = vec3(.01219222,.06366144,.99789707);
      vec3 offset = place-vec3(.0075,.3675,1.3025);
      place += (cos(crank)-1.)*(offset-axis*dot(axis,offset))-sin(crank)*cross(axis,offset);
    }
    if (mounted > .5) {
      // The rotation about the engine mounts is the one in Works.
      vec3 axis = vec3(.01219222,.06366144,.99789707);
      vec3 offset = place-vec3(.004,.41,1.1);
      place += (cos(rocking)-1.)*(offset-axis*dot(axis,offset))+sin(rocking)*cross(axis,offset);
    }
    vec4 point = modelViewMatrix * vec4(place,1.);
    eye = -point.xyz;
    surface = normalMatrix * normal;
    wall = passage.zw;
    gl_Position = projectionMatrix * point;
  }
`;

// Estimated transmission, gloss and visual contrast for the cutaway. Pressure is relative to one atmosphere.
const shading: Record<Kind, string> = {
  petrol: `
    colour = mix(vec3(.38,.13,.018),vec3(1.,.68,.18),light);
    alpha = .52 + .26 * rim;
    if (wall.y == 0.) alpha *= strength;
    if (wall.y < 0.) {
      colour = wall.y == -3. ? vec3(.07,.035,.015) : wall.y == -12. ? vec3(.66,.37,.08) : vec3(.41,.39,.34);
      alpha = .96;
    }
    if (wall.y > 0.) alpha *= step(.001,strength);
  `,
  water: `
    colour = mix(vec3(.015,.22,.86),vec3(.01,.64,.32),smoothstep(293.,358.,heat));
    colour = mix(colour,vec3(.96,.056,.009),smoothstep(361.,387.,heat));
    float bubbles = smoothstep(.86,.99,grain) * smoothstep(370.,390.,heat) * min(1.,extra*1000.);
    colour += vec3(bubbles);
    alpha = .67 + .22*rim;
    if (wall.y == -5.) { colour = vec3(.6,.37,.105); alpha = 1.; }
  `,
  oil: `
    colour = mix(vec3(.65,.28,.025),vec3(.23,.062,.004),smoothstep(300.,385.,heat));
    alpha = (.15+.8*strength);
    if (wall.y == -6.) alpha = strength*smoothstep(.56,.82,grain);
  `,
  mixture: `
    colour = mix(vec3(.16,.57,.88),vec3(1.,.45,.05),smoothstep(.002,.09,strength));
    colour += vec3(1.,.19,.015)*extra;
    alpha = .28 + .38*grain + .18*rim;
    if (wall.y == -7.) {
      float opening = place.x < .185 ? throttle.y : throttle.x;
      float throat = 1.-smoothstep(.002,.012,abs(place.y-.69));
      float choke = 1.-smoothstep(.002,.012,abs(place.y-.766));
      alpha *= 1.-.85*max(throat*(1.-opening),choke*throttle.z);
    }
    if (wall.y == -8. && place.y < .621) colour = mix(colour,vec3(.68,.27,.02),min(1.,film*1500.));
  `,
  exhaust: `
    float pulse = clamp((strength-1.)*3.,-.5,1.);
    colour = mix(vec3(.12,.22,.32),vec3(.66,.5,.31),smoothstep(360.,900.,heat));
    colour *= 1.+pulse;
    colour += vec3(.65,.028,.002)*smoothstep(825.,1150.,heat) + vec3(2.,.5,.02)*extra;
    alpha = clamp(.44+.24*grain+.4*pulse+.18*rim,.12,.98);
  `,
  ignition: `
    colour = wall.y == -2. ? vec3(1.,.28,.035) : vec3(.42,.61,1.);
    colour *= 1.+strength*3.;
    alpha = clamp(strength*2.,0.,1.);
    if (wall.y == -2.) alpha *= .42+.3*rim;
  `,
  current: `
    colour = mix(vec3(.48,.13,.026),vec3(1.9,.84,.14),min(1.,strength*2.));
    colour *= .62 + grain*1.5;
    alpha = min(1.,.12+strength*4.);
  `,
};

export function material(kind: Kind, readings: DataTexture) {
  return new ShaderMaterial({
    // Estimated indices of refraction for petrol, glycol mixture and mineral oil.
    defines: kind === 'water' || kind === 'oil' || kind === 'petrol'
      ? { LIQUID: kind === 'water' ? 1.38 : kind === 'oil' ? 1.47 : 1.42 } : {},
    uniforms: { readings: { value: readings }, time: { value: 0 }, film: { value: 0 }, crank: { value: 0 }, rotor: { value: 0 }, rocking: { value: 0 }, throttle: { value: new Vector3() } },
    transparent: true,
    depthWrite: false,
    vertexShader,
    fragmentShader: /* glsl */ `
      uniform float time, film;
      uniform vec3 throttle;
      varying vec4 sampleAt;
      varying vec3 surface, eye, place;
      varying vec2 wall;
      float hash(float x) { return fract(sin(mod(x,4096.)*17.219)*1287.31); }
      float noise(float x) { return mix(hash(floor(x)),hash(floor(x)+1.),smoothstep(0.,1.,fract(x))); }
      float textureAt(float distanceAlong, vec3 direction, float seed) {
        return .68*noise(distanceAlong*29.+direction.x*.64+seed*7.)+.32*noise(distanceAlong*97.+direction.y+seed*13.);
      }
      void main() {
        vec3 normal = normalize(surface);
        vec3 view = normalize(eye);
        vec3 lamp = normalize(vec3(-.45,.78,.49));
        float heat = sampleAt.y, strength = sampleAt.z, extra = sampleAt.w;
        float rim = pow(1.-max(0.,dot(normal,view)),2.);
        // Crossfade two short advection intervals. A pressure reversal must not displace
        // the pattern by all the seconds since the key was turned.
        float period = .25;
        float tick = floor(time/period);
        float phase = fract(time/period);
        float distanceAlong = wall.x - phase*period*sampleAt.x;
        float previous = distanceAlong - period*sampleAt.x;
        float drift = min(1.,abs(sampleAt.x)*5.);
        float grain = mix(textureAt(previous,normal,tick-1.),textureAt(distanceAlong,normal,tick),smoothstep(0.,1.,phase));
        grain = mix(textureAt(wall.x,normal,0.),grain,drift);
        float light = .5+.5*dot(lamp,normal);
        float gloss = pow(max(0.,dot(normal,normalize(view+lamp))),46.);
        vec3 colour;
        float alpha;
        ${shading[kind]}
        colour *= .45+.61*light+.38*grain;
        #ifdef LIQUID
          // Approximate the bright window of the studio through the curved liquid surface.
          vec3 through = refract(-view,normal,1./LIQUID);
          float windowLight = 1.-smoothstep(.0,.06,abs(through.y-.24+.03*grain));
          colour += (.16*windowLight+.04*max(through.y,0.))*vec3(1.,.97,.85);
        #endif
        colour += vec3(.93,.96,1.)*(.25*rim+.68*gloss);
        gl_FragColor = vec4(colour,alpha);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }
    `,
  });
}
