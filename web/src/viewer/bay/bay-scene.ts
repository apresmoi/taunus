// The 3D scene: the model, its two looks, and picking points on its surface.

import {
  type BufferGeometry,
  Color,
  DirectionalLight,
  HemisphereLight,
  type Intersection,
  Material,
  Mesh,
  MeshBasicMaterial,
  type MeshStandardMaterial,
  type Object3D,
  PerspectiveCamera,
  Raycaster,
  Scene,
  Texture,
  Vector2,
  Vector3,
  WebGLRenderer,
} from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { acceleratedRaycast, MeshBVH } from 'three-mesh-bvh';
import { download } from '../camera/download';
import type { Surface } from './bay-camera';

/** 'color' shows the photo texture as it is; 'surface' shows only the shape. */
export type Look = 'color' | 'surface';

const BACKGROUND = 0x2b2d30; // the same as in style.css

export class BayScene implements Surface {
  readonly camera = new PerspectiveCamera(45, 1, 0.03, 15);

  private readonly renderer: WebGLRenderer;
  private readonly scene = new Scene();
  private readonly raycaster = new Raycaster();
  private mesh?: Mesh;
  private index?: MeshBVH;
  private looks?: Record<Look, MeshBasicMaterial | MeshStandardMaterial>;
  private source?: Object3D;

  constructor(canvas: HTMLCanvasElement) {
    this.renderer = new WebGLRenderer({ canvas, antialias: true });
    this.raycaster.firstHitOnly = true;
    this.scene.background = new Color(BACKGROUND);

    // These lights only affect the surface look. The main one moves with the
    // camera and comes in low from the upper left, which brings out the relief.
    const light = new DirectionalLight(0xffffff, 2.8);
    light.position.set(-2.4, 1.6, 0.9);
    this.camera.add(light, light.target);
    this.scene.add(this.camera, new HemisphereLight(0xffffff, 0x40444a, 0.55));
  }

  /**
   * Loads the model and returns its geometry. The vertices are in the same
   * coordinates as cameras.json: the mesh has no transform of its own.
   */
  async load(url: string, signal: AbortSignal, onProgress: (loaded: number, total: number) => void): Promise<BufferGeometry> {
    const bytes = await download(url, signal, onProgress);
    signal.throwIfAborted();
    const gltf = await new GLTFLoader().parseAsync(bytes, url.slice(0, url.lastIndexOf('/') + 1));
    if (signal.aborted) {
      release(gltf.scene);
      signal.throwIfAborted();
    }
    this.source = gltf.scene;
    gltf.scene.updateMatrixWorld();
    const { geometry, material, matrixWorld } = gltf.scene.getObjectByProperty('isMesh', true) as Mesh;
    geometry.applyMatrix4(matrixWorld);
    // Makes picking fast. `indirect` leaves the order of the triangles as it is in the file.
    this.index = new MeshBVH(geometry, { indirect: true });
    geometry.boundsTree = this.index;

    this.looks = this.makeLooks(material as MeshStandardMaterial);
    this.mesh = new Mesh(geometry, this.looks.color);
    this.mesh.raycast = acceleratedRaycast;
    this.scene.add(this.mesh);
    return geometry;
  }

  private makeLooks(original: MeshStandardMaterial): Record<Look, MeshBasicMaterial | MeshStandardMaterial> {
    const anisotropy = Math.min(8, this.renderer.capabilities.getMaxAnisotropy());
    for (const texture of [original.map, original.normalMap]) {
      if (texture) texture.anisotropy = anisotropy;
    }
    // The light is already in the photos, so the texture is shown without any.
    const color = new MeshBasicMaterial({ map: original.map, side: original.side, toneMapped: false });
    // A copy of the original keeps its normal map settings.
    const surface = original.clone();
    surface.map = null;
    surface.color.set(0xc4c4c2);
    surface.roughness = 0.75;
    return { color, surface };
  }

  setLook(look: Look) {
    this.mesh!.material = this.looks![look];
  }

  /** Darkens the photo texture, so that something drawn over it stands out. */
  dim(dimmed: boolean) {
    this.looks!.color.color.set(dimmed ? 0x6a6a6a : 0xffffff);
  }

  resize(width: number, height: number) {
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.setSize(width, height, false);
  }

  render() {
    this.renderer.render(this.scene, this.camera);
  }

  dispose() {
    if (this.looks) {
      this.looks.color.dispose();
      this.looks.surface.dispose();
    }
    if (this.mesh) this.mesh.geometry.boundsTree = undefined;
    if (this.source) release(this.source);
    this.scene.clear();
    this.source = this.mesh = this.index = this.looks = undefined;
    this.renderer.dispose();
    this.renderer.forceContextLoss();
  }

  add(object: Object3D) {
    this.scene.add(object);
  }

  /** The point of the surface seen at a window position, if there is one. */
  pick(x: number, y: number): Vector3 | null {
    return this.hitAt(x, y)?.point ?? null;
  }

  /** The triangle seen at a window position, numbered as in the model file. */
  pickTriangle(x: number, y: number): number | undefined {
    return this.hitAt(x, y)?.faceIndex ?? undefined;
  }

  private hitAt(x: number, y: number): Intersection | undefined {
    const { clientWidth, clientHeight } = this.renderer.domElement;
    const position = new Vector2((x / clientWidth) * 2 - 1, 1 - (y / clientHeight) * 2);
    this.raycaster.setFromCamera(position, this.camera);
    return this.firstHit();
  }

  /** The point of the surface reached from a position in a given direction, if there is one. */
  pickAlong(origin: Vector3, direction: Vector3): Vector3 | null {
    this.raycaster.set(origin, direction);
    return this.firstHit()?.point ?? null;
  }

  closestTo(point: Vector3): Vector3 {
    return this.index!.closestPointToPoint(point)!.point;
  }

  private firstHit(): Intersection | undefined {
    return this.raycaster.intersectObject(this.mesh!, false)[0];
  }
}

function release(root: Object3D) {
  const geometries = new Set<BufferGeometry>();
  const materials = new Set<Material>();
  const textures = new Set<Texture>();
  const images = new Set<ImageBitmap>();
  root.traverse((object) => {
    if (!(object instanceof Mesh)) return;
    geometries.add(object.geometry);
    for (const material of Array.isArray(object.material) ? object.material : [object.material]) materials.add(material);
  });
  for (const material of materials) {
    for (const value of Object.values(material)) if (value instanceof Texture) textures.add(value);
    material.dispose();
  }
  for (const texture of textures) {
    if (typeof ImageBitmap !== 'undefined' && texture.image instanceof ImageBitmap) images.add(texture.image);
    texture.dispose();
  }
  for (const geometry of geometries) geometry.dispose();
  for (const image of images) image.close();
}
