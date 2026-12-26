import { createContext, type CSSProperties, type ReactNode, useContext, useEffect, useRef, useState } from 'react';
import { classes } from './classes';
import styles from './Menu.module.css';

const CloseContext = createContext<() => void>(() => {});

/** A button that opens a short list of choices. `lit` marks it while something in the list is switched on. */
export function Menu({ name, lit = false, children }: { name: string; lit?: boolean; children: ReactNode }) {
  const [open, setOpen] = useState(false);
  const place = useRef<HTMLDivElement>(null);
  const button = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (!open) return;
    const shut = (event: PointerEvent) => {
      if (!place.current!.contains(event.target as Node)) setOpen(false);
    };
    document.addEventListener('pointerdown', shut);
    return () => document.removeEventListener('pointerdown', shut);
  }, [open]);
  return (
    <div
      ref={place}
      className={styles.menu}
      onKeyDown={(event) => {
        if (event.key !== 'Escape' || !open) return;
        setOpen(false);
        button.current!.focus();
      }}
    >
      <button ref={button} type="button" className={classes(styles.button, lit && styles.lit)} aria-haspopup="true" aria-expanded={open} onClick={() => setOpen(!open)}>
        {name}
      </button>
      {open && (
        <CloseContext value={() => setOpen(false)}>
          <div className={styles.choices}>{children}</div>
        </CloseContext>
      )}
    </div>
  );
}

/** Something to choose. The menu closes after it. */
export function Choice({ onChoose, children }: { onChoose: () => void; children: ReactNode }) {
  const close = useContext(CloseContext);
  return (
    <button
      type="button"
      onClick={() => {
        close();
        onChoose();
      }}
    >
      {children}
    </button>
  );
}

/** Something to switch on or off, with a remark and a sign in a colour of its own. The menu stays open. */
export function Switch({ on, onSwitch, note, color, children }: { on: boolean; onSwitch: (on: boolean) => void; note?: string; color?: string; children: ReactNode }) {
  return (
    <button type="button" aria-pressed={on} style={color ? ({ '--sign': color } as CSSProperties) : undefined} onClick={() => onSwitch(!on)}>
      {children}
      {note && <span>{note}</span>}
    </button>
  );
}
