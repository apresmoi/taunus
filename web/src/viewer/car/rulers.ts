// Lines on the car that show how far something is from where Ford had it: one where it should be, one
// where it is, and the distance in words beside them. They show through everything.

import { Color, type Object3D, type PerspectiveCamera, Vector3 } from 'three';
import { LineMaterial } from 'three/addons/lines/LineMaterial.js';
import { LineSegments2 } from 'three/addons/lines/LineSegments2.js';
import { LineSegmentsGeometry } from 'three/addons/lines/LineSegmentsGeometry.js';
import type { Ruler } from '../../data/alignment';
import { Tags } from '../names/tags';

// The same colours are in style.css.
const SHOULD = new Color(0x3d8fd1);
const COLORS = { off: new Color(0xff7f45), fine: new Color(0x2f8f55), ford: SHOULD };

export interface Measure {
  ruler: Ruler;
  /** Out of line, as Ford had it, or something of Ford's own. */
  kind: keyof typeof COLORS;
  /** What to show when its words are clicked. */
  onChoose?: () => void;
}

export class Rulers {
  private readonly lines = new LineSegments2(
    new LineSegmentsGeometry(),
    new LineMaterial({ vertexColors: true, linewidth: 3, depthTest: false, transparent: true }),
  );
  private readonly tags: Tags;
  private measures: Measure[] = [];

  /** The words go on `layer`. */
  constructor(scene: { add(object: Object3D): void }, layer: HTMLElement, camera: PerspectiveCamera) {
    this.tags = new Tags(layer, camera);
    this.lines.renderOrder = 2;
    this.lines.frustumCulled = false;
    this.lines.visible = false;
    scene.add(this.lines);
  }

  show(measures: Measure[], amount: number) {
    this.measures = measures;
    this.tags.show(measures.map(({ ruler, kind, onChoose }) => ({ name: ruler.label, spot: new Vector3(), kind, onChoose })));
    this.setAmount(amount);
  }

  /** 1 draws the differences as they are, and more exaggerates them. */
  setAmount(amount: number) {
    const points: number[] = [];
    const colors: number[] = [];
    const draw = ([from, to]: Vector3[], stroke: Vector3 | null, color: Color) => {
      const strokes = stroke ? [from, to].flatMap((end) => [end.clone().sub(stroke), end.clone().add(stroke)]) : [];
      for (const point of [from, to, ...strokes]) {
        points.push(...point.toArray());
        colors.push(...color.toArray());
      }
    };
    const spots = this.measures.map(({ ruler: { spot, is, by, should, stroke }, kind }) => {
      if (!is) return new Vector3(...spot!);
      const across = stroke ? new Vector3(...stroke) : null;
      const now = is.map((end, i) => new Vector3(...end).addScaledVector(new Vector3(...by![i]), amount - 1));
      const right = should!.map((end) => new Vector3(...end));
      draw(right, across, SHOULD);
      if (amount) draw(now, across, COLORS[kind]);
      // From one to the other at their ends, where they are not side by side anyway
      if (amount && !across) for (const i of [0, 1]) draw([right[i], now[i]], null, COLORS[kind]);
      return now[1];
    });
    this.lines.visible = points.length > 0;
    if (points.length) {
      this.lines.geometry.dispose();
      this.lines.geometry = new LineSegmentsGeometry().setPositions(points).setColors(colors);
    }
    this.tags.move(spots);
  }

  /** Call this whenever the picture has changed. */
  update() {
    this.tags.update();
  }
}
