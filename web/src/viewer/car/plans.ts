// The car as floor plans. The sheet has one for each system: the car from above, with only that system
// in it. A plan opens into its assemblies, and an assembly into its parts, one level at a time.

import { Box3, Color, MathUtils, Vector3 } from 'three';
import { LineMaterial } from 'three/addons/lines/LineMaterial.js';
import { LineSegments2 } from 'three/addons/lines/LineSegments2.js';
import { LineSegmentsGeometry } from 'three/addons/lines/LineSegmentsGeometry.js';
import type { Side } from '../camera/orbit';
import { Tags } from '../names/tags';
import { keyOf, placeOf, type Plan, type Unit } from './apart';
import type { CarPart, CarScene, Places } from './car-scene';
import type { CarViewer } from './car-viewer';
import { groupEqual, shortName } from './kinds';

const { degToRad } = MathUtils;

// Metres on the floor for one plan, along the car and across it, with room for its name. The front of the
// car is on the left, or at the top where the window is tall.
const CELL = { wide: { long: 4.9, across: 2.5 }, tall: { long: 5.7, across: 2.35 } };
const CAR = { front: 2.1, side: 0.86 }; // from its middle, as in the drawing
const ACROSS = { wide: 3, tall: 4 }; // how many plans stand beside each other
const FROM_ABOVE = { wide: degToRad(90), tall: degToRad(180) };
const SIDE: Side = { azimuth: degToRad(38), polar: degToRad(74) }; // for which tools/apart.py laid the parts out
const HEADROOM = { units: 0.09, parts: 0.055 }; // for the names over them, as a share of all there is to see
const NAMED = 0.5; // how far a plan is apart before there is room for names
const LINE = new Color(0xffffff);
const POINTED = new Color(0xff7f45);
const BESIDE = 6; // pixels by which a click may miss an assembly

export class Plans {
  private open = false;
  private plan: Plan | null = null;
  private unit: Unit | null = null;
  /** How far what is open is apart, from 0 to 1. */
  private spread = 1;
  private tall = false;
  private readonly names: Tags;
  private readonly drawing = new LineSegments2(
    new LineSegmentsGeometry(),
    new LineMaterial({ vertexColors: true, linewidth: 1.1, transparent: true, opacity: 0.55 }),
  );
  /** The plan under the mouse. */
  private pointed = -1;

  private readonly scene: CarScene;

  /** The names go on `layer`. */
  constructor(private readonly viewer: CarViewer, layer: HTMLElement) {
    this.scene = viewer.scene;
    this.names = new Tags(layer, this.scene.camera);
    this.drawing.visible = false;
    this.drawing.frustumCulled = false;
    this.scene.add(this.drawing);
  }

  get isOpen(): boolean {
    return this.open;
  }

  /** Whether single parts are to be seen. */
  get showsParts(): boolean {
    return this.unit !== null;
  }

  end() {
    if (!this.open) return;
    this.open = false;
    this.plan = this.unit = null;
    this.scene.layOut(null);
    this.drawing.visible = false;
    this.names.show([]);
  }

  /** The window became tall, or wide. */
  turn(tall: boolean) {
    if (tall === this.tall) return;
    this.tall = tall;
    if (this.open && !this.plan) this.show(null, null);
  }

  /** Shows the sheet with all plans, one plan, or an assembly in it. */
  show(plan: Plan | null, unit: Unit | null) {
    this.open = true;
    this.plan = plan;
    this.unit = unit;
    this.spread = 1;
    this.scene.point(null);
    this.scene.layOut(this.places, { onFloor: plan === null });
    this.drawing.visible = plan === null;
    if (plan) this.viewer.camera.showAll(this.corners(), SIDE);
    else {
      this.draw();
      const plans = this.scene.layout.plans.length;
      const [across, down] = [ACROSS[this.shape], Math.ceil(plans / ACROSS[this.shape])];
      const { long, across: broad } = CELL[this.shape];
      const [width, height] = this.tall ? [broad, long] : [long, broad];
      this.viewer.camera.showMap(() => ({ wide: across * width, high: down * height, azimuth: FROM_ABOVE[this.shape] }));
    }
    this.showNames();
    this.viewer.redraw();
  }

