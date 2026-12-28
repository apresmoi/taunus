// The car in 3D, for the components of its page.

import { createContext, useContext } from 'react';
import { type NavigateOptions, useNavigate } from 'react-router';
import { useStore } from 'zustand';
import { useCar } from '../../cars/car';
import { asShown } from '../../cars/shown';
import type { Plan, Unit } from '../../viewer/car/apart';
import type { CarState, CarViewer } from '../../viewer/car/car-viewer';

export const ViewerContext = createContext<CarViewer | null>(null);

export function useViewer(): CarViewer {
  return useContext(ViewerContext)!; // the page only shows its components once the car is there
}

export function useCarState<Value>(select: (state: CarState) => Value): Value {
  return useStore(useViewer().state, select);
}

/** Goes to an address of this page, such as plans/engine. */
export function useGo(): (path: string, options?: NavigateOptions) => void {
  const { id } = useCar();
  const navigate = useNavigate();
  return (path, options) => navigate(asShown(`/${id}/${path}`), options);
}

/** The address of the sheet with all plans, of one of them, or of an assembly in it. */
export function planPath(plan: Plan | null, unit: Unit | null): string {
  return ['plans', plan?.id, unit?.id].filter(Boolean).join('/');
}

/** An address with another part chosen in it, a whole assembly by its main part, or nothing. Everything else that it says stays. */
export function withPart(address: URLSearchParams, part: string | null, whole?: string): URLSearchParams {
  const next = new URLSearchParams(address);
  next.delete('kind');
  next.delete('whole');
  next.delete('part');
  if (part) next.set('part', part);
  if (whole) next.set('whole', whole);
  return next;
}
