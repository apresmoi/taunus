// The whole car: puts its parts, the camera, the diagnosis and the controls together.

import { type Box3, MathUtils, Sphere, Vector3 } from 'three';
import { loadAlignment } from './alignment';
import { circuitView, loadCircuits, nodesOf, type Step } from './circuits';
import { openBooksOverPage } from './book-sheet';
import type { Unit } from './apart';
import type { Assembly } from './assemblies';
import { type CarPart, CarScene, type Group } from './car-scene';
import { CarUi } from './car-ui';
import { makeButton } from './dom';
import { type Finding, Guide, type GuidePart, Results } from './guide';
import { GuidePanel } from './guide-panel';
import { here, PARTS } from './here';
import { listen } from './input';
import { Labels } from './labels';
import { type Mark, Marks } from './marks';
import { Orbit, type Side } from './orbit';
import { Overlay } from './overlay';
import { type Action, PartCard, type PartInfo } from './part-card';
import { Pointed } from './pointed';
import { Search } from './search';
import { Shop } from './shop';
import { SYSTEMS } from './systems';
import { Tags } from './tags';
import { find } from './ui';

const { degToRad } = MathUtils;

// The opening view: from the front, on the driver's side.
const HOME = { center: new Vector3(0, 0.6, 0), radius: { wide: 1.75, tall: 2.25 }, azimuth: degToRad(38), polar: degToRad(74) };
const CONNECTED = 6; // neighbours of a part to name on its card
const HIDDEN_PART = 0.16; // metres to show around something that has no model
const SURROUNDINGS = 0.3; // metres to show at least around a part that is under suspicion
const NEIGHBOURHOOD = 0.6; // metres to show around something seen in the photos, to tell where on the car it is
const BAY_FLOOR = 0.45; // metres above the road; lower parts of the engine bay are seen better from below
const GROUP_SIZE = 1.1; // how much of the view the ball around a whole group fills; the ball is a loose fit
const CALM = 220; // milliseconds without a movement, after which the names are put in place anew
const CRANKING = 150; // degrees per second that the engine runs at here, slow enough to follow
const GEARBOX = ['input-shaft', 'gearbox-case', 'main-shaft']; // the parts to look at for the gears
const TURNING = ['Clutch and gearbox', 'Drive to the rear wheels']; // areas of the guide that this helps to understand
const FROM_THE_SIDE: Side = { azimuth: degToRad(72), polar: degToRad(74) };

const SIZES: Record<string, string> = {
  manual: 'True to size, from the workshop manual',
  catalogue: 'True to size, from the parts catalogue',
  scan: 'Measured on your car',
  drawing: "Proportions from Ford's drawing",
  estimated: 'Size estimated',
};

const files = import.meta.env.BASE_URL;
const ui = new CarUi();
if (here.books) openBooksOverPage(files);

let scene: CarScene | undefined;
try {
  scene = new CarScene(ui.canvas);
} catch (error) {
  console.error(error);
  ui.fail('This browser could not start 3D graphics (WebGL).');
}
if (scene) {
  start(scene).catch((error) => {
    console.error(error);
    ui.fail('The car could not be loaded.');
  });
}

