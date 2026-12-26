// Puts the scene, the camera, the photos and the controls together.

import { type BufferGeometry, Vector3 } from 'three';
import { openBooksOverPage } from './book-sheet';
import { CameraControl } from './camera';
import { Clearance } from './clearance';
import { makeButton } from './dom';
import { EngineUi } from './engine-ui';
import { Guide, type GuidePart, Results } from './guide';
import { GuidePanel } from './guide-panel';
import { listen } from './input';
import { type Mark, Marks } from './marks';
import { type Noise, Noises } from './noises';
import { PartCard } from './part-card';
import { type Part, Parts } from './parts';
import { BayScene } from './scene';
import { Search } from './search';
import { Shop } from './shop';
import { Tags } from './tags';
import { directionOf, fitPhoto, loadViewpoints, poseInFrame, type Viewpoint } from './viewpoints';

const HIDDEN_PART = 0.16; // how much to show around a part that is not marked on the model itself

const files = import.meta.env.BASE_URL;
const ui = new EngineUi(`${files}car/photos/`);
openBooksOverPage(files);

let scene: BayScene | undefined;
try {
  scene = new BayScene(ui.canvas);
} catch (error) {
  console.error(error);
  ui.fail('This browser could not start 3D graphics (WebGL).');
}
if (scene) {
  start(scene).catch((error) => {
    console.error(error);
    ui.fail('The model could not be loaded.');
  });
}

