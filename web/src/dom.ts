// Small helpers for building parts of the page in code.

import { here } from './here';

type Content = (Node | string)[];

export function make<K extends keyof HTMLElementTagNameMap>(
  tag: K,
  className = '',
  ...content: Content
): HTMLElementTagNameMap[K] {
  const element = document.createElement(tag);
  if (className) element.className = className;
  element.append(...content);
  return element;
}

export function makeButton(className: string, onClick: () => void, ...content: Content): HTMLButtonElement {
  const button = make('button', className, ...content);
  button.type = 'button';
  button.addEventListener('click', onClick);
  return button;
}

/** A link that opens beside this page, so that the place in the diagnosis is kept. */
export function makeLink(href: string, ...content: Content): HTMLAnchorElement {
  const link = make('a', '', ...content);
  link.href = href;
  link.target = '_blank';
  return link;
}

/** The same to a page of the scanned books, or only its words where they are missing. */
export function makeBookLink(href: string, text: string): Node | string {
  return here.books ? makeLink(href, text) : text;
}

/** A picture in the owner's files, or nothing where they are missing. */
export function makePicture(source: string, alt = ''): HTMLImageElement[] {
  if (!here.photos) return [];
  const picture = make('img');
  picture.src = source;
  picture.alt = alt;
  return [picture];
}
