// The tarmac from close by: crushed stone in bitumen, the repairs in it, and its potholes.
import { DataTexture, LinearFilter, LinearMipmapLinearFilter, RepeatWrapping } from 'three';
import { holes, position, repairs } from '../../sim/road';

const TEXEL = 0.00176; // metres
/** How many texels the square of stones has along a side. */
const across = (phone: boolean) => (phone ? 256 : 512);

/**
 * A square of tarmac from above, which repeats itself. Red is how light it is, a half on average. Green and blue are how it
 * rises towards +X and +Z, a half being level. Alpha is how far a stone stands out of the bitumen.
 */
export function stones(phone: boolean, random: () => number): DataTexture {
  const size = across(phone);
  const height = new Float32Array(size * size);
  const tone = new Float32Array(size * size);
  for (let i = 0; i < tone.length; i++) tone[i] = 0.2 + 0.09 * random();
  for (let i = 0; i < (size * size) / 17; i++) {
    const [x, y] = [random() * size, random() * size];
    const radius = 1.5 + 3.1 * random() ** 2;
    const light = 0.34 + 0.42 * random() + (random() < 0.06 ? 0.3 : 0);
    const top = 0.55 + 0.45 * random();
    const [tiltX, tiltY] = [(random() - 0.5) * 0.12, (random() - 0.5) * 0.12];
    // It has been crushed, so that it has flat sides.
    const turn = random() * 6.28;
    const sides = Array.from({ length: 6 }, (_, k) => {
      const angle = turn + ((k + 0.5 * random()) * 6.28) / 6;
      const away = radius * (0.72 + 0.45 * random());
      return [Math.cos(angle) / away, Math.sin(angle) / away];
    });
    const reach = Math.ceil(radius * 1.3);
    for (let dy = -reach; dy <= reach; dy++) {
      for (let dx = -reach; dx <= reach; dx++) {
        let out = 0;
        for (const [a, b] of sides) out = Math.max(out, a * dx + b * dy);
        if (out >= 1) continue;
        const high = top * (1 - out ** 5) + tiltX * dx + tiltY * dy;
        const at = ((Math.floor(y) + dy + size) % size) * size + ((Math.floor(x) + dx + size) % size);
        if (high <= height[at]) continue;
        height[at] = high;
        tone[at] = light * (0.9 + 0.2 * random());
      }
    }
  }
  const mean = tone.reduce((sum, value) => sum + value, 0) / tone.length;
  const pixels = new Uint8Array(size * size * 4);
  const byte = (value: number) => Math.max(0, Math.min(255, Math.round(255 * value)));
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const at = y * size + x;
      const [left, right] = [y * size + ((x + size - 1) % size), y * size + ((x + 1) % size)];
      const [before, after] = [((y + size - 1) % size) * size + x, ((y + 1) % size) * size + x];
      pixels[4 * at] = byte(tone[at] - mean + 0.5);
      pixels[4 * at + 1] = byte(0.5 + 0.5 * (height[right] - height[left]));
      pixels[4 * at + 2] = byte(0.5 + 0.5 * (height[after] - height[before]));
      pixels[4 * at + 3] = byte(height[at]);
    }
  }
  return repeated(pixels, size);
}

function repeated(pixels: Uint8Array, size: number): DataTexture {
  const texture = new DataTexture(pixels, size, size);
  texture.wrapS = texture.wrapT = RepeatWrapping;
  texture.magFilter = LinearFilter;
  texture.minFilter = LinearMipmapLinearFilter;
  texture.generateMipmaps = true;
  texture.needsUpdate = true;
  return texture;
}

const CRAZED = { wide: 3.2, cells: 26, depth: 0.04 }; // metres, and how many pieces lie side by side

