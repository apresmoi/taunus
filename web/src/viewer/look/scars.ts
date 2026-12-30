// Traces stay on the material, in metres in the straight body. Only the incident light uses the new position.

import { DAMAGE, DIVISOR } from './folds';

export const SCARS = /* glsl */ `
uniform vec4 contacts[8];
uniform float crashClock;
varying vec2 vRubbed; // how much earth has stuck there, and how much the road has scratched it

vec2 grit(vec2 at) {
  vec3 n = fract(at.xyx * vec3(.1031,.11369,.13787));
  n += dot(n,n.yzx+19.19);
  return fract((n.xx+n.yz)*n.zy);
}

// Each grain has a splintered edge where it meets the next. Its slight tilt catches the sky.
vec3 splinter(vec2 at) {
  vec2 home = floor(at), local = fract(at), tint = vec2(0.);
  float first = 4., second = 4.;
  for (int i=-1; i<=1; i++) for (int j=-1; j<=1; j++) {
    vec2 nearCell = vec2(i,j);
    vec2 seed = grit(home+nearCell);
    vec2 delta = nearCell + .8*seed + .1 - local;
    float gap = dot(delta,delta);
    if (gap < first) {
      second = first;
      first = gap;
      tint = seed;
    } else second = min(gap,second);
  }
  return vec3(tint,second-first);
}

// The grain of the reliefs, seen from so far that a pixel is so many metres wide.
float smudge(vec2 at, float pixel) {
  return textureLod(reliefs,vec3(at,0.),max(0.,log2(max(.001,pixel)*700.))).w;
}

float drag(vec2 at, float pixel) {
  // The two edges of a gouge show primer even where its centre reaches the metal.
  vec2 run = vec2(at.x*3.8,at.y*166.);
  run.y += .59*sin(run.x*2.7) + .19*sin(run.x*9.);
  vec2 grain = grit(floor(run));
  float width = .03 + .28*grain.y;
  float edge = 1.-smoothstep(width,width+.08+min(.4,pixel*90.),abs(fract(run.y)-.5));
  return mix(edge*grain.x,.18,smoothstep(.002,.016,pixel));
}
`;

