// The microphones on the car, as large as they are, for the owner to put where they sat.

import { BoxGeometry, EdgesGeometry, Group, LineBasicMaterial, LineSegments, MathUtils, Mesh, MeshBasicMaterial, Vector3 } from 'three';
import type { MicPlace, Spot } from '../../data/microphones';
import { Tags } from '../names/tags';
import type { CarViewer } from './car-viewer';

const { degToRad } = MathUtils;

const [WIDE, HIGH, THICK] = [0.031, 0.046, 0.022]; // metres
const FORWARDS = new Vector3(0, 0, 1);

export class Microphones {
  private readonly models = new Group();
  private readonly shape = new BoxGeometry(WIDE, HIGH, THICK).translate(0, 0, THICK / 2); // it lies on its back
  private readonly edges = new EdgesGeometry(this.shape);
  private readonly looks = {
    chosen: new MeshBasicMaterial({ color: 0xff7f45 }), // as in base.css: --accent
    other: new MeshBasicMaterial({ color: 0x7fd1ff }), // and the names of microphones
    edges: new LineBasicMaterial({ color: 0x1c1d1f }),
  };
  private readonly tags: Tags;
  /** Gets the spot that is clicked, while a microphone is chosen. */
  private onSpot: ((spot: Spot) => void) | null = null;
  /** Their names go on `layer`. */
  constructor(
    private readonly viewer: CarViewer,
    layer: HTMLElement,
  ) {
    this.tags = new Tags(layer, viewer.scene.camera, viewer.scene);
    viewer.scene.add(this.models);
  }

  /** Shows them all, or with its name only the chosen one, for which `onSpot` then gets where it is to go. */
  show(places: MicPlace[], chosen: MicPlace | null, onChoose: (place: MicPlace) => void, onSpot: (spot: Spot) => void) {
    this.onSpot = chosen && onSpot;
    this.models.clear();
    for (const place of places) {
      const model = new Mesh(this.shape, place.id === chosen?.id ? this.looks.chosen : this.looks.other);
      model.add(new LineSegments(this.edges, this.looks.edges));
      model.position.set(...place.at);
      model.quaternion.setFromUnitVectors(FORWARDS, new Vector3(...place.facing).normalize());
      this.models.add(model);
    }
    const named = chosen ? places.filter(({ id }) => id === chosen.id) : places;
    this.tags.show(named.map((place) => ({
      name: place.name,
      spot: new Vector3(...place.at).addScaledVector(new Vector3(...place.facing), THICK),
      kind: chosen ? 'part' : 'mic',
      onChoose: chosen ? undefined : () => onChoose(place),
    })));
    this.viewer.redraw();
  }

  lookAt({ at, look: { azimuth, polar, radius } }: MicPlace) {
    this.viewer.camera.showBall(new Vector3(...at), radius, 0.85, { azimuth: degToRad(azimuth), polar: degToRad(polar) });
  }

  /** Takes the hood out of the picture, and whole groups of parts, to get at what is behind them. */
  clear(groups: string[]) {
    const { scene } = this.viewer;
    const place = { shift: new Vector3() };
    scene.layOut((part) => (groups.includes(part.group) || scene.openingOf(part)?.id === 'hood' ? null : place), { atOnce: true, onFloor: true });
    this.viewer.redraw();
  }

  /** Returns whether the click was for a microphone. */
  tap(x: number, y: number): boolean {
    if (!this.onSpot) return false;
    const seen = this.viewer.scene.pick(x, y);
    if (seen) this.onSpot({ at: seen.point.toArray(), facing: seen.facing.toArray() });
    return true;
  }

  end() {
    if (!this.models.children.length) return;
    this.onSpot = null;
    this.models.clear();
    this.tags.show([]);
    this.viewer.scene.layOut(null, { atOnce: true });
  }

  /** Call this whenever the picture has changed. */
  update() {
    this.tags.update();
  }
}
