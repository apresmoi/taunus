import { useEffect, useRef, useState } from 'react';
import { t } from '../lang';
import { classes } from './classes';
import styles from './CopyButton.module.css';

/** Copies a text, such as a part number, and says so for a moment. */
export function CopyButton({ text, children = t('Copy'), className }: { text: string; children?: string; className?: string }) {
  const [state, setState] = useState<'copied' | 'failed' | null>(null);
  const button = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (!state) return;
    const timer = setTimeout(() => setState(null), 1600);
    return () => clearTimeout(timer);
  }, [state]);
  return (
    <button
      ref={button}
      type="button"
      className={classes(styles.copy, state === 'copied' && styles.done, className)}
      aria-label={t('Copy {text}', { text })}
      onClick={async () => setState((await copy(text, button.current!)) ? 'copied' : 'failed')}
    >
      {state === 'copied' ? t('Copied') : state === 'failed' ? t('Select it') : children}
    </button>
  );
}

async function copy(text: string, beside: HTMLElement): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    // Browsers only allow the above on https and localhost. The field has to be beside the button: while
    // a dialog is open, nothing outside it can be selected.
    const field = document.createElement('textarea');
    field.value = text;
    field.style.position = 'fixed';
    field.style.opacity = '0';
    beside.after(field);
    field.select();
    const copied = document.execCommand('copy');
    field.remove();
    return copied;
  }
}
