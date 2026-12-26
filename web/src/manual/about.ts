// What stands beside the cover: what the book is good for on this car, and where not to trust it.

import { make } from '../dom';
import type { Book } from './manual';
import { catalogueLink, convertedText } from './value-view';

export function about({ about, example: [printed, converted], missing }: Book): HTMLElement {
  return make(
    'div',
    'about',
    make('p', '', about),
    make('p', '', 'The scan is what counts. Choose a value, and a frame shows where the page prints it.'),
    make(
      'ul',
      'key',
      make('li', '', make('b', '', printed), ' is what the book prints.'),
      make('li', '', convertedText(converted), ' is converted.'),
      make('li', 'doubtful', make('b', '', 'Not certain. '), 'Something can’t be read, or the book prints it wrongly.'),
      make('li', 'depends', make('b', '', 'On this car. '), 'Something is different from what the book describes.'),
    ),
    make('h3', '', 'What this car has and the book doesn’t know'),
    make('ul', 'unknown', ...missing.map(([text, catalogue]) => make('li', '', text, ...(catalogue ? [' ', catalogueLink(catalogue)] : [])))),
  );
}
