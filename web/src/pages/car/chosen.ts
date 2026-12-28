// The chosen part, as the address has it: ?part=engine:piston-1 is one part, ?kind=engine:piston-1 everything
// that is the same thing, ?whole=distributor-housing all that comes off the car with it, and ?part=water-pump what the
// diagnosis guide calls by that name.

import type { Guide, GuidePart } from '../../data/guide';
import type { PartInfo } from '../../features/parts/PartCard';
import { t } from '../../lang';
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
  manual: t('True to size, from the workshop manual'),
  catalogue: t('True to size, from the parts catalogue'),
  scan: t('Measured on a real car'),
  drawing: t("Proportions from Ford's drawing"),
  estimated: t('Size estimated'),
};

export function chosenIn(address: URLSearchParams, viewer: CarViewer, guide: Guide): Chosen | null {
  const whole = address.has('whole') && viewer.scene.whole(address.get('whole')!);
  if (whole) {
    const { assembly: { name, other }, parts } = whole;
    const [main] = parts;
    // What is known about its main part alone is not about all of it.
    const info = { ...describe({ ...main, name, other }, guide.parts.find((one) => isSame(one, main))), node: undefined };
    return { info, mark: viewer.markOf(parts, name), part: main };
  }
  const key = address.get('part') ?? address.get('kind');
  if (!key) return null;
  const known = guide.parts.find(({ id }) => id === key);
  if (known) {
    const mark = viewer.diagnosis.marksFor(known)[0] ?? null;
    return { info: known, mark, part: mark?.parts[0] };
  }
  const { parts: here, allParts } = viewer.scene;
  const part = here.find((other) => keyOf(other) === key) ?? allParts.find((other) => keyOf(other) === key);
  if (!part) return null;
  const { name, parts } = address.has('kind') ? groupEqual(here.includes(part) ? here : allParts).find((kind) => kind.parts.includes(part))! : { name: part.name, parts: [part] };
  return { info: describe({ ...part, name }, guide.parts.find((other) => isSame(other, part))), mark: viewer.markOf(parts, name), part };
}

function describe(part: CarPart, known?: GuidePart): PartInfo {
  return {
    ...known,
    node: part.node,
    group: part.group,
    id: known?.id ?? part.id,
    name: part.name,
    other: part.other,
    catalogue: part.catalogue ?? known?.catalogue,
    size: SIZES[part.exact ?? ''],
  };
}
