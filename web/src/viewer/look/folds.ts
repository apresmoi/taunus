// The same shape must turn up in the shadows, the corner light, the picking pass and the finished picture.

import { KNOTS } from '../../sim/wreck';

export const DAMAGE = {
  fixed: 0, sheet: 1, hood: 2, screen: 3, window: 4, lens: 5, grille: 6, engine: 7, bumper: 8,
  radiator: 9, cable: 10, wing: 11, door: 12, inside: 13, bowl: 14, roof: 15, underHood: 16, lining: 17,
} as const;
export const DIVISOR = 32;

export const PUSHED = /* glsl */ `
uniform highp sampler3D bend;

vec4 atKnots(vec3 point, float from) {
  vec3 knot = (point - vec3(${KNOTS.from.map((metres) => metres.toFixed(2)).join()})) / ${KNOTS.step.toFixed(2)};
  knot.z = from + clamp(knot.z, 0., ${KNOTS.along - 1}.);
  return textureLod(bend, (knot + .5) / vec3(${KNOTS.across}., ${KNOTS.up}., ${2 * KNOTS.along}.), 0.);
}

// The fourth channel is shortening per metre. The other three are travel in metres.
vec4 pushed(vec3 point) {
  return atKnots(point, 0.);
}

// How much earth has stuck there, and how much the road has scratched it.
vec2 rubbed(vec3 point) {
  return atKnots(point, ${KNOTS.along}.).xy;
}`;

