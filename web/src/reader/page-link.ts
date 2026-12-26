// Links to pages of a book that its viewer opens itself. They also work in a new tab.

import { make } from '../dom';

export function pageLink(address: string, text: string, open: () => void): HTMLAnchorElement {
  const link = make('a', '', text);
  link.href = address;
  link.addEventListener('click', (event) => {
    if (event.metaKey || event.ctrlKey || event.shiftKey) return;
    event.preventDefault();
    open();
  });
  return link;
}
