// Estimated late spring sizes and colours. Every spray grows from the foot recorded by countryside.
import { scenerySurface, type Point, type Tile } from '../scenery';

export const plants = {
  oat: { height: 1, span: .43 },
  thistle: { height: 1.31, span: .73 },
  echium: { height: .79, span: .48 },
  mustard: { height: 1.08, span: .45 },
  plume: { height: 1.81, span: .84 },
};
export type Plant = keyof typeof plants;

function from([x, y, z]: Point, angle: number, reach: number, rise = 0): Point {
  return [x + reach * Math.cos(angle), y + reach * Math.sin(angle), z + rise];
}

function between(a: Point, b: Point, t: number): Point {
  return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
}

export function flowers(tile: Tile, foot: Point, height: number, kind: Plant, random: () => number) {
  const age = random();
  const turn = random() * 6.28;
  const size = Math.sqrt(height / plants[kind].height);
  const dry = kind === 'oat' || age > .87;
  const green = dry ? 0x9d894f : kind === 'thistle' ? 0x63703d : kind === 'echium' ? 0x506a39 : 0x717a37;
  const stem = dry ? 0xc6af73 : 0x8a8e49;
  const light = .83 + .35 * random();
  // The last coordinate tells the leaf shader which outline to follow.
  function face(points: Point[], color: number, shade: number, part = 0) {
    tile.face(points, color, shade * light, scenerySurface.HERB, part);
  }
  // Two tapering faces meet along a culm. Side branches and awns only need one.
  function strip(a: Point, b: Point, width: number, tip: number, angle: number, color: number, shade = 1, part = 0) {
    face([from(a, angle, -width), from(a, angle, width), from(b, angle, tip), from(b, angle, -tip)], color, shade, part);
  }
  function stalk(a: Point, b: Point, width: number) {
    strip(a, b, width, width * .68, turn, stem, .74);
    if (!tile.phone) strip(a, b, width, width * .68, turn + 1.57, stem, .98);
  }
  function leaf(base: Point, angle: number, length: number, width: number, rise: number, prickly = false) {
    const side = angle + Math.PI / 2;
    const ridge = from(base, angle, length * .51, length * .31 + rise * .56);
    const tip = from(base, angle + .19, length, rise);
    const near = from(ridge, side, -width, -width * .45);
    const far = from(ridge, side, width, -width * .36);
    const root = width * .81;
    const end = width * .68;
    face([from(base, side, -root), from(base, side, root), far, near], green, .83, prickly ? 3 : 1);
    face([near, far, from(tip, side, end), from(tip, side, -end)], green, .87 + random() * .26, prickly ? 4 : 2);
    if (!prickly || tile.phone) return;
    for (const sign of [-1, 1]) {
      const edge = sign < 0 ? near : far;
      const spine = from(edge, side, width * sign * .77, width * .31);
      face([between(base, edge, .49), spine, between(edge, tip, .38), ridge], green, .91);
      strip(spine, from(spine, side, width * sign * .41, .023), .0022, 0, angle, 0xd5cb8b);
    }
  }
  function oat(top: Point, direction: number) {
    // Paired grains nod below fine divergent branches. The long awns point back out.
    const elbow = from(top, direction, .061 * size, -.048 * size);
    strip(top, elbow, .0017, .0011, direction + 1.57, stem);
    for (let j = 0; j < (tile.phone ? 1 : 2); j++) {
      const angle = direction + j * 1.9;
      const point = from(elbow, angle, .016 * size, -(.029 + random() * .017) * size);
      const side = angle + 1.57;
      const width = .0064 * size;
      face([from(elbow, side, -width), from(elbow, side, width), from(point, side, width), from(point, side, -width)],
        j ? 0xb97f42 : 0xe2c582, 1.05, 8);
      strip(between(elbow, point, .53), from(point, angle, .022, -.031), .0012, 0, side, 0xf6dfa6);
    }
  }
  function thistle(top: Point, angle: number) {
    // A scaly involucre, pale hooked bracts and a brush of tubular florets.
    const cup = from(top, angle, 0, .038 * size);
    const purple = dry ? 0xad8158 : age < .37 ? 0xa03c77 : 0x922c6b;
    const crown = from(cup, angle, 0, .041 * size);
    strip(cup, crown, .026 * size, .02 * size, angle, purple, .89, 7);
    strip(cup, crown, .026 * size, .02 * size, angle + 1.57, purple, .98, 7);
    const count = tile.phone ? 5 : 10;
    for (let i = 0; i < count; i++) {
      const direction = angle + i * 6.28 / count;
      const edge = from(top, direction, .031 * size, .025 * size);
      const neck = from(cup, direction, .022 * size);
      strip(top, edge, .003, .015 * size, direction + 1.57, 0x49512a, .82);
      strip(edge, neck, .015 * size, .01 * size, direction + 1.57, green);
      const end = from(cup, direction, (.023 + random() * .013) * size, (.016 + random() * .033) * size);
      strip(neck, end, .014 * size, .011 * size, direction + 1.57, i % 3 ? purple : dry ? 0xe5d4ad : 0xd572a7, 1.07, 7);
      if (!tile.phone) strip(edge, from(edge, direction, .014, .017), .005, 0, direction + 1.57, 0xad9d56);
    }
  }
  function spire(bottom: Point, top: Point, angle: number) {
    const violet = kind === 'echium';
    const flowers = tile.phone ? 4 : violet ? 9 : 7;
    for (let i = 0; i < flowers; i++) {
      const k = i / flowers;
      const direction = angle + i * 2.4;
      const start = between(bottom, top, k);
      const bud = from(start, direction, (violet ? .025 : .062) * size * (1.19 - k), .018);
      const side = direction + 1.57;
      strip(start, bud, .0027, .002, side, green);
      if (k > .76 || dry) {
        strip(bud, from(bud, direction, .005, .015), .005, .001, side, dry ? 0xb59950 : 0xa4a838);
        continue;
      }
      if (violet) {
        const throat = from(bud, direction, .028 * size, .017);
        strip(bud, throat, .006, .017 * size, side, i % 3 ? 0x58459f : 0x97548e);
        const radius = .021 * size;
        const lower = from(throat, direction, .008, -radius);
        const upper = from(throat, direction, -.008, radius);
        face([from(lower, side, -radius), from(lower, side, radius), from(upper, side, radius), from(upper, side, -radius)],
          i % 2 ? 0x7458c2 : 0x593ead, 1.04, 6);
        if (!tile.phone) strip(throat, from(throat, direction, .018, .011), .0013, .0005, side, 0xf2c9d7);
      } else {
        // The pale lower petals in an open cross show through the younger yellow ones.
        for (let j = 0; j < 4; j++) {
          const a = direction + j * 1.57;
          const tip = from(bud, a, .016 * size, j === 1 ? .012 : .008);
          face([from(bud, a + 1.57, -.004), from(bud, a + 1.57, .004), from(tip, a + 1.57, .011),
            from(tip, a + 1.57, -.011)], j % 2 ? 0xffdf46 : 0xf6bd16, j < 2 ? 1 : 1.13, 5);
        }
      }
    }
  }
  function plume(base: Point, top: Point, angle: number) {
    const sprays = tile.phone ? 10 : 26;
    for (let j = 0; j < sprays; j++) {
      const k = j / sprays;
      const direction = angle + j * 2.4;
      const reach = .078 * size * (1.17 - k) * (.51 + .67 * random());
      const start = between(base, top, k);
      const tip = from(start, direction, reach, (.057 + .091 * random()) * size);
      const fluff = between(start, tip, .53);
      const pale = j % 3 ? 0xe1cda2 : 0xffefcf;
      const width = .023 * size;
      const side = direction + 1.57;
      strip(start, tip, .59 * width, width, side, pale, .67 + .33 * k, 9);
      if (!tile.phone) {
        strip(fluff, from(tip, direction, .019, .018), .0017, 0, side, pale);
        strip(fluff, from(tip, side, -.016, .007), .0014, 0, direction, pale, .81);
      }
    }
  }

  const root = from(foot, turn, 0, -.067);
  const fan = kind === 'plume' ? 18 : kind === 'thistle' ? 9 : 6;
  for (let i = 0; i < (tile.phone ? fan / 2 : fan); i++) {
    const length = size * (.17 + .2 * random()) * (kind === 'plume' ? 1.58 : 1);
    const width = (kind === 'thistle' ? .069 : kind === 'oat' ? .009 : .027) * size;
    leaf(foot, turn + i * 2.4, length, width, length * (.23 + .53 * random()), kind === 'thistle');
  }
  const shoots = tile.phone ? 1 : kind === 'thistle' ? 1 : kind === 'plume' ? 2 : 3;
  for (let i = 0; i < shoots; i++) {
    const angle = turn + i * 2.4;
    const high = height * (i ? .53 + .4 * random() : 1);
    const joint = from(root, angle, high * (i ? .11 : .06), high * .62);
    const tip = from(joint, angle + .28, high * (.04 + .17 * random()), high * .38);
    const width = (kind === 'thistle' ? .011 : kind === 'plume' ? .006 : .0045) * size;
    stalk(root, joint, width);
    stalk(joint, tip, width * .72);
    if (kind === 'plume') {
      plume(between(joint, tip, .47), tip, angle);
      continue;
    }
    for (let j = 1; j <= 4; j++) {
      const base = between(root, joint, j * .24);
      const reach = size * (.27 - .037 * j);
      leaf(base, angle + j * 2.4, reach, kind === 'oat' ? .009 : reach * .18, reach * (.62 - random()), kind === 'thistle');
    }
    if (kind === 'oat') {
      for (let j = 0; j < 7; j++) oat(between(joint, tip, .28 + .12 * j), angle + j * 2.4);
    } else if (kind === 'thistle') {
      thistle(tip, angle);
      if (!tile.phone && age > .3) {
        const next = from(joint, angle + 2.65, size * .19, high * .25);
        stalk(joint, next, width * .53);
        thistle(next, angle + 2.65);
      }
    } else {
      spire(between(joint, tip, .43), tip, angle);
    }
  }
}