export const FOLDS = /* glsl */ `
${PUSHED}

// Two flat faces meet in a tight radius. Phases are in turns in the original sheet.
float rib(float phase) {
  float run = fract(phase) - .5;
  return 1. - 4. * sqrt(run * run + .0004);
}

vec3 bonnet(vec3 p, vec3 travel, float engine, bool inner) {
  // Length between the hinge line and the rolled edge, measured on the four bodies.
  const float span = 1.18;
  vec3 back = pushed(vec3(p.x,.88,.79)).xyz;
  vec3 lip = pushed(vec3(p.x,.82,1.97)).xyz;
  float lost = clamp(back.z - lip.z, 0., span);
  float along = clamp((p.z - .79) / span, 0., 1.);
  // A blow from above lays the sheet over the engine. Only free sheet can tent up.
  float free = 1. - smoothstep(.012,.075,-min(lip.y,travel.y));
  float buckle = smoothstep(.045,.24,lost) * free;
  float peak = .54 + .066*p.x - .052*abs(p.x+.13) + .018*rib(1.72*p.x+.27);
  float ridge = max(0., min(along / peak, (1.-along) / (1.-peak)));
  // The height of a folded strip follows from its original length and remaining chord.
  // Allow an estimated fifth of the slack to go into smaller folds and the loose catch.
  float rise = .41 * sqrt(max(0.,lost * (2.*span-lost))) * buckle;
  float twist = rib(p.z*2.3 + .37*p.x + .11*rib(p.x*1.36));
  travel.z = mix(travel.z, mix(back.z, lip.z, along), .85*buckle);
  travel.y += rise * (ridge + .24*along + .052*twist*along);
  travel.y += smoothstep(.025,.22,lost) * along * (.018*rib(p.z*3.3 + p.x*.84) + .012*rib(p.x*2.7-.47*p.z));
  // The filter lid beneath the hood stops it going down any farther. Its centre is from the accessories model.
  float stop = 1.-smoothstep(.23,.43,length(p.xz+travel.xz-vec2(.141,1.316-engine)));
  travel.y = mix(travel.y,max(travel.y,-.005),stop);
  // The two stampings have different triangulations. Draw the inner ribs below the folded skin.
  if (inner) travel.y -= (.047*buckle + .031*smoothstep(.016,.16,max(lost,-travel.y))) * smoothstep(.0,.16,along);
  return p + travel;
}

vec3 bar(vec3 p, float loose) {
  float end = sign(p.z);
  float face = end > 0. ? 2.04 : -2.21;
  vec3 travel = pushed(vec3(clamp(p.x,-.72,.72),.48,face)).xyz;
  // The returns stay with the ends of the bar. The plate and the rubber strip bend with it.
  float depth = max(0.,-travel.z*end);
  float kink = smoothstep(.04,.45,depth);
  float across = abs(p.x);
  float hangs = abs(loose) * clamp((p.x*sign(loose)+.45)/1.26,0.,1.);
  travel.y -= hangs*.31 + kink*(.04-.065*across);
  travel.z += end * (hangs*.13 + kink*(.12*across-.035*abs(p.x+.16)));
  travel.x -= p.x * (.12*kink + .19*hangs);
  travel.y += (.022 + .19*(p.z-face)*end) * kink * rib(.84*p.x+.17);
  return p + travel;
}

// Estimated fold spacing of the outer skins and the much shorter returns around the arches.
vec3 crushed(vec3 p, int kind, vec4 mounts) {
  if (kind == ${DAMAGE.bumper}) return bar(p, p.z > 0. ? mounts.y : mounts.z);
  vec4 field = pushed(p);
  vec3 travel = field.xyz;
  if (kind == ${DAMAGE.hood} || kind == ${DAMAGE.underHood}) return bonnet(p,travel,mounts.x,kind == ${DAMAGE.underHood});
  if (kind == ${DAMAGE.radiator}) {
    travel.z = max(travel.z, -mounts.x-.085);
    return p + travel;
  }
  if (kind == ${DAMAGE.cable}) {
    // Leads in the bay run between the block and the support. The fan limits how far the latter goes.
    float bay = smoothstep(.25,.84,p.z) * (1.-smoothstep(.31,.57,abs(p.x))) * (1.-smoothstep(1.64,1.9,p.z));
    travel.z = mix(travel.z,clamp(travel.z,-mounts.x-.085,-mounts.x),bay);
    return p + travel;
  }
  if (kind == ${DAMAGE.inside} || kind == ${DAMAGE.window} || kind == ${DAMAGE.screen}) return p + travel;
  float depth = length(travel);
  float crush = smoothstep(.008,.16,depth) * min(1.,field.w*1.85);
  float side = sign(p.x);
  float across = abs(p.x);
  // From the nose a fold runs across a wing. A side blow leaves a lip around the hollow.
  vec3 push = abs(travel) / max(.001, depth);
  float fore = p.z + p.y*(.37-.22*side) + .035*rib(2.1*p.y+.7*p.z);
  float run = fore*3.95 + side*.13 + .25*rib(p.z*1.47+.58*p.y);
  float crease = .069*rib(run) + .022*rib(2.43*run+.26*p.y);
  float edge = smoothstep(.41,.75,across);
  float lip = smoothstep(.006,.045,depth)*(1.-smoothstep(.045,.16,depth));
  float upright = smoothstep(.79,1.22,p.y);
  if (kind == ${DAMAGE.roof} || kind == ${DAMAGE.lining}) {
    travel.y += crush * (.048*rib(p.x*3.1+p.z*1.7) + .029*rib(p.z*5.-p.x));
    travel.y += .018*lip*push.y;
    // The lining is cut into other triangles than the sheet above it, which would come through unless this hangs lower.
    if (kind == ${DAMAGE.lining}) travel.y -= .06*crush;
  } else {
    float dent = .032*rib(p.z*3.2-p.y*2.14+.11*rib(p.y*5.)) + .017*rib(p.y*6.8+p.z*.7);
    travel.x += side*edge*((crease*push.z + dent*(push.x+push.y))*crush + .023*lip*push.x);
    travel.y += crush * (push.z*(.052*rib(run+.19) + .05*edge) + push.y*dent);
    travel.z += sign(p.z)*crush*(1.-edge)*(.039*rib(p.x*3.7-p.y) + .023*rib(p.y*5.4+p.x));
    if (kind == ${DAMAGE.wing}) {
      // The hem around the wheel is stiffer than the skin above it.
      float arch = 1.-smoothstep(.32,.49,length(vec2(abs(p.z)-1.289,p.y-.28)));
      travel.x += side*arch*crush*(.054 + .04*rib(run-.06));
      travel.y += crush*arch*(.084*push.z-.055*push.y);
    }
    if (kind == ${DAMAGE.door}) travel.x += side*(1.-upright)*.033*smoothstep(.04,.19,depth);
  }
  return p + travel;
}`;
