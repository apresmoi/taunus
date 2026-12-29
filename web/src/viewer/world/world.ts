import { branches, photographs, type Photographs } from './files';
import { shadows } from './shade';
import { verge } from './verge';
import { along } from '../../sim/road';
import { forest } from './forest';
import { type Matrix4, type Texture, CanvasTexture, Color, Group, Mesh, Vector3, type WebGLRenderer } from 'three';
import { canvas, surface, Tile } from './tile';
import { countryside, foliage } from './plants';
import { landmarks } from './buildings';
import { lighting, sunlight } from './light';
import { herd } from './herd';
import { Damage } from './damage';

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
  /** Where the trees let the sun through: a map of depths around the eye, and the way to it. */
  get treeShade() {
    return this.sunlightMap ? { map: this.sunlightMap.depth, matrix: this.sunlightMap.matrix } : null;
  }
  /** Bends the grass where a wheel has gone. */
  press(station: number, left: number) {
    this.blades?.press(station, left);
  }
  restoreGrass() {
    this.blades?.reset();
  }
  /** Says where the car is, for the wind that it makes. */
  setCar(x: number, z: number, speed: number) {
    this.light?.uniforms.wake.value.set(x, z, Math.abs(speed));
  }
  sunAt(x: number, z: number) {
    return this.sunlightMap?.sunAt(x, z) ?? 1;
  }
  readonly haze = new Color(0xc5caca);
  readonly phone: boolean;
  private readonly tiles: Mesh[] = [];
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
    const scale = this.phone ? 2 : 4;
    const shade = canvas(256 * scale, 800 * scale);
    shade.fillStyle = 'white';
    shade.fillRect(0, 0, shade.canvas.width, shade.canvas.height);
    let start = performance.now();
    let share = 0;
    const { scheduler } = window as Window & { scheduler?: { yield?(): Promise<void> } };
    const pause = async () => {
      if (performance.now() - start < 12) return;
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
    const geometries = [];
    for (let i = 0; i < 60; i++) {
      if (signal.aborted || this.disposed) break;
      share = i / 60;
      const tile = new Tile(i * 100, this.phone, shade);
      const grass = new Tile(i * 100, this.phone, shade);
      surface(tile);
      await pause();
      countryside(tile, grass);
      await pause();
      landmarks(tile);
      animals.push(...tile.animals);
      trees.push(...tile.trees);
      for (const part of [tile, grass]) {
        const geometry = part.geometry();
        this.damage.register(part, geometry);
        geometries.push(geometry);
        await pause();
      }
    }
    await pause();
    this.photos = await pending;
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
    light.aggregate.anisotropy = light.crazed.anisotropy = this.phone ? 4 : this.renderer.capabilities.getMaxAnisotropy();
    this.sunlightMap = shadows(this.renderer, this.phone, atlas);
    light.uniforms.depthMap.value = this.sunlightMap.depth;
    light.uniforms.sunMatrix.value = this.sunlightMap.matrix;
    this.blades = verge(this.phone, shade, light.material);
    this.group.add(light.sky, this.blades.group);
    for (const geometry of geometries) {
      const mesh = new Mesh(geometry, light.material);
      this.group.add(mesh);
      this.tiles.push(mesh);
    }
    share = 0.992;
    await pause();
    if (signal.aborted || this.disposed) {
      this.dispose();
      return;
    }
    this.woods = await forest(light, this.phone, shade, trees, pause, await stems, signal);
    if (signal.aborted || this.light !== light) {
      this.dispose();
      return;
    }
    this.cattle = herd(animals, this.phone);
    this.group.add(this.woods.group, this.cattle.group);
    shadow.needsUpdate = true;
    onProgress(1);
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
    this.blades?.update(along(eye.x, eye.z).metres);
    this.light.sky.position.copy(eye);
    this.light.uniforms.eye.value.copy(eye);
    this.light.uniforms.time.value = this.clock;
    for (let i = 0; i < this.tiles.length; i++) {
      const mesh = this.tiles[i];
      const sphere = mesh.geometry.boundingSphere!;
      const range = i % 2 ? (this.phone ? 45 : 95) : this.phone ? 355 : 750;
      const visible = sphere.center.distanceTo(eye) < sphere.radius + range;
      // Keep the CPU copy for the return trip, but release the buffers behind the car.
      if (mesh.visible && !visible) mesh.geometry.dispose();
      mesh.visible = visible;
    }
    if (!this.woods) return;
    this.light.sky.visible = false;
    if (this.blades) this.blades.group.visible = false;
    this.sunlightMap?.update(this.group, eye);
    this.light.sky.visible = true;
    if (this.blades) this.blades.group.visible = true;
  }
  dispose() {
    this.disposed = true;
    for (const mesh of this.tiles) mesh.geometry.dispose();
    this.sunlightMap?.dispose();
    this.sunlightMap = undefined;
    this.blades?.dispose();
    this.blades = undefined;
    if (this.photos) for (const photo of Object.values(this.photos)) photo.dispose();
    this.photos = undefined;
    this.cattle?.dispose();
    this.cattle = undefined;
    this.woods?.dispose();
    this.woods = undefined;
    this.damage.clear();
    this.tiles.length = 0;
    this.group.clear();
    if (!this.light) return;
    const { material, grain, sky, uniforms } = this.light;
    material.dispose();
    grain.dispose();
    sky.material.dispose();
    sky.geometry.dispose();
    uniforms.atlas.value.dispose();
    uniforms.shade.value.dispose();
    this.light = undefined;
  }
}
