import { t } from '../../lang';
import { type ReactNode, useEffect, useEffectEvent, useLayoutEffect, useRef, useState } from 'react';
import { classes } from '../../ui/classes';
import { type Area, type Callout, Drawing, type Picture } from './drawing';
import styles from './Reader.module.css';

interface ReaderProps {
  className: string;
  contents: ReactNode;
  open: boolean;
  back: string;
  onBack: () => void;
  heading: string;
  subheading: string;
  picture: Picture;
  description: string;
  buttons?: ReactNode;
  note?: string;
  callouts?: Callout[];
  onChoose?: (callout: Callout) => void;
  numbers?: string[];
  illustration?: Area;
  outline?: Area[];
  onStep?: (step: -1 | 1) => void;
  children: ReactNode;
}

/** The same reader fills a window or a sheet. Its own width decides whether the contents stay in sight. */
export function Reader(props: ReaderProps) {
  const { contents, open, back, onBack, heading, subheading, picture, description, buttons, note, numbers, illustration, outline, onStep, children } = props;
  const layout = useRef<HTMLDivElement>(null);
  const surface = useRef<HTMLDivElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const spots = useRef<HTMLDivElement>(null);
  const drawing = useRef<Drawing | null>(null);
  const [strayed, setStrayed] = useState(false);
  const share = useRef(0);
  const divide = (height: number) => {
    share.current = height;
    layout.current!.style.setProperty('--drawing', height ? `${height / (1 - height)}fr` : '');
  };
  const makeRoom = () => {
    if (share.current > 0.75) divide(0);
  };
  const choose = useEffectEvent((callout: Callout) => {
    if (!callout.leadsTo) makeRoom();
    props.onChoose?.(callout);
  });

  useLayoutEffect(() => {
    const view = new Drawing(surface.current!, canvas.current!, spots.current!);
    drawing.current = view;
    view.onChoose = choose;
    view.onStray = setStrayed;
    return () => {
      view.destroy();
      drawing.current = null;
    };
  }, []);

  const show = useEffectEvent(() => {
    const view = drawing.current!;
    view.covered = buttons ? 50 : 0;
    view.show(picture, props.callouts ?? []);
  });
  useLayoutEffect(() => show(), [picture.url]);
  useLayoutEffect(() => {
    if (numbers) drawing.current!.mark(numbers);
  }, [numbers, picture.url]);
  useLayoutEffect(() => {
    if (outline) {
      if (outline.length) makeRoom();
      drawing.current!.outline(outline);
    }
  }, [outline, picture.url]);
  useLayoutEffect(() => {
    if (illustration) drawing.current!.look(illustration);
  }, [illustration, picture.url]);

  const step = useEffectEvent((event: KeyboardEvent) => {
    if (event.altKey || event.ctrlKey || event.metaKey || event.target instanceof HTMLInputElement) return;
    if (!layout.current?.offsetParent || !surface.current?.offsetWidth) return;
    if (event.key === 'ArrowLeft') onStep?.(-1);
    if (event.key === 'ArrowRight') onStep?.(1);
  });
  const manual = Boolean(onStep);
  useEffect(() => {
    if (!manual) return;
    document.addEventListener('keydown', step);
    return () => document.removeEventListener('keydown', step);
  }, [manual]);

  return (
    <div className={classes(styles.book, props.className)}>
      <div className={styles.layout} ref={layout} data-show={open ? 'page' : 'contents'}>
        {contents}
        <header>
          <button type="button" className={styles.back} onClick={onBack}>{`‹ ${back}`}</button>
          <div>
            <h2>{heading}</h2>
            <p className="quiet">{subheading}</p>
          </div>
        </header>
        <div className={styles.stage}>
          <div className={styles.drawing} ref={surface} data-missing={t('This page could not be loaded.')}>
            <canvas ref={canvas} role="img" aria-label={description} />
            <div className={styles.spots} ref={spots} />
          </div>
          {buttons && (
            <div className={styles.pages}>
              {buttons}
              {manual && (
                <button type="button" aria-label={t('Turn the picture')} title={t('Turn the picture')} onClick={() => drawing.current!.turnPage()}>↻</button>
              )}
            </div>
          )}
          {strayed && <button type="button" className={styles.reset} onClick={() => drawing.current!.reset()}>{t('Reset view')}</button>}
          {note && <p className={styles.note}>{note}</p>}
        </div>
        <Divider onToggle={() => divide(share.current > 0.8 ? 0 : 0.92)} onDivide={divide} />
        <div className={styles.side}>{children}</div>
      </div>
    </div>
  );
}

function Divider({ onToggle, onDivide }: { onToggle: () => void; onDivide: (share: number) => void }) {
  const start = useRef(0);
  const dragged = useRef(false);
  return (
    <button
      type="button"
      className={styles.divider}
      aria-label={t('Make the drawing larger or smaller')}
      onClick={() => {
        if (!dragged.current) onToggle();
      }}
      onPointerDown={(event) => {
        event.currentTarget.setPointerCapture(event.pointerId);
        start.current = event.clientY;
        dragged.current = false;
      }}
      onPointerMove={(event) => {
        const bar = event.currentTarget;
        if (!bar.hasPointerCapture(event.pointerId)) return;
        if (Math.abs(event.clientY - start.current) > 4) dragged.current = true;
        if (!dragged.current) return;
        const { top } = bar.previousElementSibling!.getBoundingClientRect();
        const { bottom } = bar.parentElement!.getBoundingClientRect();
        onDivide(Math.min(Math.max((event.clientY - top) / (bottom - top), 0.15), 0.92));
      }}
    />
  );
}
