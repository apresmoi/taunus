// The whole car: puts its parts, the camera, the diagnosis and the controls together.

import { MathUtils, Sphere, Vector3 } from 'three';
import { loadAlignment } from './alignment';
import { circuitView, loadCircuits, nodesOf, type Step } from './circuits';
import { openBooksOverPage } from './book-sheet';
import { keyOf } from './apart';
import type { Assembly } from './assemblies';
import { type CarPart, CarScene, type Group } from './car-scene';
import { CarUi } from './car-ui';
import { makeButton } from './dom';
import { type Finding, Guide, type GuidePart, Results } from './guide';
import { GuidePanel } from './guide-panel';
import { here, PARTS } from './here';
import { listen } from './input';
import { groupEqual, shortName } from './kinds';
import { Labels } from './labels';
import { type Mark, Marks } from './marks';
import { Orbit, type Side } from './orbit';
import { Overlay } from './overlay';
import { type Action, PartCard, type PartInfo } from './part-card';
import { Plans } from './plans';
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
    const part = scene.pick(x, y)?.part ?? null;
    if (plans.isOpen && scene.point(part)) redraw = true;
    return part ? [part.name, part.es] : null;
  });
  listen(ui.canvas, camera, {
    onTap: (x, y) => (plans.isOpen ? plans.tap(x, y) : tapPart(scene.pick(x, y)?.part ?? null)),
    onDoubleTap: (x, y) => {
      const seen = plans.isOpen ? null : scene.pick(x, y);
      if (seen) showPart(seen.part);
    },
    onHover: (x, y) => (plans.isOpen && !plans.showsParts ? plans.point(x, y) : pointed.moveTo(x, y)),
  });
  /** Puts the car together as it stands in the yard. */
  const tidyUp = () => {
    ui.runEngine(false);
    ui.onPutBack(true);
    ui.shutAll();
    ui.hideSystems();
  };
  ui.onReset = () => {
    if (plans.isOpen) return plans.start(ui.isTall);
    tidyUp();
    ui.chooseBody('solid');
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
    if (part) card.show(describe(part, guideFor(part)), actionsFor(part, () => choosePart(part)), connectedWith(part));
    else card.show(null);
  };
  const connectedWith = (part: CarPart): Action[] =>
    scene.connectedTo(part).slice(0, CONNECTED).map((other) => ({
      name: other.name,
      run: () => {
        const elsewhere = plans.isOpen && plans.openAt(other);
        choosePart(other);
        if (!elsewhere && !scene.isInSight(other, scene.camera.position)) reveal([other]);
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
    ui.showLoose(off.length, off.at(-1)?.name);
    redraw = true;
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
    if (!part || !overlay?.showAbout(part)) choosePart(part);
  };
  /** What can be done with a part, for its card. `refresh` shows the card anew. */
  const actionsFor = (part: CarPart, refresh: () => void): Action[] => {
    if (plans.isOpen) return [{ name: 'Show it in the car', run: () => (ui.side.show('car'), choosePart(part), reveal([part])) }];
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
  /** The names are for the whole car. The other tabs name what they are about. */
  const showLabels = () => {
    due = labelled && ui.side.shown === 'car';
    if (!due) labels.clear();
    redraw = true;
  };
  ui.onLabels = (on) => {
    labelled = on;
    showLabels();
  };

  // The car as floor plans

  const plans = new Plans(scene, camera, {
    choosePart: (part) => choosePart(part),
    offerSpread: (offered) => {
      ui.offerSpread(offered);
      resize();
    },
    redraw: () => (redraw = true),
  }, find('#units'), find('#path'));
  ui.onSpread = (amount) => plans.setSpread(amount);
  addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && event.target === document.body) plans.back();
  });

  // Finding a part by its name. Equal ones, such as the four pistons, are listed once.

  const kinds = groupEqual(scene.parts.filter(({ standIn }) => !standIn));
  ui.finder.list(kinds.map(({ name, parts }) => ({ name, es: parts[0].es, where: scene.layout.unitOf(keyOf(parts[0]))?.name ?? '' })));
  ui.finder.onChoose = (index) => {
    const { name, parts } = kinds[index];
    if (!plans.isOpen || !plans.openAt(parts[0])) {
      if (ui.side.shown !== 'car') ui.side.show('car');
      reveal(parts);
    }
    marks.set('chosen', [markOf(parts, name)]);
    const show = () => card.show(describe({ ...parts[0], name }, guideFor(parts[0])), actionsFor(parts[0], show), connectedWith(parts[0]));
    show();
  };

  /** Shows one group of the models alone, with the car around it as a hint. */
  let chosenGroup: Group | null = null;
  const chooseGroup = (group: Group | null) => {
    chosenGroup = group;
    scene.setFocus(group);
    choosePart(null);
    if (group) camera.showBall(...ballAround(group.parts), GROUP_SIZE);
    else camera.reset();
    redraw = true;
  };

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

  /** Follows an address such as car.html#problem=rough-idle, #part=carburettor or #plan=brakes. */
  const followAddress = () => {
    const wanted = new URLSearchParams(location.hash.slice(1));
    const problem = guide.problems.find(({ id }) => id === wanted.get('problem'));
    const part = guide.parts.find(({ id }) => id === wanted.get('part'));
    if (problem) card.onProblem?.(problem);
    if (wanted.has('plan')) {
      ui.side.show('plans');
      plans.start(ui.isTall, wanted.get('plan')!);
    }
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
    tidyUp();
    for (const who of ['suspects', 'finding', 'step']) marks.set(who, []);
    overlay?.end();
    plans.end();
    showLabels();
    ui.chooseBody('solid');
    scene.setOnlyLit(false);
    resize(); // the panels and buttons have changed
    if (panel === 'guide') diagnosis.showList();
    else if (panel === 'compare') overlay?.start();
    else if (panel === 'plans') plans.start(ui.isTall);
    else camera.reset();
  };

  ui.onBody = (look) => {
    scene.setBody(look);
    redraw = true;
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
    plans.turn(ui.isTall);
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
      plans.update();
      labels.follow();
      moved = time;
      due = labelled && ui.side.shown === 'car';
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
