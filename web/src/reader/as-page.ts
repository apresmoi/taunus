// A book as a page of its own. The address follows what it shows, and the other way round.

import { find } from '../ui';
import { addressOf, placeAt, type Viewer } from './address';

/** `load` makes the viewer in the element it is given. */
export function showAsPage(load: (element: HTMLElement) => Promise<Viewer>) {
  find('#retry').addEventListener('click', () => location.reload());
  load(find('#book')).then(follow, (error) => {
    console.error(error);
    find('#status p').textContent = 'The book could not be loaded.';
    document.body.dataset.state = 'failed';
  });
}

function follow(viewer: Viewer) {
  viewer.onMove = (place) => {
    const address = place ? `#${addressOf(place)}` : location.pathname + location.search;
    if (address === (location.hash || location.pathname + location.search)) return;
    // The back button leads to the last page, not to everything that was looked at on this one.
    const samePage = place && placeAt(location.hash)?.page === place.page;
    if (samePage) history.replaceState(null, '', address);
    else history.pushState(null, '', address);
  };
  const followAddress = () => viewer.open(placeAt(location.hash));
  window.addEventListener('popstate', followAddress);
  document.body.dataset.state = 'ready';
  followAddress();
}
