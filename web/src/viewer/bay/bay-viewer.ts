import { type BufferGeometry, Vector3 } from 'three';
import { createStore } from 'zustand/vanilla';
import type { Finding, GuidePart } from '../../data/guide';
import type { Rect } from '../camera/flying';
import { listen } from '../camera/input';
import { directionOf, fitPhoto, loadViewpoints, photoSpace, poseInFrame, type PhotoView, type Viewpoint } from '../camera/viewpoints';
import type { Covers } from '../covers';
import { type Mark, Marks } from '../names/marks';
import { Tags } from '../names/tags';
import { CameraControl } from './bay-camera';
import { BayScene, type Look } from './bay-scene';
import { Clearance } from './clearance';
import { type NamedSpot, type Noise, Noises } from './noises';
import { type Part, Parts } from './parts';

const HIDDEN_PART = 0.16;

interface BayFiles {
  scan: string;
  noises?: string;
}

interface BayState {
  ready: boolean;
  failure: string;
  progress: number;
  look: Look;
  parts: Part[];
  chosen: Part | null;
  described: GuidePart | null;
  noises: Noise[];
  viewpoints: Viewpoint[];
  photo: PhotoView | null;
  noiseError: string;
}

export class BayViewer {
  readonly state = createStore<BayState>(() => ({
    ready: false, failure: '', progress: 0, look: 'color', parts: [], chosen: null, described: null,
    noises: [], viewpoints: [], photo: null, noiseError: '',
  }));

  private readonly scene: BayScene;
  private readonly tags: Tags;
  private readonly lifetime = new AbortController();
  private readonly observer = new ResizeObserver(() => this.resize());
  private camera?: CameraControl;
  private marks?: Marks<Part>;
  private parts?: Parts;
  private noises?: Noises;
  private microphones: NamedSpot[] = [];
  private photoArea: Rect = { x: 0, y: 0, width: 1, height: 1 };
  private pointing = false;
  private redraw = true;
  private frame = 0;
  private time = 0;

  constructor(
    private readonly canvas: HTMLCanvasElement,
    names: HTMLElement,
    private readonly covers: Covers,
    private readonly photoCovers: Covers,
    files: BayFiles,
  ) {
    try {
      this.scene = new BayScene(canvas);
    } catch (error) {
      this.observer.disconnect();
      throw error;
    }
    this.tags = new Tags(names, this.scene.camera, this.scene);
    void this.load(files).catch(() => {
      if (this.lifetime.signal.aborted) return;
      this.state.setState({ failure: 'The model could not be loaded.' });
      this.dispose();
    });
  }

  private async load({ scan, noises }: BayFiles) {
    const signal = this.lifetime.signal;
    // Wait for the small file first, so a failure cannot leave an unowned model loading.
    const viewpoints = await loadViewpoints(scan + 'cameras.json', signal);
    const geometry = await this.scene.load(scan + 'engine-bay.glb', signal, (loaded, total) => {
      this.state.setState({ progress: Math.min(loaded / total, 1) });
    });
    signal.throwIfAborted();
    this.parts = await Parts.load(scan + 'parts.json', scan + 'parts.bin', geometry, signal);
    this.scene.add(this.parts.glow);
    if (noises) {
      const response = await fetch(scan + 'mics.json', { signal });
      if (!response.ok) throw new Error(`Microphones: ${response.status}`);
      this.microphones = await response.json();
      this.noises = await Noises.load(noises, geometry, signal);
      this.scene.add(this.noises.map);
    }
    signal.throwIfAborted();
    const parts = this.parts;
    const camera = new CameraControl(this.scene.camera, this.scene, new Clearance(geometry, 0.1), upperPoints(geometry));
    this.camera = camera;
    this.marks = new Marks(parts, this.tags, () => { this.redraw = true; });
    camera.onRelease = () => this.state.setState({ photo: null });
    listen(this.canvas, camera, {
      onTap: (x, y) => this.choosePart(parts.at(this.scene.pickTriangle(x, y))),
      onDoubleTap: (x, y) => {
        const point = this.scene.pick(x, y);
        if (point) camera.centerOn(point);
      },
      onHover: (x, y) => {
        if (this.pointing) this.pointAtPart(parts.at(this.scene.pickTriangle(x, y)));
      },
    }, signal);
    this.canvas.addEventListener('webglcontextrestored', () => { this.redraw = true; }, { signal });
    this.covers.onChange = this.resize;
    this.photoCovers.onChange = this.resize;
    this.observer.observe(this.canvas);
    this.resize();
    this.state.setState({ ready: true, viewpoints, parts: parts.list, noises: this.noises?.list ?? [] });
    this.frame = requestAnimationFrame(this.draw);
  }

  setLook(look: Look) {
    this.scene.setLook(look);
    this.state.setState({ look });
    this.redraw = true;
  }

  reset() {
    this.camera?.reset();
  }

  choosePart(part: Part | null, fly = false) {
    const { chosen, described } = this.state.getState();
    if (chosen !== part || described) this.state.setState({ chosen: part, described: null });
    if (chosen !== part) {
      this.marks?.set('chosen', part ? [markOf(part)] : []);
    }
    if (fly && part) this.camera?.showBall(part.center, part.radius);
  }

