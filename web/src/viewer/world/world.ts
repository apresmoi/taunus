import { panorama } from './sky';
import { shadows } from './shade';
import { verge } from './verge';
import { along } from '../../sim/road';
import { forest } from './forest';
import { Matrix4, type Texture, CanvasTexture, Color, Group, Mesh, type Vector3, type WebGLRenderer } from 'three';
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
  // Estimated linear irradiance relative to the sun at the end of the afternoon.
  readonly sunColor = new Color(1, 0.86, 0.64);
  readonly skyColor = new Color(0.17, 0.21, 0.28);
  /** What the car hides on the ground: a map of depths from the sun with the way to it from the world, and how much of the sky each spot of the ground under it sees, with the way to the car's ground from the world. */
  carShadow: { map: Texture; matrix: Matrix4; floor: Texture; plane: Matrix4 } | null = null;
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
  private skyMap?: Awaited<ReturnType<typeof panorama>>;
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
    const scale = this.phone ? 3 : 6;
    const shade = canvas(256 * scale, 800 * scale);
    shade.fillStyle = 'white';
    shade.fillRect(0, 0, shade.canvas.width, shade.canvas.height);
    let start = performance.now();
    let share = 0;
    const pause = async () => {
      if (performance.now() - start < 12) return;
      onProgress(share);
      await new Promise((resolve) => setTimeout(resolve, 0));
      start = performance.now();
    };
    const atlas = new CanvasTexture(await foliage(this.phone, pause));
    atlas.flipY = false;
    const shadow = new CanvasTexture(shade.canvas);
    shadow.flipY = false;
    const light = lighting(this.phone, atlas, shadow);
    this.light = light;
    light.aggregate.anisotropy = light.crazed.anisotropy = this.renderer.capabilities.getMaxAnisotropy();
    this.sunlightMap = shadows(this.renderer, this.phone, atlas);
    light.uniforms.depthMap.value = this.sunlightMap.depth;
    light.uniforms.sunMatrix.value = this.sunlightMap.matrix;
    this.blades = verge(this.phone, shade, light.material);
    this.group.add(light.sky, this.blades.group);
    await pause();
    for (let i = 0; i < 60; i++) {
      if (signal.aborted || this.light !== light) {
        this.dispose();
        return;
      }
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
        const mesh = new Mesh(part.geometry(), light.material);
        this.damage.register(part, mesh.geometry);
        this.group.add(mesh);
        this.tiles.push(mesh);
      }
      await pause();
    }
    share = 0.986;
    await pause();
    this.skyMap = await panorama(this.renderer, this.phone, light.uniforms, pause);
    if (signal.aborted || this.light !== light) {
      this.dispose();
      return;
    }
    light.uniforms.panorama.value = this.skyMap.texture;
    share = 0.992;
    await pause();
    this.woods = await forest(this.renderer, light, this.phone, shade, trees, pause);
    if (signal.aborted || this.light !== light) {
      this.dispose();
      return;
    }
    this.cattle = herd(animals, this.phone);
    this.group.add(this.woods.group, this.cattle.group);
    shadow.needsUpdate = true;
    onProgress(1);
  }
  update(eye: Vector3, seconds: number) {
    if (!this.light) return;
    this.cattle?.update(eye, seconds);
    this.woods?.update(eye);
    this.blades?.update(along(eye.x, eye.z).metres);
    const { uniforms } = this.light;
    uniforms.withCar.value = this.carShadow !== null;
    if (this.carShadow) {
      uniforms.carMap.value = this.carShadow.map;
      uniforms.carMatrix.value = this.carShadow.matrix;
      uniforms.carFloor.value = this.carShadow.floor;
      uniforms.carPlane.value = this.carShadow.plane;
    }
    this.light.sky.position.copy(eye);
    this.light.uniforms.eye.value.copy(eye);
    this.light.uniforms.time.value = seconds;
    for (let i = 0; i < this.tiles.length; i++) {
      const mesh = this.tiles[i];
      const sphere = mesh.geometry.boundingSphere!;
      mesh.visible =
        sphere.center.distanceTo(eye) < sphere.radius + (i % 2 ? (this.phone ? 45 : 95) : this.phone ? 370 : 760);
    }
    if (!this.woods) return;
    this.light.sky.visible = false;
    if (this.blades) this.blades.group.visible = false;
    this.sunlightMap?.update(this.group, eye);
    this.light.sky.visible = true;
    if (this.blades) this.blades.group.visible = true;
  }
  dispose() {
    for (const mesh of this.tiles) mesh.geometry.dispose();
    this.sunlightMap?.dispose();
    this.sunlightMap = undefined;
    this.blades?.dispose();
    this.blades = undefined;
    this.skyMap?.dispose();
    this.skyMap = undefined;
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
    this.light.aggregate.dispose();
    this.light.crazed.dispose();
    sky.material.dispose();
    sky.geometry.dispose();
    uniforms.atlas.value.dispose();
    uniforms.shade.value.dispose();
    this.light = undefined;
  }
}
