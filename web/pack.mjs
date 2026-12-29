// Packs the 3D models of a car for the website: node pack.mjs <models.json> <folder>
//
// `models.json` is what tools/models.py knows about the car: its `groups` say in `model` which .glb file each has, and
// `seen` how much one sees of each part on the car as it stands there. What makes up nearly all of that comes first.
// Into `folder` go the triangles of all parts at three levels of detail, for a viewer who is far away, nearer or
// close (far, mid, near), the edges to draw while the car is see-through (edges), each in a file for what comes first and
// one for what comes later, and shapes.json, which tells web/src/viewer/car/pack.ts where in these files everything is.

import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { gzipSync } from 'node:zlib';
import { MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';

/**
 * `error` is how far a level may be from the model, in metres, and `smooth` how much its directions count beside that.
 * `longest` is the longest side of a triangle: light and shadow are worked out at its corners. `coarse` is how many
 * steps of a place are too fine for the level, and `bits` how many a direction has for each of its two numbers.
 */
const LEVELS = [
  { name: 'far', error: 0.002, smooth: 0.05, longest: 0.15, coarse: 8, bits: 10, loose: true },
  { name: 'mid', error: 0.0006, smooth: 0.1, longest: 0.09, coarse: 4, bits: 10, loose: true },
  { name: 'near', error: 0.0001, smooth: 0.1, longest: 0.07, coarse: 1, bits: 11, loose: false },
];
const SHARES = ['first', 'later'];
const ENOUGH = 0.985; // of what one sees at once, that comes first: with as few corners as possible
const SMOOTHEST = 13; // bits of a direction on what shines
const SHINY = /^(paint|glass|chrome|mirror)/; // here one sees every dent in what they mirror
const CAREFUL = { smooth: 0.6, most: 0.0005 }; // so directions count for more there, and it is off by less, also at the gaps beside it
const LETTERING = { strokes: 0.003, error: 0.15 }; // with strokes narrower than this, in metres, a shape may only be off by that share of them, or one can't read it
const BEND = 0.1; // of that error may come from cutting flat faces into other triangles
const SHADE = 0.005; // metres, for what throws shadows
const EDGE = Math.cos((28 * Math.PI) / 180); // of the angle from which on two faces have an edge between them
const STEP = 0.00003; // metres between two places that can be told apart
const TEXELS = 4096; // of the pictures that the owner's photos make
const [FIXED, SEAM] = [1, 2]; // tell the simplifier that a corner has to stay, or that it is on a seam

await Promise.all([MeshoptEncoder.ready, MeshoptSimplifier.ready]);
const [listed, folder] = process.argv.slice(2);
const { groups, seen } = JSON.parse(await readFile(listed));
await mkdir(folder, { recursive: true });

const nodes = [];
const hinges = new Map();
const materials = [];
const finishes = new Map();
const shapes = [];
const drafts = []; // what goes into the files of each shape, by its level
const pieces = [];
const files = LEVELS.map(() => SHARES.map(() => ({ vertices: [], corners: [], count: 0 })));
const shade = SHARES.map(() => []);
const edges = SHARES.map(() => []);
let painted = false;

for (const group of groups) await addGroup(group);
const early = whatComesFirst();
shapes.forEach((shape, number) => putAway(shape, drafts[number], Number(!early.has(number))));

const width = painted ? 8 : 6; // whole numbers of two bytes for each corner
const levels = LEVELS.map(({ name, error }, level) => ({
  error,
  files: files[level].map(({ vertices, corners, count }, share) => {
    const all = new Int16Array(count * width);
    vertices.forEach(({ values, first }) => {
      for (let i = 0; i < values.length / 8; i++) for (let k = 0; k < width; k++) all[(first + i) * width + k] = values[i * 8 + k];
    });
    const parts = [MeshoptEncoder.encodeVertexBuffer(bytes(all), count, width * 2), packCorners(corners)];
    if (name === 'far') parts.push(packCorners(shade[share]));
    return { file: `${name}-${SHARES[share]}.mesh`, vertices: count, corners: corners.length, parts };
  }),
}));
const drawn = edges.map((ends, share) => ({ file: `edges-${SHARES[share]}.mesh`, ends: ends.length, parts: [MeshoptEncoder.encodeIndexSequence(bytes(Uint32Array.from(ends)), ends.length, 4)] }));
const written = [];
for (const file of [...levels.flatMap((level) => level.files), ...drawn]) {
  const packed = gzipSync(Buffer.concat(file.parts), { level: 9 });
  await writeFile(`${folder}/${file.file}`, packed);
  written.push(`${file.file} ${(packed.length / 1e6).toFixed(2)} MB`);
  file.size = packed.length; // as it is loaded, and then as it is unpacked
  file.bytes = file.parts.map(({ length }) => length);
  delete file.parts;
}
await writeFile(`${folder}/shapes.json`, JSON.stringify({ painted, levels, shade: { error: SHADE, corners: shade.map(({ length }) => length) }, edges: drawn, materials, nodes, shapes, pieces }));
for (const { files } of levels) console.log(files.map(({ file, vertices, corners }) => `${file}: ${thousands(corners / 3)} triangles, ${thousands(vertices)} corners`).join(', '));
console.log(written.join(', '));

/** `omit` leaves parts out, `take` takes only some and says what each of them is, and `belong` says which group a part is in, where a file has parts of several. */
async function addGroup({ id, model, omit = [], take, belong = {} }) {
  const { scene, read } = open(await readFile(model));
  const parents = new Map(scene.nodes.flatMap(({ children = [] }, i) => children.map((child) => [child, i])));
  const known = new Map(); // equal parts share their shape
  const grids = scene.meshes.map(({ primitives }) => gridOf(primitives.map(({ attributes }) => read(attributes.POSITION))));
  // Keep a part's children with it, including when their parent comes later in the file.
  const included = (i) => !omit.includes(scene.nodes[i].name) && (!parents.has(i) || included(parents.get(i)));
  const indicesByNode = new Map();
  scene.nodes.forEach(({ name, extras }, i) => {
    if (extras?.hinge) hinges.set(name, extras.hinge);
    if (take ? take[name] : included(i)) indicesByNode.set(i, nodes.length + indicesByNode.size);
  });
  for (const [i, index] of indicesByNode) {
    const node = scene.nodes[i];
    const part = take?.[node.name];
    const { hinge = hinges.get(part?.hinge), with: other } = node.extras ?? {};
    nodes.push({ name: part?.node ?? node.name, group: part?.group ?? belong[node.name] ?? id, ...(parents.has(i) && { parent: indicesByNode.get(parents.get(i)) }), ...placeOf(node), ...(hinge && { hinge }), ...(other && { with: other }) });
    for (const { attributes, indices, material } of scene.meshes[node.mesh]?.primitives ?? []) {
      // Comparison meshes are blue. Use the car's finishes when fitting them to the car.
      const about = part
        ? (finishes.get(`${part.group}:${part.material}`) ?? materials.findIndex((m) => m.name === part.material))
        : materialOf(scene.materials[material]);
      if (!part) finishes.set(`${id}:${materials[about].name}`, about);
      if (about < 0) throw new Error(`Unknown material for ${node.name}: ${part.material}`);
      const key = JSON.stringify([attributes, indices]);
      if (!known.has(key)) known.set(key, addShape(read(indices), read(attributes.POSITION), read(attributes.NORMAL), 'TEXCOORD_0' in attributes ? read(attributes.TEXCOORD_0) : null, materials[about], grids[node.mesh]));
      pieces.push([index, known.get(key), about]);
    }
  }
}

/**
 * What the shapes of one mesh have in common, so that no crack opens between them: the step of their places, and the
 * places where several of them meet.
 */
function gridOf(all) {
  let step = STEP;
  while (all.some((places) => Math.max(...roomOf(places).half) / step > 32000)) step *= 2;
  const owners = new Map();
  all.forEach((places, owner) => {
    for (let i = 0; i < places.length; i += 3) {
      const key = `${places[i]} ${places[i + 1]} ${places[i + 2]}`;
      const before = owners.get(key);
      owners.set(key, before === undefined || before === owner ? owner : -1);
    }
  });
  return { step, isShared: (x, y, z) => owners.get(`${x} ${y} ${z}`) === -1 };
}

/** Works out one shape at every level, and returns its number. */
function addShape(corners, places, directions, spots, { name, opacity }, { step, isShared }) {
  painted ||= spots !== null;
  const { middle: exact, half } = roomOf(places);
  const middle = exact.map((value) => Math.round(value / step / 8) * step * 8); // on the steps of all levels
  const fixed = new Uint8Array(places.length / 3).map((_, i) => (isShared(places[i * 3], places[i * 3 + 1], places[i * 3 + 2]) ? FIXED : 0));
  const scale = MeshoptSimplifier.getScale(places, 3) || 1;
  const indices = Uint32Array.from(corners);
  const short = (value) => Number(value.toFixed(7));
  const shape = { middle: middle.map(short), half: half.map((value) => short(value + 8 * step)), step };
  const shiny = SHINY.test(name);
  const wide = strokesOf(places, indices);
  drafts.push(LEVELS.map(({ error, smooth, longest, coarse, bits, loose }, level) => {
    const most = Math.min(error, wide < LETTERING.strokes ? wide * LETTERING.error : Infinity, shiny ? CAREFUL.most : Infinity);
    const thin = simplify({ indices, places, directions, spots, fixed }, most / scale, shiny ? CAREFUL.smooth : smooth, loose && !shiny);
    const fine = split(thin, longest, error * BEND);
    const { values, order, count } = quantize(fine, middle, step, coarse, shiny ? SMOOTHEST : bits);
    return {
      values,
      order,
      count,
      // What throws shadows is thinned once more, but keeps corners that the far level has.
      shade: level === 0 && opacity >= 1 ? shadeOf(values, order, step, scale) : [],
      edges: level === 1 ? edgesOf((i) => [values[i * 8], values[i * 8 + 1], values[i * 8 + 2]], count, order) : [],
    };
  }));
  return shapes.push(shape) - 1;
}

/**
 * The shapes that one can't do without at the first sight: those of the parts that take the most room in the picture for
 * their corners, until these make up nearly all of it. What is as clear as glass is all together, because of that what is
 * nearer has to be drawn later.
 */
function whatComesFirst() {
  const parts = new Map(); // by their names: how much one sees of each, its shapes, and how many corners these have
  const clear = new Set();
  for (const [node, shape, material] of pieces) {
    let owner = node; // what hangs on a part comes along with it
    while (seen && !(nameOf(owner) in seen) && nodes[owner].parent !== undefined) owner = nodes[owner].parent;
    const name = nameOf(owner);
    const part = parts.get(name) ?? parts.set(name, { room: seen?.[name] ?? 0, shapes: new Set(), corners: 0 }).get(name);
    part.shapes.add(shape);
    part.corners += drafts[shape][0].count;
    if (materials[material].opacity < 1) clear.add(shape);
  }
  if (!seen) return new Set(shapes.keys());
  const all = [...parts.values()].filter(({ room }) => room).sort((one, other) => other.room / other.corners - one.room / one.corners);
  const enough = ENOUGH * all.reduce((sum, { room }) => sum + room, 0);
  let sum = 0;
  return new Set([...clear, ...all.flatMap(({ room, shapes: own }) => ((sum += room) - room < enough ? [...own] : []))]);
}

function nameOf(node) {
  return `${nodes[node].group}:${nodes[node].name}`;
}

/** Puts a shape into the files, and says in it where it is there. */
function putAway(shape, draft, share) {
  shape.share = share;
  shape.levels = draft.map(({ values, order, count, shade: casting, edges: ends }, level) => {
    const file = files[level][share];
    const place = [file.count, count, file.corners.length, order.length];
    append(file.corners, order, file.count);
    file.vertices.push({ values, first: file.count });
    if (level === 0) shape.shade = append(shade[share], casting, file.count);
    if (level === 1) shape.edges = append(edges[share], ends, file.count);
    file.count += count;
    return place;
  });
}

/** Puts corners at the end of a list, counted from `first`, and returns where they are in it. */
function append(list, corners, first) {
  const place = [list.length, corners.length];
  for (const corner of corners) list.push(corner + first);
  return place;
}

function simplify({ indices, places, directions, spots, fixed }, error, smooth, loose) {
  if (!indices.length) return { indices, places, directions, spots };
  const flags = loose ? ['Permissive', 'Prune'] : [];
  if (!spots) {
    const [thin] = MeshoptSimplifier.simplifyWithAttributes(indices, places, 3, directions, 3, [smooth, smooth, smooth], fixed, 0, error, flags);
    return { indices: thin, places, directions, spots };
  }
  // Where the picture is cut the two sides must not run into each other, and it may move by two of its pixels.
  const both = new Float32Array((places.length / 3) * 5);
  for (let i = 0; i < places.length / 3; i++) both.set([directions[i * 3], directions[i * 3 + 1], directions[i * 3 + 2], spots[i * 2], spots[i * 2 + 1]], i * 5);
  const same = MeshoptSimplifier.generatePositionRemap(places, 3);
  const seams = new Uint8Array(places.length / 3);
  same.forEach((first, i) => {
    if (Math.abs(spots[first * 2] - spots[i * 2]) + Math.abs(spots[first * 2 + 1] - spots[i * 2 + 1]) > 0.5 / TEXELS) seams[first] = seams[i] = SEAM;
  });
  same.forEach((first, i) => (seams[i] = fixed[i] || seams[i] || seams[first]));
  const shift = (error * TEXELS) / 2;
  const [thin] = MeshoptSimplifier.simplifyWithAttributes(indices, places, 3, both, 5, [smooth, smooth, smooth, shift, shift], seams, 0, error, flags);
  return { indices: thin, places, directions, spots };
}

/**
 * Halves the sides of triangles that are too long, the longest first. The two triangles beside a side in a flat face
 * change it for the other way across, wherever that makes them less like splinters and moves the surface less than `bend`.
 */
function split({ indices, places, directions, spots }, longest, bend) {
  const known = new Map(); // corners by all that is known about them
  const list = [];
  const take = (i) => {
    const corner = { place: Array.from(places.subarray(i * 3, i * 3 + 3)), way: Array.from(directions.subarray(i * 3, i * 3 + 3)), spot: spots ? [spots[i * 2], spots[i * 2 + 1]] : [0, 0] };
    const key = [...corner.place, ...corner.way.map((value) => Math.round(value * 1000)), ...corner.spot].join();
    if (!known.has(key)) known.set(key, list.push(corner) - 1);
    return known.get(key);
  };
  // Side `h` runs from corner[h] to corner[next(h)] of its triangle, and other[h] is the same side in the triangle beside it.
  const corner = [];
  for (let i = 0; i < indices.length; i += 3) {
    const triangle = [take(indices[i]), take(indices[i + 1]), take(indices[i + 2])];
    if (new Set(triangle).size === 3) corner.push(...triangle);
  }
  const next = (h) => (h % 3 === 2 ? h - 2 : h + 1);
  const last = (h) => (h % 3 === 0 ? h + 2 : h - 1);
  const other = new Array(corner.length).fill(-1);
  const open = new Map();
  corner.forEach((from, h) => {
    const to = corner[next(h)];
    const back = open.get(`${to} ${from}`);
    if (back !== undefined) {
      [other[h], other[back]] = [back, h];
      open.delete(`${to} ${from}`);
    } else if (!open.has(`${from} ${to}`)) open.set(`${from} ${to}`, h);
  });
  const between = (a, b) => list[b].place.map((value, k) => value - list[a].place[k]);
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const length = (h) => Math.hypot(...between(corner[h], corner[next(h)]));
  const facing = (a, b, c) => cross(between(a, b), between(a, c));
  const join = (h, back) => {
    other[h] = back;
    if (back >= 0) other[back] = h;
  };
  const long = []; // a heap with the longest side on top
  const push = (h) => {
    const size = length(h);
    if (size <= longest) return;
    let i = long.push({ size, h, from: corner[h], to: corner[next(h)] }) - 1;
    while (i && long[(i - 1) >> 1].size < long[i].size) {
      [long[i], long[(i - 1) >> 1]] = [long[(i - 1) >> 1], long[i]];
      i = (i - 1) >> 1;
    }
  };
  const pop = () => {
    const [top] = long;
    const end = long.pop();
    if (long.length) {
      long[0] = end;
      for (let i = 0; ; ) {
        const [l, r] = [2 * i + 1, 2 * i + 2];
        const larger = r < long.length && long[r].size > long[l].size ? r : l;
        if (larger >= long.length || long[larger].size <= long[i].size) break;
        [long[i], long[larger]] = [long[larger], long[i]];
        i = larger;
      }
    }
    return top;
  };
  /** Takes the other way across two triangles, if they lie flat beside each other and are better for it. */
  const flip = (h, depth = 0) => {
    const back = other[h];
    if (back < 0 || depth > 40) return;
    const [a, b, c, d] = [corner[h], corner[next(h)], corner[last(h)], corner[last(back)]];
    if (c === d) return;
    const angle = (at, one, two) => {
      const [p, q] = [between(at, one), between(at, two)];
      return Math.atan2(Math.hypot(...cross(p, q)), dot(p, q));
    };
    if (angle(c, a, b) + angle(d, a, b) <= Math.PI + 1e-4) return;
    // Where the directions differ, other triangles would mirror the light differently.
    if ([b, c, d].some((other) => dot(list[a].way, list[other].way) < 0.99995)) return;
    const apart = cross(between(a, b), between(c, d));
    if (Math.abs(dot(between(a, c), apart)) > bend * Math.hypot(...apart)) return;
    const [one, two, first, second] = [facing(a, b, c), facing(b, a, d), facing(a, d, c), facing(d, b, c)];
    const flat = (p, q) => dot(p, q) > 0.9997 * Math.hypot(...p) * Math.hypot(...q);
    const whole = Math.hypot(...one) > Math.hypot(...two) ? one : two;
    if (!Math.hypot(...first) || !Math.hypot(...second) || !flat(first, whole) || !flat(second, whole) || (Math.hypot(...one) > 1e-9 && Math.hypot(...two) > 1e-9 && !flat(one, two))) return;
    // Triangle (a, b, c) becomes (a, d, c), and (b, a, d) becomes (d, b, c).
    const [bc, ca, ad, db] = [other[next(h)], other[last(h)], other[next(back)], other[last(back)]];
    const [t, u] = [h - (h % 3), back - (back % 3)];
    corner.splice(t, 3, a, d, c);
    corner.splice(u, 3, d, b, c);
    join(t, ad);
    join(t + 1, u + 2);
    join(t + 2, ca);
    join(u, db);
    join(u + 1, bc);
    push(t + 1);
    for (const side of [t, t + 2, u, u + 1]) {
      push(side);
      flip(side, depth + 1);
    }
  };
  const halve = (h) => {
    const [a, b] = [corner[h], corner[next(h)]];
    const mean = (what) => list[a][what].map((value, k) => (value + list[b][what][k]) / 2);
    const way = mean('way');
    const size = Math.hypot(...way) || 1;
    const middle = list.push({ place: mean('place'), way: way.map((value) => value / size), spot: mean('spot') }) - 1;
    const back = other[h];
    /** Cuts the triangle of a side from its middle to the corner across, and returns both halves of the side. */
    const cut = (side) => {
      const [to, across] = [corner[next(side)], corner[last(side)]];
      const beyond = other[next(side)];
      const fresh = corner.length;
      corner.push(middle, to, across);
      other.push(-1, -1, -1);
      corner[next(side)] = middle;
      join(fresh + 1, beyond);
      join(fresh + 2, next(side));
      return [side, fresh];
    };
    const [near, far] = cut(h);
    const sides = [near, far, last(near), next(far), next(near)];
    if (back >= 0) {
      const [farBack, nearBack] = cut(back);
      join(near, nearBack);
      join(far, farBack);
      sides.push(last(farBack), next(nearBack), next(farBack));
    }
    sides.forEach(push);
    for (const side of sides) flip(side);
  };
  for (let h = 0; h < corner.length; h++) flip(h);
  long.length = 0;
  for (let h = 0; h < corner.length; h++) if (other[h] < h) push(h);
  while (long.length) {
    const { h, from, to } = pop();
    if (corner[h] === from && corner[next(h)] === to) halve(h);
  }
  const triangles = [];
  for (let i = 0; i < corner.length; i += 3) triangles.push(corner.slice(i, i + 3));
  return { list, triangles };
}

/** Rounds everything to whole numbers of two bytes: the place, room for the number of the piece, the direction and the spot in the picture. */
function quantize({ list, triangles }, middle, step, coarse, bits) {
  const known = new Map();
  const values = [];
  const number = list.map(({ place, way, spot }) => {
    const row = [...place.map((value, k) => Math.round((value - middle[k]) / step / coarse) * coarse), 0, ...fold(way, bits), ...spot.map((value) => Math.round(value * 32767))];
    const key = row.join();
    if (!known.has(key)) {
      known.set(key, known.size);
      values.push(...row);
    }
    return known.get(key);
  });
  const whole = triangles.map((triangle) => triangle.map((corner) => number[corner])).filter(([a, b, c]) => a !== b && b !== c && c !== a);
  const order = Uint32Array.from(whole.flat());
  if (!order.length) return { values: new Int16Array(0), order, count: 0 };
  const [places, count] = MeshoptEncoder.reorderMesh(order, true, true);
  const sorted = new Int16Array(count * 8);
  places.forEach((to, from) => to < count && sorted.set(values.slice(from * 8, from * 8 + 8), to * 8));
  return { values: sorted, order, count };
}

/** A direction as a spot on a square, which is folded from an octahedron. */
function fold([x, y, z], bits) {
  const size = Math.abs(x) + Math.abs(y) + Math.abs(z) || 1;
  let [u, v] = [x / size, y / size];
  if (z < 0) [u, v] = [(1 - Math.abs(v)) * (u < 0 ? -1 : 1), (1 - Math.abs(u)) * (v < 0 ? -1 : 1)];
  const step = 2 ** (16 - bits);
  // Straight up is 1, and one step more would be straight down.
  return [u, v].map((value) => Math.max(-32767, Math.min(32767, Math.round((value * 32767) / step) * step)));
}

/** The triangles that throw shadows, as corners of these. */
function shadeOf(values, order, step, scale) {
  if (!order.length) return [];
  const places = new Float32Array((values.length / 8) * 3);
  for (let i = 0; i < values.length / 8; i++) for (let k = 0; k < 3; k++) places[i * 3 + k] = values[i * 8 + k] * step;
  const same = MeshoptSimplifier.generatePositionRemap(places, 3);
  const [thin] = MeshoptSimplifier.simplify(order.map((corner) => same[corner]), places, 3, 0, SHADE / scale, ['Permissive', 'Prune']);
  return Array.from(thin);
}

/** How wide the strokes of a shape are, in metres, if it is made of strokes: twice its area for each metre of its edges. */
function strokesOf(places, indices) {
  const place = (i) => [places[i * 3], places[i * 3 + 1], places[i * 3 + 2]];
  const between = (from, to) => place(to).map((value, k) => value - place(from)[k]);
  const ends = edgesOf(place, places.length / 3, indices);
  let [area, length] = [0, 0];
  for (let i = 0; i < indices.length; i += 3) area += Math.hypot(...cross(between(indices[i], indices[i + 1]), between(indices[i], indices[i + 2]))) / 2;
  for (let i = 0; i < ends.length; i += 2) length += Math.hypot(...between(ends[i], ends[i + 1]));
  return length ? (2 * area) / length : Infinity;
}

/** Pairs of corners with a sharp edge between them, or the end of a sheet. */
function edgesOf(place, many, order) {
  const known = new Map();
  const same = Array.from({ length: many }, (_, i) => {
    const key = place(i).join();
    if (!known.has(key)) known.set(key, i);
    return known.get(key);
  });
  const sides = new Map();
  const found = [];
  for (let i = 0; i < order.length; i += 3) {
    const corners = [same[order[i]], same[order[i + 1]], same[order[i + 2]]];
    const [a, b, c] = corners.map(place);
    const way = cross(b.map((value, k) => value - a[k]), c.map((value, k) => value - a[k]));
    const size = Math.hypot(...way);
    if (!size) continue;
    corners.forEach((from, k) => {
      const to = corners[(k + 1) % 3];
      const key = from < to ? `${from} ${to}` : `${to} ${from}`;
      const other = sides.get(key);
      if (!other) sides.set(key, { ends: [from, to], way: way.map((value) => value / size) });
      else if (other.way) {
        if (other.way.reduce((sum, value, n) => sum + (value * way[n]) / size, 0) < EDGE) found.push(...other.ends);
        other.way = null;
      }
    });
  }
  for (const { ends, way } of sides.values()) if (way) found.push(...ends);
  return found;
}

function cross([a, b, c], [x, y, z]) {
  return [b * z - c * y, c * x - a * z, a * y - b * x];
}

function roomOf(places) {
  const [low, high] = [[Infinity, Infinity, Infinity], [-Infinity, -Infinity, -Infinity]];
  for (let i = 0; i < places.length; i++) {
    low[i % 3] = Math.min(low[i % 3], places[i]);
    high[i % 3] = Math.max(high[i % 3], places[i]);
  }
  return { middle: low.map((value, k) => (value + high[k]) / 2), half: low.map((value, k) => (high[k] - value) / 2) };
}

/** Where a node is, seen from the one that it hangs on. */
function placeOf({ translation, rotation, scale, matrix, name }) {
  if (!matrix) return { ...(translation && { at: translation }), ...(rotation && { turn: rotation }), ...(scale && { size: scale }) };
  const [a, b, c] = [0, 4, 8].map((i) => matrix.slice(i, i + 3));
  if ([a, b, c].some((column) => Math.abs(Math.hypot(...column) - 1) > 1e-3) || cross(a, b).some((value, k) => Math.abs(value - c[k]) > 1e-3)) throw new Error(`${name} is mirrored or has a size of its own`);
  // From the columns of a turn to its quaternion
  const w = Math.sqrt(Math.max(0, 1 + a[0] + b[1] + c[2])) / 2;
  const [x, y, z] = [[a[0], -b[1], -c[2], b[2] - c[1]], [-a[0], b[1], -c[2], c[0] - a[2]], [-a[0], -b[1], c[2], a[1] - b[0]]].map(([p, q, r, sign]) => (Math.sqrt(Math.max(0, 1 + p + q + r)) / 2) * (sign < 0 ? -1 : 1));
  return { at: matrix.slice(12, 15), turn: [x, y, z, w] };
}

function materialOf({ name, pbrMetallicRoughness: { baseColorFactor: [r, g, b, opacity] = [1, 1, 1, 1] } = {} }) {
  const color = [r, g, b].map((value) => Number(value.toFixed(5)));
  const known = materials.findIndex((other) => other.name === name && other.color.join() === color.join() && other.opacity === opacity);
  return known >= 0 ? known : materials.push({ name, color, opacity }) - 1;
}

function open(file) {
  const length = file.readUInt32LE(12);
  const scene = JSON.parse(file.subarray(20, 20 + length));
  const binary = file.subarray(28 + length);
  const read = (number) => {
    const { bufferView, byteOffset = 0, count, type, componentType } = scene.accessors[number];
    const Kind = { 5126: Float32Array, 5125: Uint32Array, 5123: Uint16Array }[componentType];
    const start = (scene.bufferViews[bufferView].byteOffset ?? 0) + byteOffset;
    const values = count * { SCALAR: 1, VEC2: 2, VEC3: 3 }[type];
    return new Kind(new Uint8Array(binary.subarray(start, start + values * Kind.BYTES_PER_ELEMENT)).buffer);
  };
  return { scene, read };
}

function packCorners(corners) {
  return MeshoptEncoder.encodeIndexBuffer(bytes(Uint32Array.from(corners)), corners.length, 4);
}

function bytes({ buffer, byteOffset, byteLength }) {
  return new Uint8Array(buffer, byteOffset, byteLength);
}

function thousands(count) {
  return `${Math.round(count / 1000)}k`;
}