async function start(scene: CarScene) {
  const [guide, shop, search, alignment, circuits] = await Promise.all([
    Guide.load(`${files}guide/`),
    Shop.load(`${files}shop/`),
    Search.load(`${files}search/`),
    loadAlignment(`${files}alignment/`),
    loadCircuits(`${files}circuits/`),
    scene.load(files, PARTS, (loaded, total) => ui.showProgress(loaded, total)),
  ]);
  const camera = new Orbit(scene.camera, (x, y) => scene.pick(x, y)?.point ?? null, HOME);
  let redraw = true;

  const tags = new Tags(ui.tags, scene.camera, scene);
  const marks = new Marks<CarPart>(scene, tags, () => (redraw = true));

  /** The part of the guide that a part of the model is about. */
  const guideFor = (part: CarPart) => guide.parts.find((other) => isSame(other, part));
  const spotOf = (part: CarPart) => scene.ballOf(part).center;
  const markOf = (parts: CarPart[], name: string): Mark<CarPart> => ({
    name,
    spot: spotOf(parts[0]),
    kind: 'part',
    parts,
  });

  // Moving around

  const pointed = new Pointed(ui.canvas, (x, y) => {
    const part = scene.pick(x, y)?.part;
    return part ? [part.name, part.es] : null;
  });
  listen(ui.canvas, camera, {
    onTap: (x, y) => tapPart(scene.pick(x, y)?.part ?? null),
    onDoubleTap: (x, y) => {
      const seen = scene.pick(x, y);
      if (seen) showPart(seen.part);
    },
    onHover: (x, y) => pointed.moveTo(x, y),
  });
  ui.onReset = () => {
    ui.runEngine(false);
    ui.assemble();
    ui.takeSingly(false);
    ui.onPutBack(true);
    ui.shutAll();
    ui.hideSystems();
    camera.reset();
  };

  // Parts

  const card = new PartCard(ui.side.card, guide, shop, search);
  const showPart = (part: CarPart) => {
    const { center, radius } = scene.ballOf(part);
    camera.showBall(center, radius);
  };
  /** What there is to see inside the car. As long as there is something, everything around it is glass. */
  const inside = new Set<'part' | 'systems'>();
  const lookInside = (at: 'part' | 'systems', on: boolean) => {
    const before = inside.size;
    if (on) inside.add(at);
    else inside.delete(at);
    if (Boolean(before) === inside.size > 0) return;
    ui.chooseBody(inside.size ? 'glass' : 'solid');
    scene.setOnlyLit(inside.size > 0);
  };
  /** Goes to parts that were asked for by their name, which can be anywhere in the car. */
  const reveal = (parts: CarPart[]) => {
    lookInside('part', false);
    camera.showBall(...ballAround(parts));
    lookInside('part', !parts.some((part) => scene.isInSight(part, camera.eye)));
  };
  const choosePart = (part: CarPart | null) => {
    lookInside('part', false);
    marks.set('chosen', part ? [markOf([part], part.name)] : []);
    ui.side.markPart(part ? kinds.findIndex(({ parts }) => parts.includes(part)) : -1);
    if (part) card.show(describe(part, guideFor(part)), actionsFor(part, () => choosePart(part)), connectedWith(part));
    else card.show(null);
  };
  const connectedWith = (part: CarPart): Action[] =>
    scene.connectedTo(part).slice(0, CONNECTED).map((other) => ({
      name: other.name,
      run: () => {
        choosePart(other);
        if (!scene.isInSight(other, scene.camera.position)) reveal([other]);
      },
    }));
  card.onClose = () => choosePart(null);

  // Opening things, and taking off single parts

  ui.listOpenings(scene.openings);
  ui.onOpen = (id, open) => {
    scene.setOpen(id, open);
    redraw = true;
  };
  /** What has been taken off by itself, the last thing at the end. */
  const off: (CarPart | Assembly)[] = [];
  const setLoose = (what: CarPart | Assembly, loose: boolean) => {
    scene.setLoose(what, loose);
    if (off.includes(what)) off.splice(off.indexOf(what), 1);
    if (loose) off.push(what);
    const last = off.at(-1);
    ui.showLoose(off.length, last?.name, last && ('node' in last ? 'Click it again to put it back.' : 'Click it again to take it further apart.'));
    redraw = true;
  };
  ui.showLoose(0);
  let singly = false;
  ui.onSingle = (on) => {
    singly = on;
    if (on) choosePart(null);
  };
  ui.onPutBack = (all) => {
    for (const what of all ? [...off] : off.slice(-1)) setLoose(what, false);
  };
  ui.onAside = (hidden) => {
    scene.hideLoose(hidden);
    redraw = true;
  };
  /** Clicked on the model, or on its name. */
  const tapPart = (part: CarPart | null) => {
    if (!singly && part && overlay?.showAbout(part)) return;
    if (!singly) return choosePart(part);
    if (!part) return;
    const what = scene.isLoose(part) ? part : scene.nextOff(part);
    setLoose(what, !scene.isLoose(what));
  };
  /** What can be done with a part, for its card. `refresh` shows the card anew. */
  const actionsFor = (part: CarPart, refresh: () => void): Action[] => {
    const what = scene.isLoose(part) ? part : scene.nextOff(part);
    const loose = scene.isLoose(what);
    const name = 'node' in what ? '' : `: ${what.name}`;
    const actions = [{ name: `${loose ? 'Put back' : 'Take off'}${name}`, run: () => (setLoose(what, !loose), refresh()) }];
    const opening = scene.openingOf(part);
    if (opening) {
      const open = scene.isOpen(opening.id);
      actions.push({ name: `${open ? 'Shut' : 'Open'}: ${opening.name}`, run: () => (ui.open(opening.id, !open), refresh()) });
    }
    return actions;
  };

  // The systems of the car

  ui.listSystems(SYSTEMS);
  ui.onSystems = (systems) => {
    scene.setSystems(systems);
    lookInside('systems', systems.length > 0);
    redraw = true;
  };

  // Where to look from

  const from = (azimuth: number, polar: number) => () => camera.lookFrom({ azimuth: degToRad(azimuth), polar: degToRad(polar) });
  const near = (center: [number, number, number], radius: number, azimuth: number, polar: number, opening?: string) => () => {
    if (!inside.size) ui.chooseBody('solid');
    if (opening) ui.open(opening, true);
    camera.showBall(new Vector3(...center), radius, 0.85, { azimuth: degToRad(azimuth), polar: degToRad(polar) });
  };
  ui.listViews([
    { name: 'Front', go: from(0, 82) },
    { name: 'Rear', go: from(180, 80) },
    { name: "Driver's side", go: from(90, 84) },
    { name: "Passenger's side", go: from(-90, 84) },
    { name: 'From above', go: from(90, 3) },
    { name: 'From below', go: from(90, 177) },
    { name: 'Under the engine', go: near([0, 0.3, 1.2], 0.75, 14, 152) },
    { name: 'Under the rear axle', go: near([0, 0.35, -1.25], 0.8, 166, 148) },
    { name: 'Engine', go: near([0, 0.72, 1.3], 0.7, 14, 40, 'hood') },
    { name: 'Cabin', go: near([0.15, 0.72, -0.1], 0.62, 112, 64, 'driver-door') },
    { name: 'Boot', go: near([0, 0.6, -1.7], 0.7, 180, 52, 'boot') },
  ]);

  // Names

  const labels = new Labels<CarPart>(find('#names'), scene.camera);
  let labelled = false;
  let moved = 0; // when the picture last changed
  let due = false; // whether the names don't fit the picture any more
  labels.onChoose = (part) => tapPart(part);
  ui.onLabels = (on) => {
    labelled = due = on;
    if (!on) labels.clear();
    redraw = true;
  };

  // Equal parts, such as the four pistons, take one line in the list.
  const lists = scene.groups.map(({ title, parts }) => ({ title, kinds: groupEqual(parts) }));
  const kinds = lists.flatMap((list) => list.kinds);
  ui.side.listParts(lists.map(({ title, kinds }) => ({ title, names: kinds.map(({ name }) => name), spanish: kinds.map(({ parts }) => parts[0].es) })));
  ui.side.onPart = (index) => {
    const { name, parts } = kinds[index];
    marks.set('chosen', [markOf(parts, name)]);
    ui.side.markPart(index);
    const show = () => card.show(describe({ ...parts[0], name }, guideFor(parts[0])), actionsFor(parts[0], show), connectedWith(parts[0]));
    show();
    reveal(parts);
  };
  ui.side.onPartHover = (index) => marks.set('pointed', index === null ? [] : [markOf(kinds[index].parts, kinds[index].name)]);
  let chosenGroup: Group | null = null;
  const chooseGroup = (group: Group | null) => {
    chosenGroup = group;
    alone = null;
    scene.setUnit(null);
    scene.setFocus(group);
    choosePart(null);
    if (group) camera.showWhole(...ballAround(group.parts), GROUP_SIZE);
    else camera.reset();
    showDiagram();
    redraw = true;
  };
  ui.side.onGroup = (index) => chooseGroup(index === null ? null : scene.groups[index]);

  // Diagnosis

  const diagnosis = new GuidePanel(ui.side.panel, guide, new Results());
  ui.side.offer('guide', guide.problems.length > 0);
  const marksFor = (part: GuidePart): Mark<CarPart>[] => {
    const parts = scene.groups.flatMap((group) => group.parts.filter((other) => isSame(part, other)));
    if (parts.length) return [markOf(parts, part.name)];
    return part.place ? [{ name: part.name, spot: new Vector3(...part.place), kind: 'part', parts: [] }] : [];
  };
  /** A part or a wire that the current passes in a circuit. */
  const showStep = (step: Step) => {
    const parts = scene.partsNamed(nodesOf(step));
    const found = step.part ? marksFor(guide.part(step.part)) : parts.length ? [markOf(parts, step.name ?? 'The wire runs here')] : [];
    marks.set('step', found);
    if (found.length) camera.showBall(found[0].spot, found[0].parts.length ? Math.max(ballAround(found[0].parts)[1], SURROUNDINGS) : HIDDEN_PART);
  };
  const places = { nameOf: (part: string) => guide.part(part).name, show: showStep };
  diagnosis.backgroundOf = ({ id }) => circuits.filter(({ problems }) => problems.includes(id)).map((circuit) => circuitView(circuit, places));
  diagnosis.onSuspects = (suspects, current) => {
    marks.set('step', []);
    // They are mostly behind the bodywork, and behind each other.
    ui.chooseBody(suspects.length ? 'glass' : 'solid');
    scene.setOnlyLit(suspects.length > 0);
    marks.set('suspects', suspects.flatMap((part) => marksFor(part).map((mark) => ({ ...mark, kind: part === current ? 'part' : 'suspect' }))));
    const [mark] = current ? marksFor(current) : [];
    if (mark) {
      const radius = mark.parts.length ? scene.ballOf(mark.parts[0]).radius : HIDDEN_PART;
      camera.showBall(mark.spot, Math.max(radius, SURROUNDINGS));
      return;
    }
    // All of them, before one is looked at
    const [first, ...others] = suspects.flatMap(marksFor).map(({ spot, parts }) => (parts.length ? scene.ballOf(parts[0]) : new Sphere(spot, HIDDEN_PART)));
    if (current || !first) return;
    for (const ball of others) first.union(ball);
    camera.showBall(first.center, Math.max(first.radius, NEIGHBOURHOOD));
  };
  diagnosis.onFinding = (finding) => {
    const spot = finding?.place && new Vector3(...finding.place);
    marks.set('finding', finding && spot ? [{ name: finding.title, spot, kind: 'part', parts: [] }] : []);
    if (!finding || !spot) {
      ui.open('hood', false);
      return;
    }
    const view = viewOf(finding, spot);
    ui.chooseBody(view.through ? 'glass' : 'solid');
    ui.open('hood', view.hood);
    camera.showBall(spot, NEIGHBOURHOOD, 1, view);
  };
  diagnosis.onList = () => camera.reset();
  diagnosis.onPart = (part) => card.show(part);
  diagnosis.extraFor = ({ area }) => {
    if (!scene.canRun || !TURNING.includes(area)) return null;
    return makeButton('listen', () => {
      marks.set('suspects', []);
      ui.runEngine(true);
      ui.onGear('1');
    }, 'Watch what turns in each gear');
  };
  card.onProblem = (problem) => {
    ui.side.show('guide');
    card.show(null);
    diagnosis.showProblem(problem);
  };

  /** Follows an address such as car.html#problem=rough-idle or car.html#part=carburettor. */
  const followAddress = () => {
    const wanted = new URLSearchParams(location.hash.slice(1));
    const problem = guide.problems.find(({ id }) => id === wanted.get('problem'));
    const part = guide.parts.find(({ id }) => id === wanted.get('part'));
    if (problem) card.onProblem?.(problem);
    if (!part) return;
    const found = marksFor(part);
    marks.set('chosen', found);
    card.show(part);
    if (found[0]?.parts.length) reveal(found[0].parts);
    else if (found.length) camera.showBall(found[0].spot, HIDDEN_PART);
  };
  addEventListener('hashchange', followAddress);

  // Over what Ford built

  const overlay = alignment && new Overlay(alignment, scene, camera, {
    chooseBody: (look) => ui.chooseBody(look),
    light: (parts, name) => marks.set('compared', parts.length ? [markOf(parts, name)] : []),
    redraw: () => (redraw = true),
  }, ui.side.panel, find('#measures'), `${files}alignment/`);
  ui.side.offer('compare', overlay !== null);

  ui.side.onShow = (panel) => {
    choosePart(null);
    if (panel === 'guide' || panel === 'compare') ui.hideSystems();
    ui.side.openGroup(null);
    if (chosenGroup) chooseGroup(null);
    marks.set('suspects', []);
    marks.set('finding', []);
    marks.set('step', []);
    overlay?.end();
    const through = panel === 'compare' || inside.size > 0;
    ui.chooseBody(through ? 'glass' : 'solid');
    scene.setOnlyLit(through);
    if (panel === 'guide') diagnosis.showList();
    else if (panel === 'compare') overlay?.start();
    else camera.reset();
    resize();
  };

  // The body, and taking it all apart

  ui.onBody = (look) => {
    scene.setBody(look);
    redraw = true;
  };
  const unitNames = new Tags(find('#units'), scene.camera);
  let apart = 0;
  let named = ''; // the units whose names are shown
  let alone: Unit | null = null;
  /** Shows one unit by itself, or all of them again. */
  const chooseUnit = (unit: Unit | null) => {
    alone = unit;
    scene.setUnit(unit);
    if (chosenGroup) camera.showWhole(...ballAround(chosenGroup.parts), GROUP_SIZE);
    else camera.reset();
    showDiagram();
  };
  const showDiagram = () => {
    const units = apart ? scene.units() : [];
    if (units.length) camera.makeRoom(units.flatMap(({ box }) => cornersOf(box)), alone ? 1 : MathUtils.smoothstep(apart, 0, 0.3), alone !== null);
    // The names stand over the units, like titles.
    const spots = units.map(({ box }) => box.getCenter(new Vector3()).setY(box.max.y));
    const names = units.map(({ unit }) => unit.id).join();
    if (names === named) return unitNames.move(spots);
    named = names;
    unitNames.show(units.map(({ unit }, index) => ({
      name: alone ? `${unit.name}  ×` : unit.name,
      spot: spots[index],
      kind: 'unit',
      onChoose: () => chooseUnit(alone ? null : unit),
    })));
  };
  ui.onApart = (amount) => {
    apart = amount;
    if (!amount && alone) chooseUnit(null);
    scene.setApart(amount);
    marks.follow(spotOf);
    showDiagram();
  };

  // The running engine

  let angle: number | null = null;
  const groupOf = (id: string) => scene.groups.find((group) => group.id === id) ?? null;
  ui.offerRun(scene.canRun);
  ui.onRun = (run) => {
    angle = run ? 0 : null;
    document.body.classList.toggle('running', run);
    scene.setGear('N');
    scene.setAngle(angle);
    ui.showGear(null, '');
    chooseGroup(run ? groupOf('engine') : null);
    if (!run) diagnosis.repeat();
  };
  ui.onGear = (gear) => {
    scene.setGear(gear);
    ui.showGear(gear, meaningOf(scene.ratios));
    const gearbox = groupOf('drivetrain')!;
    if (chosenGroup === gearbox) return;
    chooseGroup(gearbox);
    camera.showBall(...ballAround(gearbox.parts.filter(({ id }) => GEARBOX.includes(id))), 1, FROM_THE_SIDE);
  };

  // Drawing

  const resize = () => {
    const { clientWidth, clientHeight } = ui.canvas;
    scene.resize(clientWidth, clientHeight);
    camera.resize(clientWidth, clientHeight, ui.modelArea());
    redraw = true;
  };

  let last = 0;
  let refining = false;
  const draw = (time: number) => {
    const seconds = Math.min((time - last) / 1000, 0.05);
    last = time;
    if (scene.move(seconds)) marks.follow(spotOf);
    if (overlay?.move(seconds)) marks.follow(spotOf);
    if (angle !== null) {
      angle += CRANKING * seconds;
      scene.setAngle(angle);
      marks.follow(spotOf);
    }
    pointed.update();
    // Only draw when something changed, to leave the battery alone.
    const changed = camera.update(seconds) || redraw;
    if (changed || refining) {
      redraw = false;
      refining = scene.render(changed, camera.seen);
    }
    if (changed) {
      tags.update();
      overlay?.update();
      unitNames.update();
      labels.follow();
      moved = time;
      due = labelled;
    } else if (due && time - moved > CALM) {
      due = false;
      labels.show(scene.inView().map((seen) => ({ ...seen, name: shortName(seen.part.name) })), ui.covers());
    }
    requestAnimationFrame(draw);
  };

  // The pictures are large, so the car does not wait for them.
  scene.loadPaint(() => (redraw = true)).catch(console.error);

  ui.canvas.addEventListener('webglcontextrestored', () => (redraw = true));
  ui.ready();
  resize();
  followAddress();
  new ResizeObserver(resize).observe(ui.canvas);
  requestAnimationFrame(draw);

  /** A ball around several parts. */
  function ballAround(parts: CarPart[]): [Vector3, number] {
    const ball = scene.ballOf(parts[0]);
    for (const part of parts) ball.union(scene.ballOf(part));
    return [ball.center, ball.radius];
  }
}

