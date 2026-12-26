// The controls and messages that the pages share around the 3D view.

import type { Rect } from './flying';
import type { Viewpoint } from './viewpoints';

export function find<T extends HTMLElement = HTMLElement>(selector: string): T {
  return document.querySelector<T>(selector)!;
}

/** What every page has: the 3D view, and messages while it loads. */
export class Page {
  readonly canvas = find<HTMLCanvasElement>('#view');

  onReset: () => void = () => {};

  constructor() {
    document.querySelector('#reset')?.addEventListener('click', () => this.onReset());
    find('#retry').addEventListener('click', () => location.reload());
    this.canvas.addEventListener('pointerdown', () => this.hideHint(), { once: true });
    this.canvas.addEventListener('wheel', () => this.hideHint(), { once: true });
  }

  showProgress(loaded: number, total: number) {
    if (!total) return; // some servers do not say how large the file is
    const percent = Math.min(100, Math.round((loaded / total) * 100));
    this.say(percent < 100 ? `Loading the model… ${percent}%` : 'Preparing the model…');
    find('#bar div').style.width = `${percent}%`;
  }

  ready() {
    document.body.dataset.state = 'ready';
  }

  fail(message: string) {
    this.say(message);
    document.body.dataset.state = 'failed';
  }

  private say(message: string) {
    find('#status p').textContent = message;
  }

  private hideHint() {
    find('#hint').classList.add('done');
  }
}

/** A page with a strip of photos, each of which can be laid over the 3D view. */
export class Ui extends Page {
  onPhoto: (index: number) => void = () => {};
  onClose: () => void = () => {};

  private readonly tools = find('#tools');
  private readonly strip = find('#strip');
  private readonly compare = find('#compare');
  private readonly frame = find('#frame');
  private readonly fade = find<HTMLInputElement>('#fade');
  private thumbnails: HTMLButtonElement[] = [];

  /** `photos` is the folder with the web copies of the photos. */
  constructor(private readonly photos: string) {
    super();
    find('#close').addEventListener('click', () => this.onClose());
    window.addEventListener('keydown', (event) => {
      if (event.key === 'Escape') this.onClose();
    });
    this.fade.addEventListener('input', () => this.applyFade());

    // An ordinary mouse wheel can only scroll up and down.
    this.strip.addEventListener(
      'wheel',
      (event) => {
        if (Math.abs(event.deltaY) <= Math.abs(event.deltaX)) return;
        event.preventDefault();
        this.strip.scrollBy({ left: event.deltaY, behavior: 'instant' });
      },
      { passive: false },
    );
  }

  /** Fills the strip, and shows the page. */
  showPhotos(viewpoints: Viewpoint[]) {
    this.thumbnails = viewpoints.map((viewpoint, index) => this.makeThumbnail(viewpoint, index));
    this.strip.append(...this.thumbnails);
    this.ready();
  }

  // The areas of the window that the controls leave free

  /** For the model, which may run behind the buttons at the top. */
  modelArea(): Rect {
    return { x: 0, y: 0, width: this.canvas.clientWidth, height: this.strip.getBoundingClientRect().top };
  }

  /** For a photo, which should not be covered at all. */
  photoArea(): Rect {
    const y = this.tools.getBoundingClientRect().bottom + 8;
    const bottom = this.compare.getBoundingClientRect().top - 8;
    return { x: 0, y, width: this.canvas.clientWidth, height: Math.max(bottom - y, 50) };
  }

  // Photos

  /** Marks a photo as chosen while the camera flies there. */
  choosePhoto(index: number) {
    document.body.dataset.photo = 'ahead';
    find('#photo-name').textContent = `Photo ${index + 1}`;
    mark(this.thumbnails, index);
  }

  /** Lays the photo over the 3D view, as opaque as the slider says. */
  showPhoto(image: HTMLImageElement, frame: Rect) {
    this.frame.replaceChildren(image);
    this.placePhoto(frame);
    this.applyFade();
    document.body.dataset.photo = 'here';
  }

  placePhoto(frame: Rect) {
    this.frame.style.left = `${frame.x}px`;
    this.frame.style.top = `${frame.y}px`;
    this.frame.style.width = `${frame.width}px`;
    this.frame.style.height = `${frame.height}px`;
  }

  hidePhoto() {
    delete document.body.dataset.photo;
    mark(this.thumbnails, -1);
  }

  /** Starts loading a photo. Until it is there, its thumbnail stands in for it. */
  loadPhoto(file: string): HTMLImageElement {
    const image = new Image();
    image.alt = '';
    image.style.backgroundImage = `url("${this.photos}thumbs/${file}")`;
    image.src = `${this.photos}large/${file}`;
    return image;
  }

  private applyFade() {
    const image = this.frame.querySelector('img');
    if (image) image.style.opacity = String(this.fade.valueAsNumber / 100);
  }

  private makeThumbnail({ file, width, height }: Viewpoint, index: number): HTMLButtonElement {
    const button = document.createElement('button');
    button.type = 'button';
    button.dataset.number = String(index + 1);
    button.title = `Fly to photo ${index + 1}`;
    button.style.aspectRatio = `${width} / ${height}`;
    button.addEventListener('click', () => this.onPhoto(index));
    const image = new Image();
    image.alt = '';
    image.draggable = false;
    image.src = `${this.photos}thumbs/${file}`;
    button.append(image);
    return button;
  }
}

/** Marks one of a row or list of buttons and brings it into view. */
export function mark(buttons: HTMLButtonElement[], index: number) {
  for (const [i, button] of buttons.entries()) {
    if (i === index) button.setAttribute('aria-current', 'true');
    else button.removeAttribute('aria-current');
  }
  buttons[index]?.scrollIntoView({ block: 'nearest', inline: 'center' });
}