  /** Pulls what is open apart, or puts it together: from 0 to 1. */
  setSpread(amount: number) {
    this.spread = amount;
    this.scene.layOut(this.places, { atOnce: true });
    this.viewer.camera.keepAll(this.corners());
    this.showNames();
    this.viewer.redraw();
  }

  /** A click opens the plan or the assembly there, or chooses a part. */
  tap(x: number, y: number) {
    const { onPart, onPlan } = this.viewer.requests;
    if (!this.plan) {
      const plan = this.scene.layout.plans[this.planAt(x, y)];
      if (plan) onPlan(plan, null);
      return;
    }
    const part = this.scene.pick(x, y)?.part ?? null;
    if (this.unit) return onPart(part);
    const unit = (part && this.unitOf(part)) ?? this.unitNear(x, y);
    if (unit) onPlan(this.plan, unit);
  }

  /** The assembly in whose room a window position is, the smallest if there are several: nobody aims at a bolt. */
  private unitNear(x: number, y: number): Unit | null {
    const { width, height } = this.scene.screen;
    const rooms = this.standing().flatMap(({ unit, box }) => {
      const corners = cornersOf(box).map((corner) => corner.project(this.scene.camera));
      const [across, up] = [corners.map((one) => ((one.x + 1) / 2) * width), corners.map((one) => ((1 - one.y) / 2) * height)];
      const [left, right, top, bottom] = [Math.min(...across), Math.max(...across), Math.min(...up), Math.max(...up)];
      return x > left - BESIDE && x < right + BESIDE && y > top - BESIDE && y < bottom + BESIDE ? [{ unit, size: (right - left) * (bottom - top) }] : [];
    });
    return rooms.sort((one, other) => one.size - other.size)[0]?.unit ?? null;
  }

  /** The mouse is over this place. */
  point(x: number, y: number) {
    const pointed = this.plan ? -1 : this.planAt(x, y);
    if (pointed === this.pointed) return;
    this.pointed = pointed;
    if (!this.plan) this.draw();
    this.viewer.redraw();
  }

  /** Call this whenever the picture has changed. */
  update() {
    if (!this.open) return;
    if (this.titled.length) this.names.move(this.titled.map((box) => this.above(box)));
    else this.names.update();
  }

  private get shape(): 'tall' | 'wide' {
    return this.tall ? 'tall' : 'wide';
  }

  /** The assembly that a part belongs to. */
  unitOf(part: CarPart): Unit | null {
    return part.standIn ? null : this.scene.layout.unitOf(keyOf(part));
  }

  planOf({ plan }: Unit): Plan {
    return this.scene.layout.plans.find(({ id }) => id === plan)!;
  }

  private readonly places: Places = (part) => {
    const unit = this.unitOf(part);
    if (!unit) return null;
    if (this.unit) return unit === this.unit ? { shift: this.scene.layout.shiftIn(keyOf(part), this.spread) } : null;
    if (this.plan) return unit.plan === this.plan.id ? { ...placeOf(unit, this.spread), about: this.middleOfUnit(unit) } : null;
    return { shift: this.middleOf(this.scene.layout.plans.indexOf(this.planOf(unit))) };
  };

  private readonly middles = new Map<Unit, Vector3>();

  /** Where the middle of an assembly is in the car. */
  private middleOfUnit(unit: Unit): Vector3 {
    if (!this.middles.has(unit)) this.middles.set(unit, this.scene.roomFor(this.partsOf(unit), () => ({ shift: new Vector3() })).getCenter(new Vector3()));
    return this.middles.get(unit)!;
  }

  private partsOf(unit: Unit): CarPart[] {
    return this.scene.allParts.filter((part) => this.unitOf(part) === unit);
  }

  // The sheet

  /** Where the middle of the car is on the floor, on the plan with this number. */
  private middleOf(index: number): Vector3 {
    const across = ACROSS[this.shape];
    const column = (index % across) - (across - 1) / 2;
    const row = Math.floor(index / across) - (Math.ceil(this.scene.layout.plans.length / across) - 1) / 2;
    const { long, across: broad } = CELL[this.shape];
    return this.tall ? new Vector3(-column * broad, 0, -row * long) : new Vector3(row * broad, 0, -column * long);
  }