function cornersOf({ min, max }: Box3): Vector3[] {
  return [min.x, max.x].flatMap((x) => [min.y, max.y].flatMap((y) => [min.z, max.z].map((z) => new Vector3(x, y, z))));
}

/** What a gear does, in words. */
function meaningOf(ratios: CarScene['ratios']): string {
  if (!ratios) return 'In neutral these gears turn, but nothing reaches the wheels. A noise that stops when you press the clutch comes from here.';
  const { shaft, wheels } = ratios;
  return `Lit up: what carries the power. The engine turns ${shaft.toFixed(2)} times for one turn of the shaft, and ${wheels.toFixed(1)} times for one of the wheels.`;
}

/** From where to look at something seen in the photos, and whether the bodywork or the hood is in the way. */
function viewOf({ area }: Finding, { x, y, z }: Vector3): Side & { through: boolean; hood: boolean } {
  // From the side of the car that it is on. The car is longer than it is wide.
  const azimuth = Math.atan2(x * 2, z);
  if (area === 'outside') return { azimuth, polar: degToRad(76), through: false, hood: false };
  if (area === 'inside') return { azimuth, polar: degToRad(62), through: true, hood: false };
  if (area === 'underneath' || y < BAY_FLOOR) return { azimuth, polar: degToRad(116), through: true, hood: false };
  // The raised hood hangs over the rear of the engine bay, so look in there from the front.
  return { azimuth: x * 0.6, polar: degToRad(z < 1.3 ? 66 : 42), through: false, hood: true };
}

