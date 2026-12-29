import { useEffect } from 'react';
import type { Running } from '../../../viewer/car/running';
import { isStage } from '../Dock';

const STILL = 2500; // milliseconds without the mouse
const GOES = 1.5; // m/s

/**
 * Whoever drives looks at the road. So as long as it goes and nobody moves the mouse, `data-calm` on the page lets the bars
 * over the picture fade. A finger on the picture or the mouse brings them back, and so do the keys that lead to buttons.
 */
export function useCalm(running: Running, isWanted: boolean) {
  useEffect(() => {
    if (!isWanted) return;
    const { dataset } = document.documentElement;
    const stop = new AbortController();
    const { signal } = stop;
    let last = performance.now();
    const show = () => {
      last = performance.now();
      delete dataset.calm;
    };
    window.addEventListener('pointermove', ({ pointerType, buttons, movementX, movementY }) => {
      // With a button down it looks around. And a browser also tells of a mouse that rests, when something changes under it.
      if (pointerType === 'mouse' && !buttons && (movementX || movementY)) show();
    }, { signal });
    window.addEventListener('pointerdown', ({ target }) => isStage(target) && show(), { signal });
    window.addEventListener('keydown', ({ key }) => (key === 'Tab' || key === 'Escape') && show(), { signal });
    const unwatch = running.watch((sight) => {
      if ('calm' in dataset || performance.now() - last < STILL) return;
      const isBusy = document.querySelector('[aria-haspopup][aria-expanded="true"], input:focus') !== null;
      if (isBusy || Math.abs(sight.get('roadSpeed')) < GOES) last = performance.now();
      else dataset.calm = '';
    });
    return () => {
      stop.abort();
      unwatch();
      show();
    };
  }, [running, isWanted]);
}