export const SCUFF = /* glsl */ `
  float milk = 0.;
  vec3 sideOfFace = cross(dFdx(vPlace),dFdy(vPlace));
  int damage = int(-${DIVISOR}. * texelFetch(homes,ivec2(3,vPiece),0).w);
  vec4 fracture = texelFetch(homes,ivec2(4,vPiece),0);
  bool pane = damage == ${DAMAGE.screen} || damage == ${DAMAGE.window};
  if (pane && fracture.z > 0.) {
    // Toughened glass whitens throughout before the unsupported middle drops out.
    vec3 middle = texelFetch(homes,ivec2(3,vPiece),0).xyz;
    vec2 uv = vec2(abs(middle.x) > .5 ? vPart.z : vPart.x, vPart.y);
    vec2 local = uv - vec2(abs(middle.x) > .5 ? middle.z : middle.x, middle.y);
    vec2 radius = local / max(fracture.xy,vec2(.001));
    vec3 chip = splinter(uv * vec2(104.,156.));
    vec3 clump = splinter(uv * vec2(16.,29.));
    float drop = smoothstep(.025,.18,crashClock-fracture.w);
    float force = smoothstep(.015,.12,fracture.z);
    float rim = mix(max(abs(radius.x),abs(radius.y)),length(radius),.39);
    float stays = rim + .16*clump.x + .042*chip.y;
    if (damage == ${DAMAGE.screen}) {
      float nearBlow = smoothstep(.008,.092,length(vStress.xyz));
      if (stays < drop*(.40 + .40*force + .29*nearBlow)) discard;
    } else if (stays < drop*1.04 || (drop > .9 && radius.y > -.72 && chip.y < .67)) discard;
    float edge = 1.-smoothstep(.015,.16,chip.z);
    milk = clamp(.21 + chip.x*.36 + clump.y*.2 + .28*edge,.28,.96);
    normal = normalize(normal + vec3(chip.xy-.5,clump.x-.5)*.41);
    roughness = .38;
  }
  if ((damage == ${DAMAGE.lens} || damage == ${DAMAGE.grille}) && fracture.z > 0.) {
    bool plastic = damage == ${DAMAGE.grille};
    vec2 uv = vPart.xy + vec2(.36,.14)*vPart.z;
    vec3 piece = splinter(uv * (plastic ? vec2(8.,14.) : vec2(34.,41.)));
    float depth = length(vStress.xyz);
    float broken = smoothstep(.045,.29,depth);
    float gap = plastic ? .04+.54*broken : .45+.46*broken;
    if (depth > .036 && (piece.x < gap || piece.z < .012+.042*broken)) discard;
    glow.rgb = vec3(0.);
    float lip = 1.-smoothstep(.02,.1,piece.z);
    color = mix(color*(.45+.4*piece.y),vec3(.62,.65,.62),lip*.74);
    normal = normalize(normal+vec3(piece.xy-.5,0.)*.44);
    roughness = .32 + .29*piece.y;
    shine.z = .13;
    colored.a = .67;
  }
  float depth = length(vStress.xyz);
  if (damage == ${DAMAGE.bowl} && depth > .065) {
    glow.rgb = vec3(0.);
    color *= .42;
    roughness = max(.31,roughness);
  }
  bool sheet = damage == ${DAMAGE.sheet} || damage == ${DAMAGE.hood} || damage == ${DAMAGE.wing} || damage == ${DAMAGE.bumper} || damage == ${DAMAGE.door} || damage == ${DAMAGE.roof};
  float ground = max(vRubbed.x,vRubbed.y);
  if (sheet && (depth > .002 || ground > .01)) {
    float squeeze = smoothstep(.012,.35,depth) * smoothstep(.015,.47,vStress.w);
    vec3 push = vStress.xyz / max(.001,depth);
    // Between widely spaced vertices the crease remains sharp in the clear coat.
    vec3 face = normalize(sideOfFace);
    if (dot(face,normal) < 0.) face = -face;
    vec3 flatSide = abs(normal);
    vec2 uv = flatSide.y > max(flatSide.x,flatSide.z) ? vPart.zx : flatSide.x > flatSide.z ? vPart.zy : vPart.xy;
    if (damage == ${DAMAGE.hood}) uv = vPart.zx;
    if (damage == ${DAMAGE.wing} || damage == ${DAMAGE.door}) uv = vPart.zy;
    float run = dot(vPart,abs(push)) + .36*uv.y;
    float mottle = textureLod(reliefs,vec3(uv*2.87,0.),max(0.,log2(max(.001,pixel)*800.))).w;
    float fold = fract(4.3*run + .12*sin(12.*uv.y+5.*run) + .18*sin(16.*run-4.*uv.y));
    float edge = .5 - abs(fold-.5);
    float crest = 1.-smoothstep(.006,.043+min(.1,pixel*5.),edge);
    if (damage == ${DAMAGE.hood}) {
      float peak = 1.427 + .078*vPart.x - .061*abs(vPart.x+.13) + .016*sin(10.8*vPart.x);
      crest = max(.53*crest,1.-smoothstep(.001,.009+pixel,abs(vPart.z-peak)));
    }
    vec3 crease = normalize(push-normal*dot(push,normal) + vec3(.01,.007,.003));
    vec3 relief = (step(.5,fold)-.5) * (.082+.21*crest) * crease;
    normal = normalize(mix(normal,face,.44*squeeze) + squeeze*relief);
    smooth_ = normalize(mix(smooth_,normal,.83*squeeze));
    float nearest = .0;
    int trace = 0;
    for (int i=0;i<8;i++) {
      vec4 spot = contacts[i];
      if (spot.w < .5) continue;
      vec3 gap = vPart-spot.xyz;
      if (spot.w == 2. || spot.w == 3.) {
        gap.z *= .054;
        gap.y *= 1.62;
      }
      if (spot.w == 4.) gap *= vec3(.46,.52,.29);
      if (spot.w == 6.) gap.x *= .4;
      float strength = 1.-smoothstep(.07,.68,length(gap));
      if (strength > nearest) {
        nearest = strength;
        trace = int(spot.w);
      }
    }
    // Fixed obstacles leave no report of their own. Look for shortening at the very ends of the car.
    if (trace == 0 && abs(push.z) > .75 && abs(vPart.z) > 1.85) {
      trace = 6;
      nearest = smoothstep(1.85,2.04,abs(vPart.z));
    }
    // Paint, dirt and scratches are on the side that looks out of the car.
    float outer = step(0.,dot(normalize(vWay)*side,vPart-vec3(0.,.62,clamp(vPart.z,-1.4,1.4))));
    vec2 grain = grit(floor(uv*vec2(243.,301.)));
    float touch = nearest * smoothstep(.003,.058,depth);
    float scraped = touch * smoothstep(.24,.78,mottle) * (.54+.72*grain.y);
    if (trace == 2 || trace == 3) {
      float score = drag(uv,pixel) + .43*drag(uv*vec2(.65,.57)+.31,pixel);
      float wire = 1.-smoothstep(.001,.014+pixel,abs(fract((vPart.y+.012*vPart.z)*6.6)-.5)*.152);
      scraped = touch * (.29+score*1.48) * (.41+.93*mottle);
      scraped += (.47+score)*nearest*wire*smoothstep(.002,.026,depth);
    }
    // A car that rolls over slides sideways on the ground and goes on ahead, so that its scratches run askew.
    vec2 askew = uv.yx + vec2(0.,.31*uv.y + .07*sin(2.3*uv.x+3.1*uv.y));
    float runs = ground > .01 ? .62*drag(askew,pixel) + .5*drag(askew*vec2(.61,.53)+.37,pixel) + .33*drag(uv,pixel) : 0.;
    scraped = max(scraped,vRubbed.y*(.3+1.5*runs) + .62*vRubbed.x*runs);
    float stress = squeeze*(crest*.69 + .47*mottle + .29*grain.y);
    float mark = outer*max(stress,scraped*(trace == 4 ? .31 : 1.));
    float primer = smoothstep(.69,.91,mark);
    float bare = smoothstep(.9,1.1,mark);
    vec3 iron = mix(vec3(.21,.19,.16),vec3(.46,.45,.41),grain.x);
    color = mix(color,mix(vec3(.29,.274,.23),iron,bare),primer);
    vec3 stain = vec3(.21,.194,.15);
    if (trace == 1) stain = mix(vec3(.095,.051,.017),vec3(.105,.155,.045),smoothstep(.49,.68,mottle));
    if (trace == 4) stain = mix(vec3(.071,.046,.019),vec3(.45,.358,.23),grain.x);
    if (trace == 5) stain = vec3(.016,.014,.013);
    float dirt = nearest*scraped*(trace == 2 || trace == 3 ? .35 : .81) * smoothstep(.18,.71,mottle+.21*grain.y);
    if (trace == 4) {
      float hair = 1.-smoothstep(.0003,.001+pixel,abs(fract(uv.y*74. + .22*sin(37.*uv.x))-.5)/74.);
      dirt = dirt*.56 + .47*hair*touch*smoothstep(.48,.72,mottle);
    }
    dirt = min(.91,dirt*outer);
    color = mix(color,stain,dirt);
    // Earth lies on it as a film of dust, sticks in lumps where it was pressed on, and the grass leaves green streaks.
    float earth = vRubbed.x*outer;
    if (earth > .01) {
      // The same grain, drawn out along the way in which it slid, and once more in big patches.
      float smear = smudge(askew*vec2(.53,4.1),pixel) * .55 + smudge(askew*vec2(1.3,15.)+.4,pixel) * .3 + smudge(uv*vec2(.6,8.)+.1,pixel) * .15;
      float patches = smudge(uv*vec2(.71,.83)+.2,pixel);
      float film = earth*smoothstep(.4,.68,.4*smear+.6*patches+.2*(earth-.5)) * .72;
      float lumps = smoothstep(.55,.66,.5*mottle+.36*patches+.3*(earth-.45)+.07*grain.y);
      float green = earth*smoothstep(.56,.68,smudge(askew*vec2(.29,9.7)+.63,pixel)) * .5;
      color = mix(color,mix(vec3(.142,.109,.073),vec3(.325,.274,.205),smear),film);
      color = mix(color,vec3(.058,.083,.022),green);
      color = mix(color,mix(vec3(.056,.043,.031),vec3(.116,.092,.066),grain.x),lumps);
      dirt = max(dirt,max(film,max(lumps,green)));
    }
    roughness = mix(roughness,mix(.74,.34,bare),max(primer,dirt));
    metalness = mix(metalness,bare,primer)*(1.-dirt);
    shine.z *= 1.-max(primer,dirt);
  }
`;
