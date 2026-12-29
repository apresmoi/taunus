// Turns mouse, trackpad and touch events on the canvas into camera gestures.
//
//   drag, one finger                              turn
//   right drag, Shift/Ctrl/Cmd drag, two fingers  move
//   wheel, trackpad pinch, two-finger pinch       zoom

/** A camera that gestures can move. */
export interface Steerable {
  grab(x: number, y: number): void;
  turn(dx: number, dy: number): void;
  pan(fromX: number, fromY: number, toX: number, toY: number): void;
  zoom(scale: number): void;
  /** For something flat: two fingers on a trackpad move it. Without this they zoom, like a mouse wheel. */
  scroll?(dx: number, dy: number): void;
}

const SCROLL_PAUSE = 200; // ms without scrolling after which a new zoom begins
const DOUBLE_TAP = 350; // ms between two taps

/** Safari reports trackpad pinches with its own event type. */
interface GestureEvent extends MouseEvent {
  readonly scale: number;
}

interface Point {
  x: number;
  y: number;
}

export interface Taps {
  /** A click or tap that did not turn into a gesture. */
  onTap: (x: number, y: number) => void;
  onDoubleTap: (x: number, y: number) => void;
  /** The mouse moves over the model with no button pressed. */
  onHover: (x: number, y: number) => void;
}

/** Until the signal says stop. All places are counted from the corner of `canvas`. */
export function listen(canvas: HTMLElement, camera: Steerable, { onTap, onDoubleTap, onHover }: Taps, signal: AbortSignal) {
  const at = ({ clientX, clientY }: MouseEvent): Point => {
    const { left, top } = canvas.getBoundingClientRect();
    return { x: clientX - left, y: clientY - top };
  };
  const pointers = new Map<number, Point>();
  let gesture: 'press' | 'turn' | 'pan' | 'pinch' | null = null;
  let press = { x: 0, y: 0, time: 0, pans: false };
  let lastTap = { x: 0, y: 0, time: -Infinity };
  let lastTouch = -Infinity;

  /** The middle of the two fingers, and how far apart they are. */
  const pinch = () => {
    const [a, b] = [...pointers.values()];
    return { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2, spread: Math.max(Math.hypot(a.x - b.x, a.y - b.y), 20) };
  };

  canvas.addEventListener('pointerdown', (event) => {
    if (pointers.size === 2) return;
    canvas.setPointerCapture(event.pointerId);
    pointers.set(event.pointerId, at(event));
    if (event.pointerType !== 'mouse') lastTouch = event.timeStamp;
    if (pointers.size === 2) {
      const { x, y } = pinch();
      camera.grab(x, y);
      gesture = 'pinch';
    } else {
      const pans = event.button !== 0 || event.shiftKey || event.ctrlKey || event.metaKey;
      press = { ...at(event), time: event.timeStamp, pans };
      gesture = 'press';
    }
  }, { signal });

  canvas.addEventListener('pointermove', (event) => {
    const last = pointers.get(event.pointerId);
    if (!last) {
      const { x, y } = at(event);
      if (event.pointerType === 'mouse') onHover(x, y);
      return;
    }
    const point = at(event);

    if (gesture === 'pinch') {
      const before = pinch();
      pointers.set(event.pointerId, point);
      const after = pinch();
      camera.pan(before.x, before.y, after.x, after.y);
      camera.zoom(before.spread / after.spread);
      return;
    }

    pointers.set(event.pointerId, point);
    if (gesture === 'press') {
      // A click may wobble a little without becoming a drag.
      const slack = event.pointerType === 'mouse' ? 3 : 8;
      if (Math.hypot(point.x - press.x, point.y - press.y) < slack) return;
      camera.grab(press.x, press.y);
      gesture = press.pans ? 'pan' : 'turn';
    }
    if (gesture === 'turn') camera.turn(point.x - last.x, point.y - last.y);
    if (gesture === 'pan') camera.pan(last.x, last.y, point.x, point.y);
  }, { signal });

  const lift = (event: PointerEvent) => {
    if (!pointers.delete(event.pointerId)) return;
    const [left] = pointers.values();
    if (left) {
      // One finger of a pinch remains: it can go on to turn the view.
      press = { x: left.x, y: left.y, time: -Infinity, pans: false };
      gesture = 'press';
      return;
    }
    const tapped = gesture === 'press' && event.type === 'pointerup' && event.timeStamp - press.time < DOUBLE_TAP;
    gesture = null;
    if (!tapped) return;
    const { x, y } = at(event);
    const { timeStamp: time } = event;
    if (!press.pans) onTap(x, y);
    if (event.pointerType === 'mouse') return;
    if (time - lastTap.time < DOUBLE_TAP && Math.hypot(x - lastTap.x, y - lastTap.y) < 40) {
      onDoubleTap(x, y);
      lastTap.time = -Infinity;
    } else {
      lastTap = { x, y, time };
    }
  };
  canvas.addEventListener('pointerup', lift, { signal });
  canvas.addEventListener('pointercancel', lift, { signal });

  // Mouse double clicks follow the system's timing. Some browsers also send
  // this event after a double tap, which is already handled above.
  canvas.addEventListener('dblclick', (event) => {
    const { x, y } = at(event);
    if (event.timeStamp - lastTouch > 1000) onDoubleTap(x, y);
  }, { signal });

  let scroll = { x: 0, y: 0, time: -Infinity };
  canvas.addEventListener(
    'wheel',
    (event) => {
      event.preventDefault();
      if (camera.scroll && !event.ctrlKey && isFromTrackpad(event)) {
        camera.scroll(event.deltaX, event.deltaY);
        return;
      }
      const { x, y } = at(event);
      const { timeStamp: time } = event;
      const moved = Math.hypot(x - scroll.x, y - scroll.y) > 6;
      if (moved || time - scroll.time > SCROLL_PAUSE) {
        camera.grab(x, y);
        scroll = { x, y, time };
      }
      scroll.time = time;
      const lines = event.deltaMode === WheelEvent.DOM_DELTA_LINE;
      const delta = event.deltaY * (lines ? 33 : 1);
      // Trackpad pinches arrive as small scroll steps with Ctrl set.
      const amount = event.ctrlKey ? clamp(delta, 25) * 0.01 : clamp(delta, 150) * 0.0016;
      camera.zoom(Math.exp(amount));
    },
    { passive: false, signal },
  );

  let scale = 1;
  const onSafariPinch = (event: Event) => {
    event.preventDefault();
    if (pointers.size > 0) return; // fingers on a touch screen, already handled above
    const pinched = event as GestureEvent;
    const { x, y } = at(pinched);
    if (event.type === 'gesturestart') camera.grab(x, y);
    else camera.zoom(scale / pinched.scale);
    scale = pinched.scale;
  };
  canvas.addEventListener('gesturestart', onSafariPinch, { signal });
  canvas.addEventListener('gesturechange', onSafariPinch, { signal });

  canvas.addEventListener('contextmenu', (event) => event.preventDefault(), { signal });
}

/** Browsers do not say so, but only a trackpad scrolls sideways or has this ratio to the older wheelDelta. */
function isFromTrackpad(event: WheelEvent): boolean {
  const { wheelDeltaY } = event as WheelEvent & { wheelDeltaY?: number };
  return event.deltaX !== 0 || wheelDeltaY === -3 * event.deltaY;
}

function clamp(value: number, limit: number): number {
  return Math.max(-limit, Math.min(limit, value));
}
