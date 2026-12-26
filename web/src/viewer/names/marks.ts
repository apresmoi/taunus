// What is lit up and named on the model. Several things can ask for that at the same time: the part
// that was chosen, the one the pointer is over, the suspects of a diagnosis, the microphones.

import type { Vector3 } from 'three';
import type { TagKind, Tags } from './tags';

/** `Part` is whatever the page's model is made of. */
export interface Mark<Part> {
  name: string;
  /** The spot that the name points at. */
  spot: Vector3;
  kind: TagKind;
  /** What to light up on the model. Empty if it does not show there. */
  parts: Part[];
}

export class Marks<Part> {
  private readonly wanted = new Map<string, Mark<Part>[]>();

  constructor(
    private readonly parts: { light(lit: Part[], faintly: Part[]): void },
    private readonly tags: Tags,
    private readonly onChange: () => void,
  ) {}

  /** Replaces what one of them has asked for. */
  set(who: string, marks: Mark<Part>[]) {
    if (!marks.length && !this.wanted.get(who)?.length) return;
    this.wanted.set(who, marks);
    // The same name only once. Being chosen counts for more than being a suspect.
    const shown = new Map<string, Mark<Part>>();
    for (const mark of [...this.wanted.values()].flat()) {
      if (mark.kind !== 'suspect' || !shown.has(mark.name)) shown.set(mark.name, mark);
    }
    const all = [...shown.values()];
    const lit = (kinds: TagKind) => all.flatMap(({ kind, parts }) => (kind === kinds ? parts : []));
    this.parts.light(lit('part'), lit('suspect'));
    this.tags.show(all);
    this.onChange();
  }

  /** Takes the names along when parts have moved. */
  follow(spotOf: (part: Part) => Vector3) {
    for (const { parts, spot } of [...this.wanted.values()].flat()) {
      if (parts.length) spot.copy(spotOf(parts[0]));
    }
    this.onChange();
  }
}
