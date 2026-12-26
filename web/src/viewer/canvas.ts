import styles from './canvas.module.css';

/**
 * Puts a canvas of its own for a 3D view into `host`, and takes it away on the signal. A canvas whose WebGL context
 * was given back can't get another, so every view needs a new one, also when React runs an effect twice.
 */
export function addCanvas(host: HTMLElement, label: string, signal: AbortSignal): HTMLCanvasElement {
  const canvas = document.createElement('canvas');
  canvas.className = styles.canvas;
  canvas.setAttribute('role', 'img');
  canvas.setAttribute('aria-label', label);
  host.prepend(canvas);
  signal.addEventListener('abort', () => canvas.remove());
  return canvas;
}
