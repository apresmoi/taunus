import { t } from '../../lang';
import { useEffect, useEffectEvent, useRef, useState } from 'react';
import { addCanvas } from '../../viewer/canvas';
import { Covers } from '../../viewer/covers';

/** Makes a page's viewer once there is an element for it, and disposes of it when the page is left. */
export function usePhotoViewer<Viewer extends { dispose(): void }>(
  label: string,
  make: (canvas: HTMLCanvasElement, covers: Covers, photoCovers: Covers) => Viewer,
) {
  const host = useRef<HTMLDivElement>(null);
  const [covers] = useState(() => new Covers());
  const [photoCovers] = useState(() => new Covers());
  const [viewer, setViewer] = useState<Viewer | null>(null);
  const [failure, setFailure] = useState('');
  const [used, setUsed] = useState(false);
  const create = useEffectEvent(make);

  useEffect(() => {
    const lifetime = new AbortController();
    const { signal } = lifetime;
    let active: Viewer | undefined;
    const frame = requestAnimationFrame(() => {
      const canvas = addCanvas(host.current!, label, signal);
      const hideHint = () => setUsed(true);
      canvas.addEventListener('pointerdown', hideHint, { once: true, signal });
      canvas.addEventListener('wheel', hideHint, { once: true, passive: true, signal });
      try {
        active = create(canvas, covers, photoCovers);
        setViewer(active);
      } catch {
        setFailure(t('This browser could not start 3D graphics (WebGL).'));
      }
    });
    return () => {
      cancelAnimationFrame(frame);
      active?.dispose();
      lifetime.abort();
    };
  }, [covers, label, photoCovers]);

  return { host, covers, photoCovers, viewer, failure, used };
}