/** A part's name without what tells it apart from its equals: "Spark plug lead" for "Spark plug lead, cylinder 2". */
function shortName(name: string): string {
  return name.split(/,|:| \(| with | for /)[0];
}

/** Whether a part of the guide and one of the model are the same thing. */
function isSame(known: GuidePart, part: CarPart): boolean {
  if (known.id === part.id || known.model?.includes(part.id)) return true;
  return (part.catalogue ?? []).some(({ page, fig }) =>
    known.catalogue?.some((other) => other.page === page && other.fig === fig),
  );
}

function describe(part: CarPart, known: GuidePart | undefined): PartInfo {
  const size = SIZES[part.exact ?? ''];
  return {
    ...known,
    node: part.node,
    group: part.group,
    id: known?.id ?? part.id,
    name: part.name,
    es: part.es,
    catalogue: part.catalogue ?? known?.catalogue,
    size: size && (part.source ? `${size}: ${part.source}` : size),
  };
}

/** Puts parts with the same id together, under the part of the name that they share. */
function groupEqual(parts: CarPart[]): { name: string; parts: CarPart[] }[] {
  const kinds = new Map<string, CarPart[]>();
  for (const part of parts) {
    const kind = `${part.id}: ${kindOf(part.name)}`;
    kinds.set(kind, [...(kinds.get(kind) ?? []), part]);
  }
  return [...kinds.values()].map((equal) => ({ name: sharedName(equal.map(({ name }) => name)), parts: equal }));
}

/** What a part is, without where it is: "Main bearing" for "Main bearing 3, lower half". No two hoses are equal. */
function kindOf(name: string): string {
  return / to /.test(name) ? name : name.split(',')[0].replace(/ \d+$/, '');
}

/** "Piston" for "Piston, cylinder 1" and "Piston, cylinder 2". */
function sharedName([first, ...others]: string[]): string {
  const words = first.split(' ');
  const shared = words.filter((_, i) => others.every((other) => words.slice(0, i + 1).every((word, k) => bare(other.split(' ')[k]) === bare(word))));
  if (others.length && shared.at(-1) === 'cylinder') shared.pop();
  return bare(shared.join(' ')) || first;
}

function bare(word = ''): string {
  return word.replace(/[,:]$/, '');
}
