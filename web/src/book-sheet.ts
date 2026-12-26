// The books on a sheet over the 3D view. Links to them open here instead of on pages of their own, so
// that the place in the diagnosis is kept.

import { make, makeButton } from './dom';
import { placeAt, type Viewer } from './reader/address';
import { Shop } from './shop';

/** `files` is where the data of the books is. A book is only loaded for the first link to it. */
export function openBooksOverPage(files: string) {
  const manual = (name: string) => async (room: HTMLElement): Promise<Viewer> => {
    const [{ ManualViewer }, { Manual }] = await Promise.all([import('./manual/viewer'), import('./manual/manual')]);
    return new ManualViewer(room, await Manual.load(files, name));
  };
  const books = [
    {
      page: 'book.html',
      name: 'Parts catalogue',
      load: async (room: HTMLElement): Promise<Viewer> => {
        const [{ BookViewer }, { Book }] = await Promise.all([import('./book/viewer'), import('./book/book')]);
        const [book, shop] = await Promise.all([Book.load(`${files}book/`), Shop.load(`${files}shop/`)]);
        return new BookViewer(room, book, shop);
      },
    },
    { page: 'manual.html', name: 'Workshop manual', load: manual('manual') },
    { page: 'owner.html', name: "Owner's manual", load: manual('owner') },
  ].map((book) => ({ ...book, room: make('div', 'room'), viewer: null as Promise<Viewer> | null }));

  const close = makeButton('close', () => sheet.close(), '×');
  close.setAttribute('aria-label', 'Close the book');
  const sheet = make('dialog', 'book-sheet', ...books.map(({ room }) => room), close);
  document.body.append(sheet);
  sheet.addEventListener('click', (event) => {
    if (event.target === sheet) sheet.close(); // beside the book
  });

  document.addEventListener('click', async (event) => {
    const link = (event.target as Element).closest<HTMLAnchorElement>('a[href*=".html#"]');
    const book = link && books.find(({ page }) => link.pathname.endsWith(`/${page}`));
    const elsewhere = event.metaKey || event.ctrlKey || event.shiftKey || event.altKey; // a new tab or window
    if (!book || elsewhere || event.defaultPrevented) return; // links within a book are its own business
    event.preventDefault();
    for (const { room } of books) room.hidden = room !== book.room;
    sheet.setAttribute('aria-label', book.name);
    if (!sheet.open) sheet.showModal();
    try {
      book.viewer ??= book.load(book.room);
      (await book.viewer).open(placeAt(link.hash));
    } catch (error) {
      console.error(error);
      location.href = link.href;
    }
  });
}
