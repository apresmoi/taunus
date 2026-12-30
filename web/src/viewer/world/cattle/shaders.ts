import { skinning } from './joints';

const varying = `
varying vec3 place, facing, markings;
varying vec2 hide;
varying float breed, tint;
`;

export const vertexShader = `
${varying}
uniform sampler2D poses, directions;
attribute vec4 movement;
attribute vec4 variety;
#ifndef DISTANT
${skinning}
#endif
void main() {
  breed = variety.x;
  tint = variety.y;
  hide = uv;
  vec3 point = position;
  #ifdef DISTANT
    hide = (vec2(uv.x, 1.-uv.y) + movement.xy) / vec2(16.,3.);
    facing = vec3(0.,1.,0.);
    markings = vec3(0.);
  #else
    float column = (float(gl_VertexID)+.5)/float(textureSize(poses,0).x);
    vec2 sampleAt = vec2(column,(movement.x+.5)/48.);
    point = texture2D(poses,sampleAt).xyz;
    vec3 direction = texture2D(directions,sampleAt).xyz*2.-1.;
    vec3 rest = texture2D(poses,vec2(column,.5/48.)).xyz;
    if (variety.z>0. && movement.x<32.) {
      point = mix(point,rest,variety.z);
      direction = mix(direction,texture2D(directions,vec2(column,.5/48.)).xyz*2.-1.,variety.z);
    }
    vec3 standing = rest;
    if (variety.w!=0.) {
      float udder = (1.-smoothstep(.09,.18,abs(rest.z)))*(1.-smoothstep(.46,.65,rest.y))*smoothstep(-.68,-.48,rest.x);
      float lift = udder*.16*(1.-smoothstep(-.25,-.09,rest.x));
      point.y += lift;
      standing.y += lift;
      if (variety.w>0.) {
        float shoulder = smoothstep(.05,.67,rest.x)*(1.-smoothstep(.94,1.44,rest.x));
        point.z *= 1.+.27*shoulder;
        standing.z *= 1.+.27*shoulder;
        float rise = .105*shoulder*smoothstep(.92,1.33,rest.y);
        point.y += rise;
        standing.y += rise;
      } else {
        float rise = .11*smoothstep(.1,.61,rest.y);
        point.y += rise;
        standing.y += rise;
        standing.z *= .87;
        point.z *= .87;
      }
    }
    float phase = movement.y;
    float neck = smoothstep(.72,1.34,rest.x);
    float turn = movement.z*neck;
    mat2 twist = mat2(cos(turn),sin(turn),-sin(turn),cos(turn));
    point.xz = twist*(point.xz-vec2(.85,0.))+vec2(.85,0.);
    direction.xz = twist*direction.xz;
    float stepAt = clamp(2.*variety.z - step(0.,rest.z*rest.x),0.,1.);
    float hoof = 1.-smoothstep(.1,.53,rest.y);
    if (movement.w<0.) {
      // The trial animal takes short alternating steps across the lane. The last stride eases to a stop.
      float stride = movement.w*5.7 + (rest.z>0. ? 3.14159 : 0.) + (rest.x>0. ? 1.87 : 0.);
      float weight = hoof*smoothstep(0.,.31,-movement.w);
      point.x += .18*weight*sin(stride);
      point.y += .088*weight*max(0.,cos(stride));
    }
    point.y += hoof*.094*sin(3.14159*stepAt);
    point.z += hoof*.21*(stepAt-variety.z);
    float tail = smoothstep(.84,1.16,-rest.x);
    point.y -= tail*.17;
    point.x += tail*.16;
    point.z += tail*.34*sin(phase*6.)*pow(max(0.,sin(phase*1.37)),4.);
    point.y += neck*smoothstep(.17,.31,abs(rest.z))*.05*sin(phase*26.)*pow(max(0.,cos(phase*2.)),8.);
    point.y += smoothstep(1.4,1.65,rest.x)*(1.-smoothstep(.9,1.,rest.y))*.014*sin(phase*6.);
    if (movement.w>0.) {
      float fold = 1.-smoothstep(.1,.57,rest.y);
      point.x += fold*(rest.x>0. ? -.33 : .42);
      point.y = max(.025,point.y-.49)+fold*.055;
    }
    if (body.x>0.) {
      point = mix(point,standing,body.y);
      direction = mix(direction,texture2D(directions,vec2(column,.5/48.)).xyz*2.-1.,body.y);
      // Keep the tail alongside the rump when the animation gives way to the joints.
      point.xy += body.y*tail*vec2(.16,-.17);
      bend(point,direction);
    }
    facing = normalize(mat3(instanceMatrix)*direction);
    markings = rest;
  #endif
  place = (instanceMatrix*vec4(point,1.)).xyz;
  gl_Position = projectionMatrix*modelViewMatrix*vec4(place,1.);
}`;

