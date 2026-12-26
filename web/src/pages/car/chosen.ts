// The chosen part, as the address has it: ?part=engine:piston-1 is one part, ?kind=engine:piston-1 everything
// that is the same thing, and ?part=water-pump what the diagnosis guide calls by that name.

import type { Guide, GuidePart } from '../../data/guide';
import type { PartInfo } from '../../features/parts/PartCard';
import { keyOf } from '../../viewer/car/apart';
import type { CarPart } from '../../viewer/car/car-scene';
import type { CarViewer } from '../../viewer/car/car-viewer';
import { isSame } from '../../viewer/car/diagnosis';
import { groupEqual } from '../../viewer/car/kinds';
import type { Mark } from '../../viewer/names/marks';

export interface Chosen {
  info: PartInfo;
  /** Null for something of the guide that isn't on the models at all. */
  mark: Mark<CarPart> | null;
  /** The part on the models. The first, if there are several. */
  part?: CarPart;
}

const SIZES: Record<string, string> = {
  manual: 'True to size, from the workshop manual',
  catalogue: 'True to size, from the parts catalogue',
  scan: 'Measured on your car',
  drawing: "Proportions from Ford's drawing",
  estimated: 'Size estimated',
};

export function chosenIn(address: URLSearchParams, viewer: CarViewer, guide: Guide): Chosen | null {
  const key = address.get('part') ?? address.get('kind');
  if (!key) return null;
  const known = guide.parts.find(({ id }) => id === key);
  if (known) return { info: known, mark: viewer.diagnosis.marksFor(known)[0] ?? null };
  const part = viewer.scene.parts.find((other) => keyOf(other) === key);
  if (!part) return null;
  const { name, parts } = address.has('kind') ? groupEqual(viewer.scene.parts).find((kind) => kind.parts.includes(part))! : { name: part.name, parts: [part] };
  return { info: describe({ ...part, name }, guide.parts.find((other) => isSame(other, part))), mark: viewer.markOf(parts, name), part };
}

function describe(part: CarPart, known?: GuidePart): PartInfo {
  const size = SIZES[part.exact ?? ''];
  return {
    ...known,
    node: part.node,
    group: part.group,
    id: known?.id ?? part.id,
    name: part.name,
    es: part.es,
    catalogue: part.catalogue ?? known?.catalogue,
    size: size && (part.source ? `${size}: ${part.source}` : size),
  };
}
