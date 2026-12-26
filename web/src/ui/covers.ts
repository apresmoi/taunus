// Lets components say that they lie over a page's 3D view.

import { createContext, type RefCallback, type RefObject, useCallback, useContext } from 'react';
import type { Covers, Edge } from '../viewer/covers';

export const CoversContext = createContext<Covers | null>(null);

/**
 * A ref for something that lies over the 3D view, and which side of it that takes. Without a view it does nothing.
 * `elementRef` is filled too, for a component that needs its element itself.
 */
export function useCover(edge?: Edge, elementRef?: RefObject<HTMLElement | null>): RefCallback<HTMLElement> {
  const covers = useContext(CoversContext);
  return useCallback(
    (element) => {
      if (elementRef) elementRef.current = element;
      if (element) return covers?.add(element, edge);
    },
    [covers, edge, elementRef],
  );
}
