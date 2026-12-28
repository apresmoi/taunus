import { ShaderMaterial, Vector2, Vector3, type DataTexture } from 'three';
import type { Kind } from '../flows';

// The normal and view direction are in camera space, like the soft overhead light on the car.
const vertexShader = /* glsl */ `
  attribute vec4 passage;
  attribute float mounted;
  attribute vec3 below;
  uniform vec2 slope;
  uniform float time, revs, section;
  uniform sampler2D readings;
  uniform float crank, rotor, rocking;
  varying vec4 sampleAt;
  varying vec3 surface, eye, place;
  varying vec2 wall;

  void main() {
    place = position;
    ivec2 cell = ivec2(passage.y, passage.x);
    sampleAt = mix(texelFetch(readings, cell, 0), texelFetch(readings, ivec2(min(cell.x+1,8),cell.y), 0), fract(passage.y));
    if (passage.w > 0.) {
      bool sump = passage.w < .2;
      bool bowl = passage.w > .6;
      vec2 centre = sump ? vec2(.008,1.19) : bowl ? vec2(.195,1.329) : vec2(-.33,-1.76);
      vec2 offset = place.xz - centre;
      float wave = sin(31.*offset.y + 9.*time)*length(slope)*.009;
      float level = dot(offset,slope) + wave;
      if (bowl) {
        place.y = mix(passage.w,place.y,clamp(sampleAt.z+level/.04,0.,1.));
      } else {
        // Estimated oil depth from the volume of the well, tank height from the pressed rings.
        level += sump ? .171 + .087*sampleAt.z : .266 + .233*sampleAt.z;
        float fraction = clamp((level-below.y)/max(.00001,position.y-below.y),0.,1.);
        place = mix(below,position,fraction);
        place.y = min(place.y,level);
        // The liquid is cut on the same side as the sheet metal in systems.ts.
        place.x = min(place.x,sump ? section : -.33);
      }
    }
    if (passage.w == -25.) {
      // Gravity over the free fall from the drain or bearing to the pan.
      float fall = fract(time*4. + passage.z*31.) * .25;
      place.y -= 4.905*fall*fall;
      if (place.y < (place.z > 1.35 ? .283 : .258)) sampleAt.z = 0.;
    }
    if (passage.w == -22.) place += sampleAt.w*vec3(.000375,-.00014,.00001);
    if (passage.w == -14.) place.y += .003 * sampleAt.w;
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
    if (throats && (place.z > 1.307 || place.y < .66 || place.y > .78)) discard;
    colour = mix(vec3(.24,.105,.018),vec3(1.,.76,.31),light);
    alpha = .31 + .44*rim + .12*grain;
    if (wall.y == 0.) alpha *= strength;
    if (wall.y == -15.) {
      float droplets = flecks(place*480.+vec3(0.,distanceAlong*150.,0.),.21);
      colour = vec3(1.,.88,.59);
      alpha = strength*(.13*grain+.86*droplets)*(1.-smoothstep(.03,.07,wall.x));
    } else if (wall.y < 0.) {
      colour = wall.y == -3. ? vec3(.045,.024,.013) : wall.y == -12. ? vec3(.66,.37,.08) : vec3(.41,.39,.34);
      alpha = .99;
    } else {
      float air = flecks(place*260.+vec3(0.,distanceAlong*260.,0.),.18)*drift;
      colour += air;
      alpha += .23*air;
      if (wall.y > 0.) alpha *= step(.001,strength);
    }
  `,
  water: `
    colour = mix(vec3(.009,.28,.56),vec3(.008,.54,.31),smoothstep(290.,354.,heat));
    // Green as long as all is well, up to 95 °C, then yellow, and red when it boils.
    colour = mix(colour,vec3(.98,.59,.034),smoothstep(368.,381.,heat));
    colour = mix(colour,vec3(.87,.038,.004),smoothstep(381.,394.,heat));
    float bubbles = flecks(place*155.-vec3(0.,time*16.,0.),.29)*min(1.,extra*1000.);
    colour += vec3(bubbles);
    alpha = .36+.32*rim+.18*grain;
    if (wall.y == -5.) { colour = vec3(.6,.37,.105); alpha = 1.; }
  `,
  oil: `
    colour = mix(vec3(.52,.19,.013),vec3(.117,.027,.002),smoothstep(300.,385.,heat));
    colour *= .6+1.35*grain;
    alpha = .09+.88*strength;
    if (wall.y > 0.) {
      float froth = flecks(place*180.+vec3(0.,crank*.05,0.),.33)*smoothstep(300.,3100.,revs);
      colour += vec3(.31,.16,.045)*froth*step(.244,place.y)*smoothstep(.5,.81,noise(place.z*38.+place.x*17.));
      alpha = .71*step(.001,strength);
    }
    if (wall.y == -25.) alpha = strength;
    if (wall.y == -6.) alpha = strength*(.11+.89*smoothstep(.52,.72,grain));
  `,
  mixture: `
    if (throats && wall.y != -7.) discard;
    float wet = smoothstep(.002,.09,strength);
    float curl = sin(place.y*135.+distanceAlong*83.)*cos(place.z*106.-distanceAlong*28.);
    float fog = smoothstep(.15,.89,grain+.22*curl);
    colour = mix(vec3(.59,.68,.72),vec3(.98,.77,.44),wet);
    colour += vec3(1.,.19,.015)*extra;
    alpha = (.035+.44*fog*wet+.11*fog)*(1.-rim)+.45*extra;
    if (wall.y == -7.) {
      float opening = place.x < .185 ? throttle.y : throttle.x;
      float throat = 1.-smoothstep(.002,.012,abs(place.y-.69));
      float choke = 1.-smoothstep(.002,.012,abs(place.y-.766));
      alpha *= 1.-.85*max(throat*(1.-opening),choke*throttle.z);
    }
    if (wall.y == -8. && place.y < .621) {
      float pool = min(1.,film*1500.)*smoothstep(.0,.019,.621-place.y);
      colour = mix(colour,vec3(.68,.27,.02),pool);
      alpha += .6*pool;
    }
  `,
  exhaust: `
    float expansion = wall.y == -17. ? exp(-wall.x*4.) : 1.;
    float pulse = clamp((strength-1.)*6.,-.45,1.)*expansion;
    float swirl = sin(103.*place.y+28.*distanceAlong)*cos(94.*place.x-60.*distanceAlong);
    float density = smoothstep(.20,.86,grain+.45*pulse+.19*swirl);
    float incandescent = smoothstep(800.,1190.,heat);
    colour = mix(vec3(.08,.059,.045),vec3(.32,.25,.19),density);
    colour += vec3(1.5,.11*incandescent,.003)*incandescent + vec3(3.,.65,.045)*extra;
    alpha = (.03+.45*density*(1.-rim))*smoothstep(285.,485.,heat)+.62*incandescent+.9*extra;
    if (wall.y == -24.) {
      float section = fract(wall.x*3.);
      float edge = min(section,1.-section);
      float steel = smoothstep(.0,.16,edge);
      colour = mix(vec3(.022,.017,.012),vec3(.15,.12,.09),steel);
      colour += vec3(.32,.3,.26)*(1.-smoothstep(.0,.015,edge));
      alpha = strength;
    }
  `,
  ignition: `
    colour = vec3(.36,.59,1.)*(1.+strength*5.);
    alpha = clamp(strength*2.,0.,1.);
    if (wall.y == -26.) {
      colour = vec3(.9,.47,.19);
      alpha = .46*strength*strength;
    } else if (wall.y == -22.) {
      colour = vec3(.46,.43,.37);
      alpha = 1.;
    } else if (wall.y == -23.) {
      colour = vec3(.8,.54,.18)*strength;
      alpha = .85*strength;
    } else if (wall.y == -2.) {
      float copper = .5+.5*cos(wall.x*2250.);
      colour = vec3(.39,.093,.023)*(.14+1.5*copper+1.2*strength);
      alpha = .72+.2*rim+.08*copper;
    } else if (wall.y == -16.) {
      colour = vec3(.58,.63,1.8);
      alpha = strength*.74*pow(max(0.,dot(normal,view)),5.);
    } else if (wall.y == -1. || wall.y == -9.) {
      colour = vec3(5.,6.,10.);
    } else if (wall.y == -19. || wall.y == -20.) {
      colour *= 1.+2.*grain;
      alpha = .08+.91*min(1.,strength*2.);
      if (wall.y == -20. && extra > 0.) {
        // Stretch the voltage front to a visible interval in slow motion.
        float front = -log(extra)*12.;
        colour += vec3(1.6,2.,3.)*(1.-smoothstep(.0,.08,abs(wall.x-front)));
      }
    } else {
      colour = mix(vec3(.12,.052,.018),vec3(1.,.53,.16),strength);
      alpha = .4+.55*strength;
    }
  `,
  current: `
    float load = min(1.,strength*2.5);
    // A copper core catches a travelling highlight with a long trailing edge.
    float travel = wall.x - extra;
    float crest = pow(fract(travel*9.),4.)*smoothstep(.0,.035,strength);
    colour = mix(vec3(.115,.046,.018),vec3(.86,.37,.091),load);
    colour += vec3(1.,.68,.27)*crest*(.4+load);
    alpha = .5+.47*load+.18*crest;
  `,
};