export const fragmentShader = `
${varying}
uniform sampler2D skin, plain, views, panorama, grain;
uniform vec3 eye, sun;
uniform mat4 sunMatrix;
uniform highp sampler2DShadow depthMap;
uniform bool casting;

vec3 lightCoat(vec3 pigment, vec3 normal, float wet, float hair) {
  vec3 ray = normalize(place-eye);
  vec3 location = (sunMatrix*vec4(place,1.)).xyz;
  float light = 1.;
  if (all(lessThan(abs(location.xy-.5),vec2(.495)))) light = texture(depthMap,location-vec3(0.,0.,.00075));
  float direct = max(0.,dot(normal,sun))*light*(.6+.8*hair);
  vec3 sky = texture2D(panorama,vec2(.5,.62)).rgb;
  vec3 ambient = mix(vec3(.32,.27,.21),sky*.87,normal.y*.5+.5);
  float edge = pow(max(0.,1.-abs(dot(normal,ray))),3.)*(.035+.18*direct);
  float glint = pow(max(0.,dot(normal,normalize(sun-ray))),125.)*wet*light;
  vec3 color = pigment*(ambient + vec3(.79,.69,.56)*direct) + vec3(1.,.88,.72)*edge + glint;
  vec3 haze = texture2D(panorama,vec2(atan(ray.x,ray.z)/6.2831853,.006)).rgb;
  return mix(haze,color,exp(-distance(place,eye)*.00135));
}

void main() {
  if (casting) {
    gl_FragColor = vec4(gl_FragCoord.z,fract(gl_FragCoord.z*255.),0.,1.);
    return;
  }
  vec3 normal = normalize(facing);
  float wet = 0.;
  #ifdef DISTANT
    vec4 sampleColor = texture2D(views,hide);
    if (sampleColor.a<.39) discard;
    vec3 photo = sampleColor.rgg;
    normal = normalize(vec3(.4,sampleColor.b*2.-1.,.7));
  #else
    vec3 photo = texture2D(skin,hide).rgb;
  #endif
  float white = smoothstep(.39,.71,photo.g);
  // Hair lies from the neck to the tail, in locks. Farther away both fade into the mip levels of the noise.
  #ifdef DISTANT
    float hair = .5, lock = .5;
    vec3 red = vec3(1.,.57,.42)*mix(photo.r,.43+.09*photo.r,white);
  #else
    float hair = texture2D(grain,hide*vec2(8.3,.9)).g, lock = texture2D(grain,hide*vec2(1.7,.5)).b;
    // The photographed cow is pied. This is her coat without the white (tools/world/coat.py).
    vec3 red = texture2D(plain,hide).rgb;
  #endif
  vec3 pigment = breed<2. || breed==5. ? vec3(.19,.178,.165)*(.5+1.05*red.r) : red*vec3(.95,.85,.78);
  if (breed==5.) pigment *= .72;
  pigment *= tint*(.72+.36*hair+.2*lock);
  vec3 bright = photo*(.86+.2*hair);
  if (breed==1. || breed==3.) {
    // Their white faces end in a ragged edge. A Hereford has white socks and a white belly as well.
    float ragged = .13*(1.-markings.y)+.09*(lock-.5)+.05*(hair-.5);
    float pale = smoothstep(1.1,1.17,markings.x+ragged);
    if (breed==3.) {
      float below = markings.y+.16*(lock-.5);
      float belly = (1.-smoothstep(.17,.23,abs(markings.z)))*(1.-smoothstep(.6,.68,below));
      pale = max(pale,max(belly,1.-smoothstep(.31,.38,below)));
    }
    pigment = mix(pigment,bright,breed==1. ? pale*white : pale);
  }
  if (breed>3.5) pigment = mix(pigment,bright,white);
  #ifndef DISTANT
    float nose = smoothstep(1.59,1.68,markings.x);
    float eyes = smoothstep(1.28,1.4,markings.x)*(1.-smoothstep(.025,.073,photo.g));
    wet = .19*nose+.22*eyes;
    pigment = mix(pigment,photo*.32,max(nose,eyes));
    pigment *= .59+.41*smoothstep(.03,.42,markings.y);
    pigment += vec3(.068,.052,.039)*max(0.,normal.y)*smoothstep(.94,1.34,markings.y);
  #endif
  gl_FragColor = vec4(lightCoat(pigment,normal,wet,hair),1.);
}`;
