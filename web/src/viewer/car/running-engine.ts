// Runs the engine, slowly enough to follow, and turns what it drives in the chosen gear.

import { MathUtils } from 'three';
import type { Group } from './car-scene';
import type { CarViewer } from './car-viewer';
import type { Gear } from './drive';

const { degToRad } = MathUtils;

const CRANKING = 150; // degrees per second
const GEARBOX = ['input-shaft', 'gearbox-case', 'main-shaft']; // the parts to look at for the gears
const FROM_THE_SIDE = { azimuth: degToRad(72), polar: degToRad(74) };

export class RunningEngine {
  /** Of the crankshaft, in degrees. Null while the engine stands. */
  private angle: number | null = null;
  private shown: Group | null = null;

  constructor(private readonly viewer: CarViewer) {}

  /** Whether the models say how it moves. */
  get canRun(): boolean {
    return this.viewer.scene.canRun;
  }

  run(running: boolean) {
    const { scene, state } = this.viewer;
    if (running === state.getState().running) return;
    this.angle = running ? 0 : null;
    state.setState({ running, gear: null, bare: running });
    scene.setGear('N');
    scene.setAngle(this.angle);
    this.show(running ? 'engine' : null);
  }

  change(gear: Gear) {
    const { scene, state, camera } = this.viewer;
    scene.setGear(gear);
    state.setState({ gear });
    if (this.shown?.id === 'drivetrain') return;
    this.show('drivetrain');
    const parts = this.shown!.parts.filter(({ id }) => GEARBOX.includes(id));
    camera.showBall(...this.viewer.ballAround(parts), 1, FROM_THE_SIDE);
  }

  /** Takes the car away around it, or puts it back. The engine goes on running. */
  setBare(bare: boolean) {
    const { scene, state } = this.viewer;
    state.setState({ bare });
    scene.setFocus(this.shown, bare);
    this.viewer.redraw();
  }

  /** The gears that this version has. */
  get gears(): Gear[] {
    return this.viewer.scene.gears;
  }

  /** How often the engine turns for one turn of the propeller shaft and of the wheels. Null in neutral. */
  get ratios() {
    return this.viewer.scene.ratios;
  }

  /** Turns it on by some seconds. Returns whether it moved. */
  move(seconds: number): boolean {
    if (this.angle === null) return false;
    this.angle += CRANKING * seconds;
    this.viewer.scene.setAngle(this.angle);
    this.viewer.redraw();
    return true;
  }

  private show(id: string | null) {
    this.shown = this.viewer.scene.groups.find((group) => group.id === id) ?? null;
    this.viewer.showAlone(this.shown, this.viewer.state.getState().bare);
  }
}
