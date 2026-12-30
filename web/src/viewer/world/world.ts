import { branches, photographs, type Photographs } from './files';
import { shadows } from './shade';
import { verge } from './verge';
import { crops } from './crops';
import { along, length, village } from '../../sim/road';
import { forest } from './forest';
import { type Matrix4, type Texture, CanvasTexture, Color, Group, Mesh, Vector3, type WebGLRenderer } from 'three';
import { canvas, Tile } from './tile';
import { foliage } from './plants';
import { planting } from '../../sim/scenery';
import { reliefMap } from './land/ridges';
import { stream } from './land/stream';
import { lighting, sunlight } from './light';
import { herd } from './herd';
import { Damage } from './damage';
import type { Obstacle } from '../../sim/scenery';
import { props } from './props';

export class World {
  /** What the car has knocked over. */
  readonly damage = new Damage(() => this.sunlightMap?.invalidate());
  readonly group = new Group();
  readonly sun = sunlight.clone();
  // Kloofendal daylight, with the same estimated exposure and white balance as the car.
  readonly sunColor = new Color(1, 0.98, 0.886);
  readonly skyColor = new Color(0.177, 0.206, 0.302);
  /** Takes what the car hides on the ground: a map of depths from the sun with the way to it from the world, and how much of the sky each spot of the ground under it sees, with the way to the car's ground from the world. */
  shade({ map, matrix, floor, plane }: { map: Texture; matrix: Matrix4; floor: Texture; plane: Matrix4 }) {
    if (!this.light) return;
    const { withCar, carMap, carMatrix, carFloor, carPlane } = this.light.uniforms;
    [withCar.value, carMap.value, carMatrix.value, carFloor.value, carPlane.value] = [true, map, matrix, floor, plane];
  }
  private sunlightMap?: ReturnType<typeof shadows>;
  private blades?: ReturnType<typeof verge>;
  private crops?: ReturnType<typeof crops>;
  /** Where the trees let the sun through: a map of depths around the eye, and the way to it. */
  get treeShade() {
    return this.sunlightMap ? { map: this.sunlightMap.depth, matrix: this.sunlightMap.matrix } : null;
  }
  get prints() {
    return this.light!.prints;
  }
  /** Says where the car is, for the wind that it makes. */
  setCar(x: number, z: number, speed: number) {
    this.light?.uniforms.wake.value.set(x, z, Math.abs(speed));
  }
  /** Draws the world for the paint and the chrome of the car, in which nobody can tell one blade of grass from the next. */
  mirrored(draw: () => void) {
    const grass = this.blades?.group;
    if (!grass?.visible) return draw();
    grass.visible = false;
    try {
      draw();
    } finally {
      grass.visible = true;
    }
  }
  sunAt(x: number, z: number) {
    return this.sunlightMap?.sunAt(x, z) ?? 1;
  }
  readonly haze = new Color(0xc5caca);
  readonly phone: boolean;
  private tiles?: ReturnType<typeof stream>;
  private map?: Awaited<ReturnType<typeof reliefMap>>;
  private terrain?: ReturnType<Awaited<ReturnType<typeof reliefMap>>['attach']>;
  private light?: ReturnType<typeof lighting>;
  private photos?: Photographs;
  private disposed = false;
  private cattle?: ReturnType<typeof herd>;
  private woods?: Awaited<ReturnType<typeof forest>>;
  private readonly renderer: WebGLRenderer;
  constructor(renderer: WebGLRenderer, options: { phone: boolean }) {
    this.renderer = renderer;
    this.phone = options.phone;
  }
  async load(onProgress: (share: number) => void, signal: AbortSignal) {
    const animals: Tile['animals'] = [];
    const trees: Tile['trees'] = [];
    const scale = this.phone ? 1 : 2;
    const shade = canvas(512 * scale, 1600 * scale);
    shade.fillStyle = 'white';
    shade.fillRect(0, 0, shade.canvas.width, shade.canvas.height);
    let start = performance.now();
    let share = 0;
    const { scheduler } = window as Window & { scheduler?: { yield?(): Promise<void> } };
    const pause = async () => {
      if (performance.now() - start < 4) return;
      onProgress(share);
      if (scheduler?.yield) await scheduler.yield();
      else await new Promise((resolve) => setTimeout(resolve, 0));
      start = performance.now();
    };
    // Decode the pictures while the CPU is laying out the road. Observe failures immediately, then
    // propagate them when the tiles are ready for their material.
    const pending = photographs(this.phone, signal);
    const stems = branches(signal);
    void stems.catch(() => {});
    void pending.catch(() => {});
    this.tiles = stream(this.group, this.phone, this.damage, () => this.sunlightMap?.invalidate());
    const map = reliefMap(this.phone, signal);
    void map.catch(() => {});
    void this.tiles.ready.catch(() => {});
    for (let begin = 0; begin < length; begin += 100) {
      const layout = new Tile(begin, this.phone, shade);
      planting(layout);
      animals.push(...layout.animals);
      trees.push(...layout.trees);
      share = .4 * begin / length;
      await pause();
    }
    try {
      this.photos = await pending;
      this.map = await map;
      await this.tiles.ready;
    } catch (error) {
      this.dispose();
      throw error;
    }
    if (signal.aborted || this.disposed) {
      this.dispose();
      return;
    }
    const atlas = new CanvasTexture(foliage(this.phone, this.photos.sprays.image as ImageBitmap));
    atlas.flipY = false;
    atlas.premultiplyAlpha = true;
    const shadow = new CanvasTexture(shade.canvas);
    shadow.flipY = false;
    const light = lighting(this.phone, atlas, shadow, this.photos);
    this.light = light;
    this.photos.roadTexture.anisotropy = this.phone ? 2 : 4;
    this.sunlightMap = shadows(this.renderer, this.phone, atlas);
    light.uniforms.depthMap.value = this.sunlightMap.depth;
    light.uniforms.sunMatrix.value = this.sunlightMap.matrix;
    this.blades = verge(this.phone, shade, light.material);
    this.crops = crops(this.phone, light.material);
    this.blades.group.add(this.crops.group);
    this.group.add(light.sky, this.blades.group, this.damage.prepare(light.material));
    this.tiles.attach(light);
    this.terrain = this.map.attach(light);
    this.group.add(this.terrain);
    share = .72;
    await pause();
    if (signal.aborted || this.disposed) {
      this.dispose();
      return;
    }
    this.woods = await forest(light, this.phone, shade, trees, pause, await stems, signal, this.damage);
    if (signal.aborted || this.light !== light) {
      this.dispose();
      return;
    }
    this.cattle = herd(animals, this.phone, this.damage);
    this.group.add(this.woods.group, this.cattle.group);
    await this.cattle.ready;
    shadow.needsUpdate = true;
    onProgress(1);
  }
  private targets?: Mesh;
  stage(things: Obstacle[] | null) {
    if (this.targets) {
      this.damage.unregister(this.targets.geometry);
      this.targets.removeFromParent();
      this.targets.geometry.dispose();
      this.targets = undefined;
    }
    this.cattle?.stage(things?.find(thing => thing.kind === 'cow'));
    this.woods?.stage(things?.find(thing => thing.kind === 'tree'));
    this.sunlightMap?.invalidate();
    if (!this.light || !things?.some(thing => thing.kind !== 'cow' && thing.kind !== 'tree')) return;
    const tile = props(things, this.phone);
    const geometry = tile.geometry();
    this.damage.register(tile, geometry);
    this.targets = new Mesh(geometry, this.light.material);
    this.targets.name = 'Crash test';
    // A moving target can leave its original bounds entirely.
    this.targets.frustumCulled = false;
    this.group.add(this.targets);
  }
  prepare(station: number) {
    return this.tiles?.prepare(station);
  }
  cancelVisit() {
    this.tiles?.cancel();
  }
  /** For wind and cattle. It goes on while one car takes the place of another. */
  private clock = 0;
  /** `view` is where the camera stands and how it is turned, and `lens` 1 / tan(half the angle of the picture). So many seconds have gone by. */
  update(view: Matrix4, lens: number, seconds: number) {
    if (!this.light) return;
    this.clock += seconds;
    const eye = new Vector3().setFromMatrixPosition(view);
    this.cattle?.update(eye, this.clock);
    this.woods?.update(view, lens);
    const { metres: station, left } = along(eye.x, eye.z);
    // The crops extend 160 m each way. In town all their instances are empty.
    // The gardens and their weeds live on the tiles.
    const inside = station > village[0] + 164 && station < village[1] - 164;
    if (!inside) {
      this.blades?.update(station);
      this.crops?.update(station, left);
    }
    this.map?.town(inside);
    this.light.sky.position.copy(eye);
    this.light.uniforms.eye.value.copy(eye);
    this.light.uniforms.time.value = this.clock;
    this.tiles?.update(eye);
    if (!this.woods) return;
    this.light.sky.visible = false;
    if (this.blades) this.blades.group.visible = false;
    if (this.terrain) this.terrain.visible = false;
    this.sunlightMap?.update(this.group, eye);
    if (this.terrain) this.terrain.visible = true;
    this.light.sky.visible = true;
    if (this.blades) this.blades.group.visible = !inside;
  }
  dispose() {
    this.disposed = true;
    this.stage(null);
    this.tiles?.dispose();
    this.tiles = undefined;
    this.map?.dispose();
    this.map = undefined;
    this.terrain?.material.dispose();
    this.terrain = undefined;
    this.sunlightMap?.dispose();
    this.sunlightMap = undefined;
    this.blades?.dispose();
    this.blades = undefined;
    this.crops?.dispose();
    this.crops = undefined;
    if (this.photos) for (const photo of Object.values(this.photos)) photo.dispose();
    this.photos = undefined;
    this.cattle?.dispose();
    this.cattle = undefined;
    this.woods?.dispose();
    this.woods = undefined;
    this.damage.clear();

    this.group.clear();
    if (!this.light) return;
    const { material, grain, sky, uniforms } = this.light;
    material.dispose();
    this.light.road.dispose();
    this.light.middle.dispose();
    this.light.verge.dispose();
    grain.dispose();
    sky.material.dispose();
    sky.geometry.dispose();
    uniforms.atlas.value.dispose();
    uniforms.shade.value.dispose();
    this.light = undefined;
  }
}
