// The cabin: a photographic 3D scene (a Gaussian splat) that you visit from photo to photo.

import { SparkRenderer, SplatMesh } from '@sparkjsdev/spark';
import { Color, PerspectiveCamera, Scene, type Vector4Tuple, WebGLRenderer } from 'three';
import { listen } from './input';
import { Roam } from './roam';
import { find, Ui } from './ui';
import { fitPhoto, loadViewpoints, poseInFrame, type Viewpoint } from './viewpoints';

const files = `${import.meta.env.BASE_URL}car/`;
const ui = new Ui(`${files}photos/`);

start().catch((error) => {
  console.error(error);
  ui.fail('The cabin could not be loaded.');
});

async function start() {
  const renderer = new WebGLRenderer({ canvas: ui.canvas });
  const scene = new Scene();
  scene.background = new Color(0x2b2d30); // the same as in style.css
  const camera = new PerspectiveCamera(50, 1, 0.02, 400);
  const roam = new Roam(camera);
  let redraw = true;
  scene.add(new SparkRenderer({ renderer, onDirty: () => (redraw = true) }));

  const [viewpoints, level] = await Promise.all([
    loadViewpoints(`${files}inside.json`),
    fetch(`${files}level.json`).then((response) => response.json() as Promise<{ rotation: Vector4Tuple }>),
  ]);
  const cabin = new SplatMesh({
    url: `${files}inside.spz`,
    onProgress: (event) => ui.showProgress(event.loaded, event.total),
  });
  // The scene was solved in the engine's coordinates, in which the road slopes a little.
  cabin.quaternion.fromArray(level.rotation);
  scene.add(cabin);
  await cabin.initialized;

  listen(ui.canvas, roam, { onTap: () => {}, onDoubleTap: () => {}, onHover: () => {} });

  // Going from photo to photo

  let current = 0;
  let photo: Viewpoint | null = null;
  const visit = (index: number, seconds = 1.4) => {
    const chosen = viewpoints[index];
    if (chosen === photo) return;
    current = index;
    photo = chosen;
    const image = ui.loadPhoto(chosen.file);
    ui.choosePhoto(index);
    roam.hold(
      () => poseInFrame(chosen, fitPhoto(chosen, ui.photoArea()), chosen.distance ?? 1),
      seconds,
      () => ui.showPhoto(image, fitPhoto(chosen, ui.photoArea())),
    );
  };
  const step = (by: number) => visit((current + by + viewpoints.length) % viewpoints.length);
  ui.onPhoto = (index) => visit(index);
  ui.onClose = () => roam.letGo();
  roam.onRelease = () => {
    photo = null;
    ui.hidePhoto();
  };
  find('#previous').addEventListener('click', () => step(-1));
  find('#next').addEventListener('click', () => step(1));
  window.addEventListener('keydown', (event) => {
    if (event.target instanceof HTMLInputElement) return;
    if (event.key === 'ArrowLeft') step(-1);
    if (event.key === 'ArrowRight') step(1);
  });

  // Drawing

  const resize = () => {
    const { clientWidth, clientHeight } = ui.canvas;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.5));
    renderer.setSize(clientWidth, clientHeight, false);
    roam.resize(clientWidth, clientHeight, ui.modelArea());
    if (photo) ui.placePhoto(fitPhoto(photo, ui.photoArea()));
    redraw = true;
  };
  let last = 0;
  const draw = (time: number) => {
    const seconds = Math.min((time - last) / 1000, 0.05);
    last = time;
    if (roam.update(seconds) || redraw) {
      redraw = false;
      renderer.render(scene, camera);
    }
    requestAnimationFrame(draw);
  };

  ui.showPhotos(viewpoints);
  resize();
  new ResizeObserver(resize).observe(ui.canvas);
  visit(viewpoints.findIndex(({ file }) => file.includes('162302')), 0);
  requestAnimationFrame(draw);
}