/** A square of tarmac that has crazed into pieces, which repeats itself: red is how far it is to the next crack, up to `depth`. Green tells the pieces apart. */
export function cracks(phone: boolean, random: () => number): DataTexture {
  const { wide, cells, depth } = CRAZED;
  const size = across(phone);
  const middles = Array.from({ length: cells * cells }, () => [0.12 + 0.76 * random(), 0.12 + 0.76 * random(), random()]);
  const pixels = new Uint8Array(size * size * 4);
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const [across, along] = [(x / size) * cells, (y / size) * cells];
      const [column, row] = [Math.floor(across), Math.floor(along)];
      let [near, next, piece] = [9, 9, 0];
      for (let i = -1; i <= 1; i++) {
        for (let j = -1; j <= 1; j++) {
          const middle = middles[((row + i + cells) % cells) * cells + ((column + j + cells) % cells)];
          const away = Math.hypot(column + j + middle[0] - across, row + i + middle[1] - along);
          if (away < near) [near, next, piece] = [away, near, middle[2]];
          else if (away < next) next = away;
        }
      }
      const at = 4 * (y * size + x);
      pixels[at] = Math.min(255, (255 * 0.5 * (next - near) * wide) / cells / depth);
      pixels[at + 1] = 255 * piece;
    }
  }
  return repeated(pixels, size);
}

/** Shader words that choose the nearest to `station` among places along the road. */
function nearest(places: number[][], words: (place: number[]) => string): string {
  return places
    .map((place, i) => {
      const next = places[i + 1];
      return next ? `station<${((place[0] + next[0]) / 2).toFixed(1)}?${words(place)}:` : words(place);
    })
    .join('');
}

