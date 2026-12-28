import { type PointerEvent, type ReactNode, useEffect, useRef, useState } from 'react';
import { t } from '../../lang';
import { openPhoto } from './photo';
import styles from './PhotoDialog.module.css';

interface PhotoDialogProps {
  title: string;
  /** What to do with the photo. */
  help: string;
  /** Lies over the photo, in shares of its width and height. */
  marks?: ReactNode;
  /** A finger or the mouse was put on the photo, or moved there, in pixels of it. */
  onPoint: (photo: HTMLCanvasElement, x: number, y: number, first: boolean) => void;
  /** Another photo was opened. */
  onPhoto?: (photo: HTMLCanvasElement) => void;
  onClose: () => void;
  /** What stands below the photo. */
  children: (photo: HTMLCanvasElement) => ReactNode;
}

const LENS = 116; // pixels across, and how many times larger things are in it
const LARGER = 3;

/** Opens a photo of the visitor's and lets them point at something in it. It is not sent anywhere. */
export function PhotoDialog({ title, help, marks, onPoint, onPhoto, onClose, children }: PhotoDialogProps) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [photo, setPhoto] = useState<HTMLCanvasElement | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    const shown = dialog.current!;
    shown.showModal();
    return () => shown.close();
  }, []);
  const choose = (file?: File) => {
    if (!file) return;
    openPhoto(file).then(
      (opened) => {
        setFailed(false);
        setPhoto(opened);
        onPhoto?.(opened);
      },
      () => setFailed(true),
    );
  };
  return (
    <dialog ref={dialog} className={styles.dialog} aria-label={title} onCancel={onClose}>
      <header>
        <h2>{title}</h2>
        <button type="button" aria-label={t('Close')} onClick={onClose}>
          ×
        </button>
      </header>
      {photo ? <Stage photo={photo} marks={marks} onPoint={onPoint} /> : <p className={styles.empty}>{t('Use one in daylight, without flash. Nothing of it leaves this browser.')}</p>}
      {failed && <p role="alert">{t('This photo could not be opened. Try one as JPEG.')}</p>}
      {photo && <p className="quiet">{help}</p>}
      <footer>
        <label className={photo ? styles.other : styles.first}>
          {photo ? t('Another photo') : t('Choose a photo')}
          <input type="file" accept="image/*" onChange={(event) => choose(event.target.files?.[0])} />
        </label>
        {photo && children(photo)}
      </footer>
    </dialog>
  );
}

/** The photo, with a lens beside the finger, which hides what it points at. `onDone` is called when that is lifted. */
export function Stage({ photo, marks, onPoint, onDone }: { photo: HTMLCanvasElement; onDone?: () => void } & Pick<PhotoDialogProps, 'marks' | 'onPoint'>) {
  const place = useRef<HTMLDivElement>(null);
  const lens = useRef<HTMLCanvasElement>(null);
  const [at, setAt] = useState<{ x: number; y: number } | null>(null);
  useEffect(() => {
    const holder = place.current!;
    holder.prepend(photo);
    return () => photo.remove();
  }, [photo]);
  const point = (event: PointerEvent, first: boolean) => {
    const { left, top, width, height } = photo.getBoundingClientRect();
    const [x, y] = [clamp((event.clientX - left) / width), clamp((event.clientY - top) / height)];
    setAt({ x, y });
    const context = lens.current!.getContext('2d')!;
    const wide = (LENS / LARGER) * (photo.width / width);
    context.drawImage(photo, x * photo.width - wide / 2, y * photo.height - wide / 2, wide, wide, 0, 0, LENS, LENS);
    onPoint(photo, x * photo.width, y * photo.height, first);
  };
  return (
    <div
      ref={place}
      className={styles.stage}
      onPointerDown={(event) => {
        event.currentTarget.setPointerCapture(event.pointerId);
        point(event, true);
      }}
      onPointerMove={(event) => event.currentTarget.hasPointerCapture(event.pointerId) && point(event, false)}
      onPointerUp={() => {
        setAt(null);
        onDone?.();
      }}
      onPointerCancel={() => setAt(null)}
    >
      {marks}
      <canvas ref={lens} width={LENS} height={LENS} className={styles.lens} hidden={!at} style={at ? { left: `${at.x * 100}%`, top: `${at.y * 100}%`, translate: `${at.x > 0.5 ? '-120%' : '20%'} ${at.y > 0.4 ? '-120%' : '20%'}` } : undefined} />
    </div>
  );
}

function clamp(share: number): number {
  return Math.min(Math.max(share, 0), 1);
}
