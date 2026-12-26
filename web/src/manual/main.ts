// A manual as a page of its own: manual.html#254 is page 254, manual.html#50/24 figure 24 there. The page
// says which of the manuals it shows.

import { showAsPage } from '../reader/as-page';
import { Manual } from './manual';
import { ManualViewer } from './viewer';

showAsPage(async (element) => new ManualViewer(element, await Manual.load(import.meta.env.BASE_URL, element.dataset.book!)));
