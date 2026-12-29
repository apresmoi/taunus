// Lays what Ford built over the car, both in one picture: what is out of line, by how much, and what
// is there instead of something else.

import { MathUtils, Sphere, Vector3 } from 'three';
import type { Alignment, Change, Line, Reading } from '../../data/alignment';
import { t } from '../../lang';
import { keyOf } from './apart';
import type { CarPart, CarScene, FordPart } from './car-scene';
import type { CarViewer } from './car-viewer';
import { type Measure, Rulers } from './rulers';

const { degToRad } = MathUtils;

const PACE = 7; // how fast the car goes from straight to crooked
const ROOM = 0.16; // metres to show around the end of a line

/** What to show on the car. */
export interface Compared {
  lines: Line[];
  changes: Change[];
  readings: Reading[];
  /** Whether it is a single thing that was chosen, and not all of a kind. */
  single: boolean;
}

export class Comparison {
  private readonly scene: CarScene;
  private readonly rulers: Rulers;
  private shown: Compared | null = null;
  /** What of Ford's lies over the car now. */
  private fords: ReturnType<CarScene['setFords']> = [];
  /** Whether Ford's parts are loaded, or on their way. */
  private complete = false;
  /** How crooked the car stands now, and how crooked it is to stand. Everywhere else one sees it as it should be. */
  private amount = 0;
  private goal = 0;

  /** The words on the car go on `layer`. */
  constructor(
    private readonly viewer: CarViewer,
    private readonly alignment: Alignment,
    layer: HTMLElement,
  ) {
    this.scene = viewer.scene;
    this.scene.setPieces(alignment.pieces);
    this.rulers = new Rulers(this.scene, layer, this.scene.camera);
  }

  show(shown: Compared) {
    this.shown = shown;
    this.draw();
    this.flyTo(shown);
    if (this.complete) return;
    this.complete = true;
    this.scene.loadFords().then(() => {
      this.draw();
      if (this.shown?.single) this.flyTo(this.shown);
    }, console.error);
  }

  /** 0 shows the car straight, 1 as it is, and more exaggerates. */
  setAmount(amount: number) {
    this.goal = amount;
  }

  end() {
    this.goal = 0;
    this.shown = null;
    this.viewer.showAs(null);
    this.scene.setFords([], []);
    this.rulers.show([], 1);
    this.light([], '');
  }

  /** What Ford fitted, as it is laid over the car. */
  fordsFor(change: Change): FordPart[] {
    return this.scene.fordsFor(change);
  }

  /** The line or the change that a part is about, if it is out of line or not Ford's. */
  about(part: CarPart): Line | Change | undefined {
    const { node } = part;
    const { pieces, lines, changes } = this.alignment;
    const holds = ({ piece, nodes = [] }: Line) => nodes.includes(node) || pieces.some((other) => other.id === piece && !other.still && other.nodes.includes(keyOf(part)));
    return changes.find(({ nodes, asNew }) => !asNew && nodes.includes(node)) ?? lines.find(holds);
  }

  /** Moves the car on towards how crooked it is to stand. Returns whether it moved. */
  move(seconds: number): boolean {
    if (this.amount === this.goal) return false;
    // At the same pace, however far it has to go
    const rest = this.goal - this.amount;
    this.amount = Math.abs(rest) < 0.01 ? this.goal : this.amount + rest * Math.min(1, seconds * PACE);
    this.scene.setCrookedness(this.amount);
    this.rulers.setAmount(this.amount);
    return true;
  }

  /** Call this whenever the picture has changed. */
  update() {
    this.rulers.update();
  }

  /** Lights up parts, with a name beside them unless it is empty. */
  private light(parts: CarPart[], name: string) {
    this.viewer.marks.set('compared', parts.length ? [this.viewer.markOf(parts, name)] : []);
  }

  private draw() {
    if (!this.shown) return;
    const { scene, viewer } = this;
    const { lines, readings, single } = this.shown;
    const changes = this.changesOf(this.shown);
    const asNew = single && changes.some((change) => change.asNew);
    viewer.showAs(asNew ? viewer.asNew : null);
    scene.setOnlyLit(!asNew);
    viewer.setGlass(!asNew);

    const replaced = changes.filter((change) => !change.asNew);
    this.fords = scene.setFords(this.piecesOf(this.shown), replaced);
    this.light(this.partsOf(this.shown), single && replaced.length ? t('On your car') : '');
    this.rulers.show([
      ...lines.flatMap((line) => line.rulers.map((ruler, index): Measure => {
        if (single) return { ruler, kind: 'off' };
        const label = index ? '' : `${line.short}: ${line.far}`;
        return { ruler: { ...ruler, label }, kind: 'off', onChoose: () => viewer.requests.onCompared(line.id) };
      })),
      ...readings.flatMap(({ ruler }): Measure[] => (ruler ? [{ ruler, kind: 'fine' }] : [])),
      ...(single ? this.fords.map(({ part, ball }) => nameOf(part, ball)) : replaced.flatMap((change) => this.markOf(change))),
    ], this.amount);
    viewer.redraw();
  }

  /** What has moved in one piece. Among other things the bodywork as a whole would cover them all. */
  private piecesOf({ lines, single }: Compared) {
    return this.alignment.pieces.filter(({ id, still }) => (single || !still) && lines.some(({ piece }) => piece === id));
  }

  /** Of all changes at once only those that have a shape to lay over the car. */
  private changesOf({ changes, single }: Compared): Change[] {
    return single ? changes : changes.filter((change) => this.scene.fordsFor(change).length);
  }

  /** The parts on the car that it is about. */
  private partsOf(shown: Compared): CarPart[] {
    const moved = this.piecesOf(shown).filter(({ still }) => !still);
    const replaced = this.changesOf(shown).filter(({ asNew }) => !asNew);
    return this.scene.partsNamed([...moved, ...shown.lines, ...replaced].flatMap(({ nodes = [] }) => nodes));
  }

  /** One name for everything that Ford fitted in a place, which leads to more about it. */
  private markOf(change: Change): Measure[] {
    const ford = this.fords.find((other) => other.change === change);
    if (!ford) return [];
    return [{ ruler: { label: change.name, spot: ford.ball.center.toArray() }, kind: 'ford', onChoose: () => this.viewer.requests.onCompared(change.id) }];
  }

  private flyTo(shown: Compared) {
    const { lines, changes, readings, single } = shown;
    const drawn = [...lines.flatMap(({ rulers }) => rulers), ...readings.flatMap(({ ruler }) => ruler ?? [])];
    const ends = drawn.flatMap(({ is, spot }) => (is ?? [spot!]).map((end) => new Sphere(new Vector3(...end), ROOM)));
    const parts = [...this.scene.partsNamed(this.piecesOf(shown).flatMap(({ nodes }) => nodes)), ...this.partsOf(shown)];
    const balls = [...parts.map((part) => this.scene.ballOf(part)), ...this.fords.map(({ ball }) => ball), ...ends];
    if (!single || !balls.length || changes.some(({ asNew }) => asNew)) return this.viewer.camera.reset();
    const { look } = lines[0] ?? {};
    const all = look?.radius ? new Sphere(ends.at(-1)!.center, look.radius) : balls.reduce((ball, other) => ball.union(other), balls[0].clone());
    this.viewer.camera.showBall(all.center, all.radius, 1, look && { azimuth: degToRad(look.azimuth), polar: degToRad(look.polar) });
  }
}

function nameOf({ name }: FordPart, { center }: Sphere): Measure {
  return { ruler: { label: name, spot: center.toArray() }, kind: 'ford' };
}
