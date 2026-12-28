import { useEffect, useRef, useState } from 'react';
import { t } from '../../lang';
import { COVER } from '../../viewer/look/skin';
import styles from './FromPhoto.module.css';
import { coverFrom } from './photo';
import { PhotoDialog } from './PhotoDialog';

/** Cuts a piece of cloth out of a photo, to cover the seats with it. */
export function CoverFromPhoto({ onChoose, onClose }: { onChoose: (pixels: Uint8ClampedArray<ArrayBuffer>) => void; onClose: () => void }) {
  const [middle, setMiddle] = useState<{ x: number; y: number } | null>(null);
  const [share, setShare] = useState(0.25); // of the photo's shorter side
  const sideIn = (photo: HTMLCanvasElement) => share * Math.min(photo.width, photo.height);
  const squareIn = (photo: HTMLCanvasElement) => {
    const side = sideIn(photo);
    const inside = (value: number, all: number) => Math.min(Math.max(value - side / 2, 0), all - side);
    return { x: inside(middle!.x, photo.width), y: inside(middle!.y, photo.height), side };
  };
  const [size, setSize] = useState({ width: 1, height: 1 });
  const square = middle && squareIn(size as HTMLCanvasElement);
  return (
    <PhotoDialog
      title={t('What your seats are covered with')}
      help={t('Move the square onto a flat piece of the cloth, without folds or seams. Straight from above works best.')}
      marks={square && <i className={styles.square} style={{ left: `${(square.x / size.width) * 100}%`, top: `${(square.y / size.height) * 100}%`, width: `${(square.side / size.width) * 100}%`, height: `${(square.side / size.height) * 100}%` }} />}
      onPhoto={({ width, height }) => {
        setSize({ width, height });
        setMiddle({ x: width / 2, y: height / 2 });
      }}
      onPoint={(_, x, y) => setMiddle({ x, y })}
      onClose={onClose}
    >
      {(photo) => {
        const { x, y, side } = squareIn(photo);
        return (
          <>
            <label className={styles.range}>
              {t('Size of the square')}
              <input type="range" min={0.06} max={0.9} step={0.01} value={share} onChange={(event) => setShare(event.target.valueAsNumber)} />
            </label>
            <Preview photo={photo} x={x} y={y} side={side} />
            <button type="button" className={styles.use} onClick={() => onChoose(coverFrom(photo, x, y, side))}>
              {t('Cover the seats with it')}
            </button>
          </>
        );
      }}
    </PhotoDialog>
  );
}

/** The piece four times side by side, to see whether it fits itself. */
function Preview({ photo, x, y, side }: { photo: HTMLCanvasElement; x: number; y: number; side: number }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const later = setTimeout(() => {
      const tile = Object.assign(document.createElement('canvas'), { width: COVER, height: COVER });
      tile.getContext('2d')!.putImageData(new ImageData(coverFrom(photo, x, y, side), COVER, COVER), 0, 0);
      const context = canvas.current!.getContext('2d')!;
      for (const [column, row] of [[0, 0], [1, 0], [0, 1], [1, 1]]) context.drawImage(tile, column * 48, row * 48, 48, 48);
    }, 120);
    return () => clearTimeout(later);
  }, [photo, x, y, side]);
  return <canvas ref={canvas} width={96} height={96} className={styles.preview} />;
}
