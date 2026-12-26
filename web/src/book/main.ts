// The parts book as a page of its own: book.html#242/3 is page 242, number 3.

import { showAsPage } from '../reader/as-page';
import { Shop } from '../shop';
import { Book } from './book';
import { BookViewer } from './viewer';

const files = import.meta.env.BASE_URL;

showAsPage(async (element) => {
  const [book, shop] = await Promise.all([Book.load(`${files}book/`), Shop.load(`${files}shop/`)]);
  return new BookViewer(element, book, shop);
});