  /** The number of the plan at a window position, or -1. */
  private planAt(x: number, y: number): number {
    const spot = this.scene.floorAt(x, y);
    if (!spot) return -1;
    const { long, across } = CELL[this.shape];
    return this.scene.layout.plans.findIndex((_, index) => {
      const middle = this.middleOf(index);
      return Math.abs(spot.x - middle.x) < across / 2 && Math.abs(spot.z - middle.z) < long / 2;
    });
  }

  /** Draws the outline of the car for every plan. */
  private draw() {
    const points: number[] = [];
    const colors: number[] = [];
    this.scene.layout.plans.forEach((_, index) => {
      const middle = this.middleOf(index);
      const color = (index === this.pointed ? POINTED : LINE).toArray();
      for (const line of this.scene.layout.drawing) {
        line.forEach(([x, z], i) => {
          const [nextX, nextZ] = line[(i + 1) % line.length];
          points.push(middle.x + x, 0, middle.z + z, middle.x + nextX, 0, middle.z + nextZ);
          colors.push(...color, ...color);
        });
      }
    });
    this.drawing.geometry.dispose();
    this.drawing.geometry = new LineSegmentsGeometry().setPositions(points).setColors(colors);
  }

  // What is open

  /** What stands apart: the assemblies of the open plan, or the open one alone, and the room each takes. */
  private standing(): { unit: Unit; box: Box3 }[] {
    const units = this.unit ? [this.unit] : this.plan ? this.scene.layout.unitsIn(this.plan) : [];
    return units.map((unit) => ({ unit, box: this.scene.roomFor(this.partsOf(unit), this.places) }));
  }

  /** The corners of all that is to be in view, with room for the names. */
  private corners(): Vector3[] {
    const boxes = this.standing().map(({ box }) => box);
    const all = boxes.reduce((sum, box) => sum.union(box), new Box3());
    const headroom = (all.max.y - all.min.y) * (this.unit ? HEADROOM.parts : HEADROOM.units);
    return boxes.flatMap((box) => cornersOf(box, headroom));
  }

  /** The room that everything with a name takes. */
  private titled: Box3[] = [];

  /** The parts of an assembly with their names, equal ones once. The largest come first, because their names go before others. */
  private namedParts(unit: Unit): { name: string; box: Box3; go: () => void }[] {
    const size = (box: Box3) => box.getSize(new Vector3()).length();
    return groupEqual(this.partsOf(unit))
      .map(({ name, parts: [part] }) => ({ name: shortName(name), box: this.scene.roomFor([part], this.places), go: () => this.viewer.requests.onPart(part) }))
      .sort((one, other) => size(other.box) - size(one.box));
  }

  /** The spot over the middle of a box, just high enough to clear it as it is seen now. */
  private above(box: Box3): Vector3 {
    const { elements } = this.scene.camera.matrixWorld; // its third column points back at the viewer
    const [x, z] = [elements[8], elements[10]];
    const { x: long, z: broad } = box.getSize(new Vector3());
    const farther = (Math.abs(x) * long + Math.abs(z) * broad) / 2 / (x * x + z * z || 1);
    return box.getCenter(new Vector3()).setY(box.max.y).add(new Vector3(-x * farther, 0, -z * farther));
  }

  private showNames() {
    this.titled = [];
    if (this.spread < NAMED) return this.names.show([]);
    if (this.plan) {
      const named = this.unit ? this.namedParts(this.unit) : this.standing().map(({ unit, box }) => ({ name: unit.name, box, go: () => this.viewer.requests.onPlan(this.plan, unit) }));
      this.titled = named.map(({ box }) => box);
      return this.names.show(named.map(({ name, box, go }) => ({ name, spot: this.above(box), kind: this.unit ? 'piece' : 'unit', onChoose: go })));
    }
    const corner = this.tall ? new Vector3(CAR.side, 0, CAR.front + 0.1) : new Vector3(-CAR.side - 0.1, 0, CAR.front);
    this.names.show(this.scene.layout.plans.map((plan, index) => ({ name: plan.name, spot: this.middleOf(index).add(corner), kind: 'plan', onChoose: () => this.viewer.requests.onPlan(plan, null) })));
  }
}

/** The corners of a box with some more room above it. */
function cornersOf({ min, max }: Box3, above = 0): Vector3[] {
  return [min.x, max.x].flatMap((x) => [min.y, max.y + above].flatMap((y) => [min.z, max.z].map((z) => new Vector3(x, y, z))));
}