  describePart(part: GuidePart) {
    this.state.setState({ described: part });
  }

  pointAtPart(part: Part | null) {
    this.marks?.set('pointed', part ? [markOf(part)] : []);
  }

  showParts(show: boolean) {
    this.pointing = show;
    this.pointAtPart(null);
  }

  showSuspects(suspects: GuidePart[], current: GuidePart | null) {
    const places = suspects.flatMap((part) => {
      const place = this.placeOf(part);
      return place ? [{ ...place, kind: part === current ? 'part' as const : 'suspect' as const }] : [];
    });
    this.marks?.set('suspects', places);
    const place = current && this.placeOf(current);
    if (place) this.camera?.showBall(place.center, place.radius);
  }

  showFinding(finding?: Finding) {
    const spot = finding?.spot && new Vector3(...finding.spot);
    this.marks?.set('finding', finding && spot ? [{ name: finding.title, spot, kind: 'part', parts: [] }] : []);
    if (spot) this.camera?.showBall(spot, HIDDEN_PART);
  }

  private placeOf({ name, spot }: GuidePart) {
    const part = this.parts?.list.find((other) => other.name === name);
    if (part) return { ...markOf(part), center: part.center, radius: part.radius };
    if (!spot) return null;
    const place = new Vector3(...spot);
    return { name, spot: place, parts: [], center: place, radius: HIDDEN_PART };
  }

  async showNoise(noise: Noise | null, microphones: boolean) {
    if (!this.noises) return;
    const marks = (spots: NamedSpot[], kind: 'mic' | 'part') => spots.map(({ name, position }) => ({ name, spot: new Vector3(...position), kind, parts: [] }));
    this.marks?.set('microphones', microphones ? marks(noise?.microphones ?? this.microphones, 'mic') : []);
    this.marks?.set('source', noise?.source ? marks([noise.source], 'part') : []);
    this.state.setState({ noiseError: '' });
    try {
      await this.noises.show(noise);
      if (this.lifetime.signal.aborted) return;
      this.scene.dim(this.noises.map.visible);
      this.redraw = true;
    } catch {
      if (!this.lifetime.signal.aborted && this.noises.showing === noise) {
        this.noises.hide();
        this.scene.dim(false);
        this.redraw = true;
        this.state.setState({ noiseError: 'The location of this noise could not be loaded.' });
      }
    }
  }

  audioOf(noise: Noise) {
    return this.noises?.audioOf(noise);
  }

  visit(index: number) {
    const { viewpoints, photo } = this.state.getState();
    const viewpoint = viewpoints[index];
    if (!viewpoint || photo?.index === index) return;
    const distance = this.scene.pickAlong(viewpoint.position, directionOf(viewpoint))?.distanceTo(viewpoint.position) ?? 1;
    this.state.setState({ photo: { index, arrived: false, frame: this.fit(viewpoint) } });
    this.camera?.hold(
      () => poseInFrame(viewpoint, this.fit(viewpoint), distance),
      () => this.state.setState({ photo: { index, arrived: true, frame: this.fit(viewpoint) } }),
    );
  }

  closePhoto() {
    this.camera?.letGo();
  }

  private fit(viewpoint: Viewpoint) {
    return fitPhoto(viewpoint, this.photoArea);
  }

  private resize = () => {
    if (!this.camera) return;
    const { clientWidth: width, clientHeight: height } = this.canvas;
    if (!width || !height) return;
    this.photoArea = photoSpace(this.photoCovers, width, height);
    this.scene.resize(width, height);
    this.camera.resize(width, height, this.covers.freeOf(width, height));
    const { photo, viewpoints } = this.state.getState();
    if (photo) this.state.setState({ photo: { ...photo, frame: this.fit(viewpoints[photo.index]) } });
    this.redraw = true;
  };

  private draw = (time: number) => {
    const seconds = Math.min((time - this.time) / 1000, 0.05);
    this.time = time;
    if (this.camera?.update(seconds) || this.redraw) {
      this.redraw = false;
      this.scene.render();
      this.tags.update();
    }
    this.frame = requestAnimationFrame(this.draw);
  };

  dispose() {
    if (this.lifetime.signal.aborted) return;
    this.lifetime.abort();
    cancelAnimationFrame(this.frame);
    this.observer.disconnect();
    this.covers.onChange = this.photoCovers.onChange = () => {};
    this.tags.show([]);
    this.parts?.dispose();
    this.noises?.dispose();
    this.parts = this.noises = undefined;
    this.marks = this.camera = undefined;
    this.scene.dispose();
  }
}

function markOf(part: Part): Mark<Part> {
  return { name: part.name, spot: part.label, kind: 'part', parts: [part] };
}

/** The ragged underside of the scan should not take room in the opening view. */
function upperPoints(geometry: BufferGeometry): Vector3[] {
  const position = geometry.getAttribute('position');
  const points: Vector3[] = [];
  for (let index = 0; index < position.count; index += 20) {
    if (position.getY(index) > 0.52) points.push(new Vector3().fromBufferAttribute(position, index));
  }
  return points;
}