async function start(scene: BayScene) {
  const [geometry, viewpoints, guide, shop, search] = await Promise.all([
    scene.load(`${files}engine-bay.glb`, (loaded, total) => ui.showProgress(loaded, total)),
    loadViewpoints(`${files}cameras.json`),
    Guide.load(`${files}guide/`),
    Shop.load(`${files}shop/`),
    Search.load(`${files}search/`),
  ]);
  const parts = await Parts.load(`${files}parts.json`, `${files}parts.bin`, geometry);
  scene.add(parts.glow);
  const noises = await Noises.load(`${files}noise/`, geometry);
  scene.add(noises.map);
  const mics: { name: string; position: [number, number, number] }[] = await (await fetch(`${files}mics.json`)).json();
  const camera = new CameraControl(scene.camera, scene, new Clearance(geometry, 0.1), upperPoints(geometry));

  let redraw = true;
  let showing: 'guide' | 'parts' | 'noises' | null = null;
  let photo: Viewpoint | null = null;
  let photoArea = ui.photoArea();

  const tags = new Tags(ui.tags, scene.camera, scene);
  const marks = new Marks(parts, tags, () => (redraw = true));

  // Moving around

  listen(ui.canvas, camera, {
    onTap: (x, y) => choosePart(parts.at(scene.pickTriangle(x, y))),
    onDoubleTap: (x, y) => {
      const point = scene.pick(x, y);
      if (point) camera.centerOn(point);
    },
    onHover: (x, y) => {
      if (showing === 'parts') pointAtPart(parts.at(scene.pickTriangle(x, y)));
    },
  });
  ui.onReset = () => camera.reset();
  ui.onLook = (look) => {
    scene.setLook(look);
    redraw = true;
  };

  // Parts of the engine

  const card = new PartCard(ui.side.card, guide, shop, search);
  const markOf = (part: Part): Mark<Part> => ({ name: part.name, spot: part.label, kind: 'part', parts: [part] });
  const choosePart = (part: Part | null) => {
    marks.set('chosen', part ? [markOf(part)] : []);
    ui.side.markPart(part ? parts.list.indexOf(part) : -1);
    if (showing !== 'noises') card.show(guide.parts.find(({ name }) => name === part?.name) ?? null);
  };
  card.onClose = () => choosePart(null);
  const pointAtPart = (part: Part | null) => marks.set('pointed', part ? [markOf(part)] : []);
  ui.side.listParts([{ title: '', names: parts.list.map(({ name }) => name) }]);
  ui.side.onPart = (index) => {
    const part = parts.list[index];
    choosePart(part);
    camera.showBall(part.center, part.radius);
  };
  ui.side.onPartHover = (index) => pointAtPart(index === null ? null : parts.list[index]);

  // Diagnosis

  const diagnosis = new GuidePanel(ui.side.panel, guide, new Results());
  ui.side.offer('guide', guide.problems.length > 0);
  /** Where a part of the guide is: marked on the model, or only known as a spot on it. */
  const placeOf = ({ name, spot }: GuidePart): (Mark<Part> & { center: Vector3; radius: number }) | null => {
    const part = parts.list.find((other) => other.name === name);
    if (part) return { ...markOf(part), center: part.center, radius: part.radius };
    if (!spot) return null;
    const place = new Vector3(...spot);
    return { name, spot: place, kind: 'part', parts: [], center: place, radius: HIDDEN_PART };
  };
  diagnosis.onSuspects = (suspects, current) => {
    const places = suspects.map((part) => ({ part, place: placeOf(part) }));
    marks.set('suspects', places.flatMap(({ part, place }) => (place ? [{ ...place, kind: part === current ? 'part' : 'suspect' }] : [])));
    const place = current && placeOf(current);
    if (place) camera.showBall(place.center, place.radius);
  };
  diagnosis.onFinding = (finding) => {
    const spot = finding?.spot && new Vector3(...finding.spot);
    marks.set('finding', finding && spot ? [{ name: finding.title, spot, kind: 'part', parts: [] }] : []);
    if (spot) camera.showBall(spot, HIDDEN_PART);
  };
  diagnosis.onPart = (part) => card.show(part);
  card.onProblem = (problem) => {
    ui.side.show('guide');
    card.show(null);
    diagnosis.showProblem(problem);
  };

  // Noises, and the microphones that heard them. In the guide, the problem has the noise's id.

  let chosenNoise: Noise | null = null;
  const problemOf = (noise: Noise | null) => guide.problems.find(({ id }) => id === noise?.id);
  const chooseNoise = async (noise: Noise | null) => {
    chosenNoise = noise;
    const index = noise ? noises.list.indexOf(noise) : -1;
    ui.describeNoise(noise, index, noise ? noises.audioOf(noise) : '', Boolean(problemOf(noise)));
    await noises.show(noise);
    scene.dim(noises.map.visible);
    redraw = true;
  };
  ui.listNoises(noises.list);
  ui.onNoise = (index) => chooseNoise(noises.list[index]);
  ui.onCause = () => card.onProblem(problemOf(chosenNoise)!);
  diagnosis.extraFor = ({ id }) => {
    const noise = noises.list.find((other) => other.id === id);
    if (!noise) return null;
    const show = () => {
      ui.side.show('noises');
      chooseNoise(noise);
    };
    return makeButton('listen', show, 'Hear it, and see where it comes from');
  };

  ui.side.onShow = (panel) => {
    showing = panel;
    choosePart(null);
    pointAtPart(null);
    if (panel === 'guide') diagnosis.showList();
    else {
      marks.set('suspects', []);
      marks.set('finding', []);
    }
    const heard = panel === 'noises';
    marks.set('mics', heard ? mics.map(({ name, position }) => ({ name, spot: new Vector3(...position), kind: 'mic', parts: [] })) : []);
    chooseNoise(heard ? noises.list[0] : null);
    resize();
  };

  // Photos

  ui.onPhoto = (index) => {
    const chosen = viewpoints[index];
    if (chosen === photo) return;
    const surface = scene.pickAlong(chosen.position, directionOf(chosen));
    const distance = surface?.distanceTo(chosen.position) ?? 1;
    const image = ui.loadPhoto(chosen.file);
    photo = chosen;
    ui.choosePhoto(index);
    camera.hold(
      () => poseInFrame(chosen, fitPhoto(chosen, photoArea), distance),
      () => ui.showPhoto(image, fitPhoto(chosen, photoArea)),
    );
  };
  ui.onClose = () => camera.letGo();
  camera.onRelease = () => {
    photo = null;
    ui.hidePhoto();
  };

  // Drawing

  const resize = () => {
    const { clientWidth, clientHeight } = ui.canvas;
    photoArea = ui.photoArea();
    scene.resize(clientWidth, clientHeight);
    camera.resize(clientWidth, clientHeight, ui.modelArea());
    if (photo) ui.placePhoto(fitPhoto(photo, photoArea));
    redraw = true;
  };

  let last = 0;
  const draw = (time: number) => {
    const seconds = Math.min((time - last) / 1000, 0.05);
    last = time;
    // Only draw when something changed, to leave the battery alone.
    if (camera.update(seconds) || redraw) {
      redraw = false;
      scene.render();
      tags.update();
    }
    requestAnimationFrame(draw);
  };

  ui.canvas.addEventListener('webglcontextrestored', () => (redraw = true));
  ui.showPhotos(viewpoints);
  resize();
  new ResizeObserver(resize).observe(ui.canvas);
  requestAnimationFrame(draw);
}

/** A sample of the model without its ragged underside, which is not worth making room for. */
function upperPoints(geometry: BufferGeometry): Vector3[] {
  const position = geometry.getAttribute('position');
  const points: Vector3[] = [];
  for (let i = 0; i < position.count; i += 20) {
    if (position.getY(i) > 0.52) points.push(new Vector3().fromBufferAttribute(position, i));
  }
  return points;
}
