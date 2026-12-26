import { useDeferredValue, useEffect, useMemo, useRef, useState } from 'react';
import { useCover } from '../../ui/covers';
import { Row } from '../../ui/Row';
import { SearchField } from '../../ui/SearchField';
import { plain, wordsOf } from '../../ui/words';
import { keyOf } from '../../viewer/car/apart';
import { groupEqual } from '../../viewer/car/kinds';
import styles from './Finder.module.css';
import { planPath, useGo, useViewer } from './viewer';

const MOST = 9; // results at the same time

/** A field that finds parts by their English or Spanish names. */
export function Finder({ onPlans }: { onPlans: boolean }) {
  const viewer = useViewer();
  const go = useGo();
  const [text, setText] = useState('');
  const [open, setOpen] = useState(false);
  const place = useRef<HTMLDivElement>(null);
  // Equal parts, such as the four pistons, are listed once.
  const kinds = useMemo(
    () =>
      groupEqual(viewer.scene.parts.filter(({ standIn }) => !standIn)).map(({ name, parts: [part] }) => ({
        name,
        part,
        unit: viewer.plans.unitOf(part),
        plain: [plain(name), plain(part.es)],
      })),
    [viewer],
  );
  const query = useDeferredValue(text).trim();
  const found = useMemo(() => {
    const words = wordsOf(query);
    if (!words.length) return [];
    // First what begins with it, and the shorter names before the longer ones
    const begins = (kind: (typeof kinds)[number]) => Number(kind.plain.some((name) => name.startsWith(words[0])));
    return kinds
      .filter((kind) => words.every((word) => kind.plain.some((name) => name.includes(word))))
      .sort((one, other) => begins(other) - begins(one) || one.name.length - other.name.length);
  }, [kinds, query]);

  useEffect(() => {
    if (!open) return;
    const shut = (event: PointerEvent) => {
      if (!place.current!.contains(event.target as Node)) setOpen(false);
    };
    document.addEventListener('pointerdown', shut);
    return () => document.removeEventListener('pointerdown', shut);
  }, [open]);

  const choose = ({ part, unit }: (typeof kinds)[number]) => {
    setOpen(false);
    setText('');
    (document.activeElement as HTMLElement | null)?.blur();
    go(`${onPlans && unit ? planPath(viewer.plans.planOf(unit), unit) : ''}?kind=${keyOf(part)}`);
  };
  return (
    <div ref={useCover(undefined, place)} className={styles.finder}>
      <SearchField
        className={styles.field}
        label="Find a part or a hose"
        placeholder="Find a part or a hose"
        value={text}
        onChange={(event) => {
          setText(event.target.value);
          setOpen(true);
        }}
        onFocus={() => setOpen(true)}
        onKeyDown={(event) => {
          if (event.key === 'Enter' && found.length) choose(found[0]);
          if (event.key === 'Escape') setOpen(false);
        }}
      />
      {open && query && (
        <div className={styles.results}>
          {found.slice(0, MOST).map((kind) => (
            <Row key={keyOf(kind.part)} onClick={() => choose(kind)} note={kind.unit?.name}>
              {kind.name}
              <br />
              <small className={styles.spanish}>{kind.part.es}</small>
            </Row>
          ))}
          {found.length > MOST && <p>and {found.length - MOST} more</p>}
          {!found.length && <p>No part has these words in its name.</p>}
        </div>
      )}
    </div>
  );
}