/** Needs `grain`, `roadMap`, `sun`, `noiseAt` and `line`. */
export const tarmac = (phone: boolean) => `
  /** The stones at a place in the world. */
  vec4 stonesAt(vec2 spot,float patchy){
    // Once a stone is smaller than a pixel, only the mean tone of the bitumen remains.
    if (footprint > .115 || min(roadWidth.x, roadWidth.y) > .038) return vec4(.5, .5, .5, .43);
    const float scale = ${(1 / (across(phone) * TEXEL)).toFixed(4)};
    #ifndef PHONE
    // Choose a rotation before looking up the aggregate. At grazing angles both
    // orientations have already converged to the same filtered grey.
    if (footprint < .024 && patchy > .5) {
      const mat2 turn = mat2(.8, .6, -.6, .8);
      vec4 chips = textureGrad(roadMap, vec3(turn * spot * (1.07 * scale), 0.),
                              turn * pixelX.xz * (1.07 * scale), turn * pixelY.xz * (1.07 * scale));
      chips.gb = (chips.gb - .5) * turn + .5;
      return chips;
    }
    #endif
    return textureGrad(roadMap, vec3(spot * scale, 0.), pixelX.xz * scale, pixelY.xz * scale);
  }

  // Where the wheels have worn it out, the tarmac has crazed. Elsewhere it has torn across, and some of the tears have been sealed.
  void age(vec2 road,vec2 spot,float tracks,float worn,inout vec3 color,inout vec4 chips,inout float tar){
    if (roadWidth.y > .25) return;
    float tired=smoothstep(.9-.55*worn,1.-.53*worn,closeNoise(road*vec2(.21,.083)+7.)+.16*(closeNoise(road*2.3)-.5)-.35*smoothstep(.2,.6,tracks));
    if(tired>0.){
      const float scale = ${(1 / CRAZED.wide).toFixed(4)};
      vec4 pieces = textureGrad(roadMap, vec3((spot + .03 * (closeNoise(spot * 13.) - .5)) * scale, 1.),
                                pixelX.xz * scale, pixelY.xz * scale);
      float rim=pieces.r*${CRAZED.depth.toFixed(3)},blur=max(.0012,.31*footprint);
      float crack=(1.-smoothstep(.0012,.0012+blur+.0025*tired,rim))*min(1.,.005/blur);
      color+=tired*(.03+.06*(pieces.g-.5));
      color*=1.-.62*crack*tired;
    }
    float cell=floor(road.y/9.);
    // Even the most crooked tear stays inside the middle 5.61 metres of its cell.
    if(abs(road.y-(cell+.5)*9.)>2.81)return;
    #define CHANCE(n) closeNoise(vec2(cell,n))
    float chance=CHANCE(3.);
    if(chance<.87-worn)return;
    float centre=(cell+.25+.5*CHANCE(11.))*9.;
    if(abs(road.y-centre)>.56)return;
    float at=centre+.6*(closeNoise(vec2(road.x*.7,cell*5.))-.5)+.11*(closeNoise(vec2(road.x*5.,cell*9.))-.5);
    float off=road.y-at;
    if(abs(off)>.2)return;
    float reach=smoothstep(0.,.2,road.x+bed.x+.25-2.6*CHANCE(23.))*smoothstep(0.,.2,bed.x+.25-3.4*CHANCE(37.)-road.x);
    if(chance>.62){
      float sealed=line(off,.018+.03*closeNoise(road*vec2(3.1,1.)),roadWidth.y)*reach;
      color=mix(color,vec3(.215,.212,.208),.8*sealed);
      chips=mix(chips,vec4(.5),.7*sealed);
      tar=max(tar,.6*sealed);
    }else{
      float open=line(off+.03*(closeNoise(road*23.)-.5),.0032,roadWidth.y)*min(1.,.004/max(.001,roadWidth.y));
      color*=1.-reach*(.6*open+.1*(1.-smoothstep(.0,.07,abs(off))));
    }
  }

  // Successive gangs cut to different widths. An old repair oxidises and cracks with the road.
  void patches(vec2 road, float worn, inout vec3 color, inout vec4 chips, inout float tar) {
    if (worn < .21) return;
    for (int year = 0; year < 2; year++) {
      float along = road.y + float(year) * 5.3;
      float cell = floor(along / 13.);
      if (abs(along - (cell + .5) * 13.) > 5.02) continue;
      vec4 chosen = textureLod(grain, (vec2(cell, 74. + float(year)) + .5) / 256., 0.);
      if (chosen.x > .68 * worn) continue;
      vec2 centre = vec2((chosen.y - .5) * 1.86 * bed.x, (cell + .34 + .32 * chosen.z) * 13. - float(year) * 5.3);
      vec2 local = road - centre;
      local.x += local.y * .047 * (chosen.y - .5);
      vec2 edge = abs(local) - vec2(.23 + chosen.w * .78, .55 + chosen.y * 2.24);
      if (max(edge.x, edge.y) > .14) continue;
      float width = edge.x > edge.y ? roadWidth.x : roadWidth.y;
      float border = max(edge.x, edge.y) + .12 * (closeNoise(road * 2.5) - .5) + .047 * (closeNoise(road * 21.) - .5);
      float fill = 1. - smoothstep(-.012, .012 + width, border);
      float seal = line(border, .029, width) * smoothstep(.17, .52, closeNoise(road * 1.84));
      float grey = .286 + .136 * chosen.z + .066 * (1. - float(year));
      color = mix(color, vec3(grey) + .035 * (closeNoise(road * 3.) - .5), .89 * fill) - .118 * seal;
      chips = mix(chips, vec4(.5), .3 * fill + .53 * seal);
      tar = max(tar, .63 * seal);
    }
  }

  // A repair has been cut out by hand and filled with fresh, finer tarmac. Its joint has been brushed over with bitumen.
  void repair(vec2 road,float broad,inout vec3 color,inout vec4 chips,inout float tar){
    float station=road.y;
    vec2 within=abs(vec2(station,road.x)-(${nearest(repairs, ([at, left]) => `vec2(${at.toFixed(3)},${left.toFixed(2)})`)}));
    if(within.x>2.2||within.y>1.5)return;
    vec2 corner=within-vec2(1.52,.82);
    float rim=length(max(corner,0.))+min(max(corner.x,corner.y),0.)-.18+.11*(closeNoise(road*1.9)-.5)+.036*(closeNoise(road*11.)-.5);
    float filled=1.-smoothstep(-.006,.006+footprint,rim);
    color=mix(color,vec3(.335,.333,.33)+.06*(broad-.5)+.03*(closeNoise(road*3.1)-.5),.86*filled);
    chips.r=mix(chips.r,.5+.55*(chips.r-.5),filled);
    float brushed=line(rim+.008,.022+.036*closeNoise(road*3.7),footprint)*smoothstep(.12,.3,closeNoise(road*.83));
    color=mix(color,vec3(.2,.198,.195),.86*brushed);
    chips=mix(chips,vec4(.5),.8*brushed);
    tar=max(tar,.8*brushed);
  }

  /** How deep a pothole is at a place about its middle: its edge is broken, and loose stones lie on its floor. */
  float sunk(vec2 spot,float deep){
    float rim=length(spot/vec2(.38,.26))+.34*(closeNoise(spot*8.+deep*900.)-.5)+.13*(closeNoise(spot*29.)-.5);
    return deep*(1.-smoothstep(.8,1.05,rim))*(.84+.17*closeNoise(spot*31.));
  }
  /** Looks into a pothole. The bump is how much more or less sun a place gets than level ground. */
  void pothole(vec3 place,vec3 ray,float station,inout vec3 color,inout vec4 chips,inout float bump){
    vec4 hole=${nearest(holes, ([at, left]) => {
      const { x, z, heading } = position(at, left);
      return `vec4(${[x, z, Math.sin(heading), Math.cos(heading)].map((value) => value.toFixed(4)).join()})`;
    })};
    vec2 off=place.xz-hole.xy;
    if(dot(off,off)>1.)return;
    float deep=${nearest(holes, ([, , rise]) => (-rise).toFixed(3))};
    mat2 along=mat2(hole.z,hole.w,hole.w,-hole.z);
    vec2 spot=off*along;
    vec2 slant=(ray.xz*along)/max(.05,-ray.y);
    float down=0.,stride=deep*1.12/14.;
    for(int i=0;i<14;i++){
      if(sunk(spot+slant*down,deep)<=down)break;
      down+=stride;
    }
    // Around it the tarmac has cracked, and crumbs of it lie about.
    float around=length(spot/vec2(.38,.26));
    if(down==0.){
      float crack=abs(closeNoise(spot*13.)+.3*closeNoise(spot*37.)-.65);
      color*=1.-.5*(1.-smoothstep(.0,.035,crack))*(1.-smoothstep(1.2,2.1,around));
      float crumb=step(.86-.12*(1.-smoothstep(1.,1.7,around)),closeNoise(spot*83.))*(1.-smoothstep(1.5,2.3,around));
      color=mix(color,vec3(.5,.47,.43),.6*crumb);
      return;
    }
    float before=down-stride;
    for(int i=0;i<4;i++){
      float middle=.5*(before+down);
      if(sunk(spot+slant*middle,deep)<=middle)down=middle;else before=middle;
    }
    vec2 at=spot+slant*down;
    float here=sunk(at,deep);
    vec2 fall=vec2(sunk(at+vec2(.005,0.),deep)-here,sunk(at+vec2(0.,.005),deep)-here)/.005;
    vec2 toSun=(sun.xz*along)/sun.y;
    float open=1.;
    for(int i=1;i<9;i++){
      float up=down*float(i)/9.;
      open=min(open,1.-smoothstep(.0005,.004,down-up-sunk(at+toSun*up,deep)));
    }
    bump=open*clamp((1.+dot(fall,toSun))/sqrt(1.+dot(fall,fall)),.1,2.);
    // Its sides show the layer of tarmac cut through, its floor the crushed stone below that, with dust in it.
    float side=smoothstep(.5,1.3,length(fall));
    vec4 rubble=textureLod(roadMap,vec3(at*.47,0.),0.),dust=vec4(closeNoise(at*11.));
    bump*=clamp(1.-1.1*dot((rubble.gb-.5)*along,toSun),.25,1.7);
    vec3 bed=mix(vec3(.47,.45,.425)*(1.+1.3*(rubble.r-.5)),vec3(.52,.475,.42),smoothstep(.35,.75,dust.r+.4*(.6-rubble.a)));
    color=mix(bed,vec3(.3,.293,.285)*(1.+.9*(rubble.r-.5)),side)*(1.-.4*smoothstep(0.,deep,down));
    chips=vec4(.5);
  }
`;
