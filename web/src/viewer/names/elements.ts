// The names on a 3D view are elements of their own, outside React: they move with every picture.

import styles from './names.module.css';

export function make<K extends keyof HTMLElementTagNameMap>(tag: K, className = '', ...content: (Node | string)[]): HTMLElementTagNameMap[K] {
  const element = document.createElement(tag);
  if (className) element.className = className;
  element.append(...content);
  return element;
}

export function makeButton(className: string, onClick: () => void, ...content: (Node | string)[]): HTMLButtonElement {
  const button = make('button', className, ...content);
  button.type = 'button';
  button.addEventListener('click', onClick);
  return button;
}

/** A layer over the 3D view in `host` for names, until the signal takes it away. */
export function addLayer(host: HTMLElement, signal: AbortSignal): HTMLElement {
  const layer = make('div', styles.layer);
  host.append(layer);
  signal.addEventListener('abort', () => layer.remove());
  return layer;
}
