// Lays what Ford built over the car, both in one picture: what is out of line, by how much, and what
// is there instead of something else.

import { MathUtils, type Object3D, Sphere, Vector3 } from 'three';
import type { Alignment, Change } from './alignment';
import type { BodyLook, CarPart, CarScene, FordPart } from './car-scene';
import { ComparePanel, type Shown } from './compare-panel';
import type { Orbit } from './orbit';
import { type Measure, Rulers } from './rulers';

const { degToRad } = MathUtils;

const PACE = 7; // how fast the car goes from straight to crooked
const ROOM = 0.16; // metres to show around the end of a line

/** What the overlay needs from the page. */
interface Page {
  chooseBody(look: BodyLook): void;
  /** Lights up parts, with a name beside them unless it is empty. */
  light(parts: CarPart[], name: string): void;
  redraw(): void;
}

export class Overlay {
  private readonly rulers: Rulers;
  private readonly panel: ComparePanel;
  private shown: Shown | null = null;
  /** What of Ford's lies over the car now. */
  private fords: ReturnType<CarScene['setFords']> = [];
  /** How crooked the car stands now, and how crooked it is to stand. */
  private amount = 1;
  private goal = 1;

  /** `panel` and `layer` are for the texts and for the words on the car. `folder` has the pictures. */
  constructor(
    private readonly alignment: Alignment,
    private readonly scene: CarScene & { add(object: Object3D): void },
    private readonly camera: Orbit,
    private readonly page: Page,
    panel: HTMLElement,
    layer: HTMLElement,
    folder: string,
  ) {
    scene.setPieces(alignment.pieces);
    this.rulers = new Rulers(scene, layer, scene.camera);
    this.panel = new ComparePanel(panel, alignment, folder);
    this.panel.fordsFor = (change) => scene.fordsFor(change);
    this.panel.onAmount = (amount) => (this.goal = amount);
    this.panel.onShow = (shown) => {
      this.shown = shown;
      this.draw();
      this.flyTo(shown);
    };
  }

  start() {
    this.panel.showList();
    this.scene.loadFords().then(() => this.draw()).catch(console.error);
  }

  end() {
    this.goal = 1;
    this.shown = null;
    this.scene.setAsNew(false);
    this.scene.setFords([], []);
    this.rulers.show([], 1);
    this.page.light([], '');
  }

  /** Goes to what a part is about, if it is out of line or not Ford's. */
  showAbout(part: CarPart): boolean {
    return this.shown !== null && this.panel.showAbout(part.node);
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

  private draw() {
    if (!this.shown) return;
    const { scene, page } = this;
    const { lines, readings, single } = this.shown;
    const changes = this.changesOf(this.shown);
    const asNew = single && changes.some((change) => change.asNew);
    scene.setAsNew(asNew);
    scene.setOnlyLit(!asNew);
    page.chooseBody(asNew ? 'solid' : 'glass');

    const replaced = changes.filter((change) => !change.asNew);
    this.fords = scene.setFords(this.piecesOf(this.shown), replaced);
    page.light(this.partsOf(this.shown), single && replaced.length ? 'On your car' : '');
    this.rulers.show([
      ...lines.flatMap((line) => line.rulers.map((ruler, index): Measure => {
        if (single) return { ruler, kind: 'off' };
        const label = index ? '' : `${line.short}: ${line.far}`;
        return { ruler: { ...ruler, label }, kind: 'off', onChoose: () => this.panel.open(() => this.panel.showLine(line)) };
      })),
      ...readings.flatMap(({ ruler }): Measure[] => (ruler ? [{ ruler, kind: 'fine' }] : [])),
      ...(single ? this.fords.map(({ part, ball }) => nameOf(part, ball)) : replaced.flatMap((change) => this.markOf(change))),
    ], this.amount);
    page.redraw();
  }

  /** What has moved in one piece. Among other things the bodywork as a whole would cover them all. */
  private piecesOf({ lines, single }: Shown) {
    return this.alignment.pieces.filter(({ id, still }) => (single || !still) && lines.some(({ piece }) => piece === id));
  }

  /** Of all changes at once only those that have a shape to lay over the car. */
  private changesOf({ changes, single }: Shown): Change[] {
    return single ? changes : changes.filter((change) => this.scene.fordsFor(change).length);
  }

  /** The parts on the car that it is about. */
  private partsOf(shown: Shown): CarPart[] {
    const moved = this.piecesOf(shown).filter(({ still }) => !still);
    const replaced = this.changesOf(shown).filter(({ asNew }) => !asNew);
    return this.scene.partsNamed([...moved, ...shown.lines, ...replaced].flatMap(({ nodes = [] }) => nodes));
  }

  /** One name for everything that Ford fitted in a place, which leads to more about it. */
  private markOf(change: Change): Measure[] {
    const ford = this.fords.find((other) => other.change === change);
    if (!ford) return [];
    return [{ ruler: { label: change.name, spot: ford.ball.center.toArray() }, kind: 'ford', onChoose: () => this.panel.open(() => this.panel.showChange(change)) }];
  }

  private flyTo(shown: Shown) {
    const { lines, changes, readings, single } = shown;
    const drawn = [...lines.flatMap(({ rulers }) => rulers), ...readings.flatMap(({ ruler }) => ruler ?? [])];
    const ends = drawn.flatMap(({ is, spot }) => (is ?? [spot!]).map((end) => new Sphere(new Vector3(...end), ROOM)));
    const parts = [...this.scene.partsNamed(this.piecesOf(shown).flatMap(({ nodes }) => nodes)), ...this.partsOf(shown)];
    const balls = [...parts.map((part) => this.scene.ballOf(part)), ...this.fords.map(({ ball }) => ball), ...ends];
    if (!single || !balls.length || changes.some(({ asNew }) => asNew)) return this.camera.reset();
    const { look } = lines[0] ?? {};
    const all = look?.radius ? new Sphere(ends.at(-1)!.center, look.radius) : balls.reduce((ball, other) => ball.union(other), balls[0].clone());
    this.camera.showBall(all.center, all.radius, 1, look && { azimuth: degToRad(look.azimuth), polar: degToRad(look.polar) });
  }
}

function nameOf({ name }: FordPart, { center }: Sphere): Measure {
  return { ruler: { label: name, spot: center.toArray() }, kind: 'ford' };
}
