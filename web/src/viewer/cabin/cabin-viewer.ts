import { t } from '../../lang';
import { SparkRenderer, SplatMesh } from '@sparkjsdev/spark';
import { Color, PerspectiveCamera, Scene, type Vector4Tuple, WebGLRenderer } from 'three';
import { createStore } from 'zustand/vanilla';
import { download } from '../camera/download';
import type { Rect } from '../camera/flying';
import { listen } from '../camera/input';
import { fitPhoto, loadViewpoints, photoSpace, poseInFrame, type PhotoView, type Viewpoint } from '../camera/viewpoints';
import type { Covers } from '../covers';
import { Roam } from './roam';

const SHARP = { moving: 1, still: 1.5 }; // pixels of the picture for one of the page's
const REACH = Math.sqrt(6); // how far from its middle a splat is drawn. What lies farther out can hardly be seen
const AGAIN = 3; // pictures after the last movement, for splats that were put in order too late for it

interface CabinFiles {
  model: string;
  cameras: string;
  level: string;
}

interface CabinState {
  ready: boolean;
  failure: string;
  progress: number;
  viewpoints: Viewpoint[];
  photo: PhotoView | null;
}

export class CabinViewer {
  readonly state = createStore<CabinState>(() => ({ ready: false, failure: '', progress: 0, viewpoints: [], photo: null }));

  private readonly lifetime = new AbortController();
  private readonly renderer: WebGLRenderer;
  private readonly scene = new Scene();
  private readonly camera = new PerspectiveCamera(50, 1, 0.02, 400);
  private readonly roam = new Roam(this.camera);
  private readonly observer = new ResizeObserver(() => this.resize());
  private splats?: SparkRenderer;
  private cabin?: SplatMesh;
  private photoArea: Rect = { x: 0, y: 0, width: 1, height: 1 };
  private current = 0;
  private redraw = true;
  /** How many more pictures the order of the splats may ask for. Every picture puts them in order anew, so it would never end. */
  private again = AGAIN;
  private sharp = SHARP.still;
  private frame = 0;
  private time = 0;

  constructor(
    private readonly canvas: HTMLCanvasElement,
    private readonly covers: Covers,
    private readonly photoCovers: Covers,
    files: CabinFiles,
  ) {
    try {
      this.renderer = new WebGLRenderer({ canvas });
    } catch (error) {
      this.observer.disconnect();
      throw error;
    }
    this.scene.background = new Color(0x2b2d30);
    void this.load(files).catch(() => {
      if (this.lifetime.signal.aborted) return;
      this.state.setState({ failure: t('The cabin could not be loaded.') });
      this.dispose();
    });
  }

  private async load({ model, cameras, level }: CabinFiles) {
    const signal = this.lifetime.signal;
    const [viewpoints, rotation] = await Promise.all([
      loadViewpoints(cameras, signal),
      fetch(level, { signal }).then(async (response) => {
        if (!response.ok) throw new Error(`${level}: ${response.status}`);
        const { rotation }: { rotation: Vector4Tuple } = await response.json();
        return rotation;
      }),
    ]);
    const fileBytes = await download(model, signal, (loaded, total) => {
      this.state.setState({ progress: Math.min(loaded / total, 1) });
    });
    signal.throwIfAborted();
    const cabin = new SplatMesh({ fileBytes, fileName: model });
    // Spark's decoder finishes in a worker. Keep the result off the scene until
    // it has finished, and free it here if its page was left during decoding.
    try {
      await cabin.initialized;
      signal.throwIfAborted();
    } catch (error) {
      cabin.dispose();
      throw error;
    }
    this.cabin = cabin;
    cabin.quaternion.fromArray(rotation);
    this.splats = new SparkRenderer({
      renderer: this.renderer,
      maxStdDev: REACH,
      onDirty: () => {
        if (this.again-- > 0) this.redraw = true;
      },
    });
    this.scene.add(this.splats, cabin);

    const nothing = () => {};
    listen(this.canvas, this.roam, { onTap: nothing, onDoubleTap: nothing, onHover: nothing }, signal);
    this.canvas.addEventListener('webglcontextrestored', () => { this.redraw = true; }, { signal });
    this.roam.onRelease = () => this.state.setState({ photo: null });
    this.covers.onChange = this.resize;
    this.photoCovers.onChange = this.resize;
    this.observer.observe(this.canvas);
    this.resize();
    this.state.setState({ ready: true, viewpoints });
    this.visit(Math.max(0, viewpoints.findIndex(({ file }) => file.includes('162302'))), 0);
    this.frame = requestAnimationFrame(this.draw);
  }

  visit(index: number, seconds = 1.4) {
    const { viewpoints, photo } = this.state.getState();
    const viewpoint = viewpoints[index];
    if (!viewpoint || photo?.index === index) return;
    this.current = index;
    this.state.setState({ photo: { index, arrived: false, frame: this.fit(viewpoint) } });
    this.roam.hold(
      () => poseInFrame(viewpoint, this.fit(viewpoint), viewpoint.distance ?? 1),
      seconds,
      () => this.state.setState({ photo: { index, arrived: true, frame: this.fit(viewpoint) } }),
    );
  }

  step(by: number) {
    const count = this.state.getState().viewpoints.length;
    if (count) this.visit((this.current + by + count) % count);
  }

  closePhoto() {
    this.roam.letGo();
  }

  private fit(viewpoint: Viewpoint) {
    return fitPhoto(viewpoint, this.photoArea);
  }

  private resize = () => {
    const { clientWidth: width, clientHeight: height } = this.canvas;
    if (!width || !height) return;
    this.photoArea = photoSpace(this.photoCovers, width, height);
    this.setSharp(this.sharp);
    this.roam.resize(width, height, this.covers.freeOf({ x: 0, y: 0, width, height }));
    const { photo, viewpoints } = this.state.getState();
    if (photo) this.state.setState({ photo: { ...photo, frame: this.fit(viewpoints[photo.index]) } });
    this.redraw = true;
    this.again = AGAIN;
  };

  private setSharp(sharp: number) {
    const { clientWidth, clientHeight } = this.canvas;
    this.sharp = sharp;
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, sharp));
    this.renderer.setSize(clientWidth, clientHeight, false);
  }

  private draw = (time: number) => {
    const seconds = Math.min((time - this.time) / 1000, 0.05);
    this.time = time;
    const moved = this.roam.update(seconds);
    if (moved) this.again = AGAIN;
    const sharp = moved ? SHARP.moving : SHARP.still;
    if (moved || this.redraw || sharp !== this.sharp) {
      if (sharp !== this.sharp) this.setSharp(sharp);
      this.redraw = false;
      this.renderer.render(this.scene, this.camera);
    }
    this.frame = requestAnimationFrame(this.draw);
  };

  dispose() {
    if (this.lifetime.signal.aborted) return;
    this.lifetime.abort();
    cancelAnimationFrame(this.frame);
    this.observer.disconnect();
    this.covers.onChange = this.photoCovers.onChange = () => {};
    this.splats?.dispose();
    this.cabin?.dispose();
    this.splats = this.cabin = undefined;
    this.scene.clear();
    this.renderer.dispose();
    this.renderer.forceContextLoss();
  }
}