export function material(kind: Kind, readings: DataTexture) {
  return new ShaderMaterial({
    // Estimated indices of refraction for petrol, glycol mixture and mineral oil.
    defines: kind === 'water' || kind === 'oil' || kind === 'petrol'
      ? { LIQUID: kind === 'water' ? 1.38 : kind === 'oil' ? 1.47 : 1.42 } : {},
    uniforms: { throats: { value: false }, section: { value: .006 }, slope: { value: new Vector2() }, revs: { value: 0 }, readings: { value: readings }, time: { value: 0 }, film: { value: 0 }, crank: { value: 0 }, rotor: { value: 0 }, rocking: { value: 0 }, throttle: { value: new Vector3() } },
    transparent: true,
    depthWrite: false,
    vertexShader,
    fragmentShader: /* glsl */ `
      uniform float time, film, revs, crank;
      uniform bool throats;
      uniform vec3 throttle;
      varying vec4 sampleAt;
      varying vec3 surface, eye, place;
      varying vec2 wall;
      float hash(float x) { return fract(sin(mod(x,4096.)*17.219)*1287.31); }
      float flecks(vec3 point, float radius) {
        vec3 cell = floor(point);
        float seed = dot(cell,vec3(3.,23.,137.));
        vec3 centre = .25+.5*vec3(hash(seed),hash(seed+4.),hash(seed+7.));
        float distanceToDrop = length(fract(point)-centre);
        return 1.-smoothstep(radius*.52,radius,distanceToDrop);
      }
      float noise(float x) { return mix(hash(floor(x)),hash(floor(x)+1.),smoothstep(0.,1.,fract(x))); }
      float textureAt(float distanceAlong, vec3 direction, float seed) {
        return .68*noise(distanceAlong*29.+direction.x*.64+seed*7.)+.32*noise(distanceAlong*97.+direction.y+seed*13.);
      }
      void main() {
        vec3 normal = normalize(surface);
        vec3 view = normalize(eye);
        vec3 lamp = normalize(vec3(-.45,.78,.49));
        float heat = sampleAt.y, strength = sampleAt.z, extra = sampleAt.w;
        if (wall.y > 0.) normal = normalize(cross(dFdx(eye),dFdy(eye)));
        float rim = pow(1.-clamp(dot(normal,view),0.,1.),2.);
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
        ${kind === 'oil' ? 'if (strength < 0.) discard;' : ''}
        ${shading[kind]}
        colour *= .45+.61*light+.38*grain;
        #ifdef LIQUID
          // Approximate the bright window of the studio through the curved liquid surface.
          vec3 through = refract(-view,normal,1./LIQUID);
          float windowLight = 1.-smoothstep(.0,.06,abs(through.y-.24+.03*grain));
          vec3 reflected = reflect(-view,normal);
          float strip = 1.-smoothstep(.015,.12,abs(reflected.y-.39+.048*grain));
          float sky = smoothstep(.35,.92,reflected.y);
          if (wall.y >= 0. || wall.y == -18. || wall.y == -6. || wall.y == -4.) {
            colour += (.42*windowLight+.45*strip+.22*sky)*vec3(1.,.97,.85);
            alpha += .28*strip+.23*gloss;
          }
        #endif
        ${kind === 'mixture' || kind === 'exhaust' ? '' : 'colour += vec3(.93,.96,1.)*(.18*rim+.78*gloss);'}
        gl_FragColor = vec4(colour,alpha);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }
    `,
  });
}
