// Castings that are sawn open, as those of an engine in a museum: a plane takes away the half that stands in the way, and
// where it goes through metal, that is painted. Whether it does at some spot is counted: from there on, one comes out of a
// closed shape once more often than one gets into it.

import { AddEquation, CustomBlending, DoubleSide, HalfFloatType, type IUniform, Matrix4, Mesh, NearestFilter, OneFactor, type PerspectiveCamera, PlaneGeometry, RGBAFormat, ShaderMaterial, Vector2, Vector3, type Vector4, WebGLRenderTarget, type WebGLRenderer } from 'three';
import { CORNERS } from './corners';
import { LAMPS } from './lamps';

/** What sawn metal is painted: iron and steel, light alloys, and what is soft. Stands in the numbers of a piece beside where it is drawn, from 1. */
export const SAWN = [
  { material: /iron|steel(?!.*rubber)|white metal/, color: [0.36, 0.022, 0.018] },
  { material: /aluminium|zinc|brass|bronze|copper/, color: [0.52, 0.53, 0.53] },
  { material: /./, color: [0.03, 0.03, 0.032] },
] as const;
/** By how much its number is multiplied there. */
export const TIMES = 4;
const SIZE = 3; // metres of the plane that are looked at

/** For shaders that leave out what lies beyond the plane. `number` is that of the piece in the row with the numbers of its look. */
export const beyond = (number: string) => `(texelFetch(looks, ivec2(4, ${number}), 0).z >= ${TIMES}.0 ? dot(cut.xyz, place) - cut.w : -1.0)`;

export class Sections {
  /** The plane, with what it goes through. */
  readonly mesh: Mesh<PlaneGeometry, ShaderMaterial>;
  private readonly count: ShaderMaterial;
  private readonly picture = new WebGLRenderTarget(1, 1, { format: RGBAFormat, type: HalfFloatType, samples: 4, depthBuffer: false, minFilter: NearestFilter, magFilter: NearestFilter, generateMipmaps: false });

  /** `rows` tells where the pieces are and how they look, and `cut` is the plane: the way that it faces, and how far along that it lies. */
  constructor(rows: Record<'homes' | 'looks' | 'bend', IUniform>, private readonly cut: { value: Vector4 }, shared: Record<string, IUniform>) {
    this.count = new ShaderMaterial({
      uniforms: { ...rows, cut },
      side: DoubleSide,
      transparent: true,
      depthTest: false,
      depthWrite: false,
      blending: CustomBlending,
      blendEquation: AddEquation,
      blendSrc: OneFactor,
      blendDst: OneFactor,
      vertexShader: /* glsl */ `
        ${CORNERS}
        uniform highp sampler2D looks;
        uniform vec4 cut;
        flat varying int vPaint;
        varying float vBeyond;
        void main() {
          int number = NUMBER;
          vec3 place = placeIn(homeOf(number), position);
          vPaint = int(texelFetch(looks, ivec2(4, number), 0).z) / ${TIMES} - 1;
          vBeyond = dot(cut.xyz, place) - cut.w;
          gl_Position = projectionMatrix * viewMatrix * vec4(place, 1.0);
        }`,
      fragmentShader: /* glsl */ `
        flat varying int vPaint;
        varying float vBeyond;
        const vec3 PAINTS[${SAWN.length}] = vec3[${SAWN.length}](${SAWN.map(({ color }) => `vec3(${color.join()})`).join()});
        void main() {
          if (vPaint < 0 || vBeyond > 0.0) discard;
          gl_FragColor = vec4(PAINTS[vPaint], 1.0) * (gl_FrontFacing ? -1.0 : 1.0);
        }`,
    });
    this.mesh = new Mesh(new PlaneGeometry(SIZE, SIZE), new ShaderMaterial({
      uniforms: { ...shared, cut, counted: { value: this.picture.texture } },
      side: DoubleSide,
      alphaToCoverage: true,
      vertexShader: /* glsl */ `
        varying highp vec3 vPlace;
        void main() {
          vPlace = (modelMatrix * vec4(position, 1.0)).xyz;
          gl_Position = projectionMatrix * viewMatrix * vec4(vPlace, 1.0);
        }`,
      fragmentShader: /* glsl */ `
        uniform highp sampler2D counted;
        uniform vec4 cut;
        uniform vec3 eye;
        varying highp vec3 vPlace;
        vec2 fold(vec3 way) {
          vec2 at = way.xy / (abs(way.x) + abs(way.y) + abs(way.z));
          if (way.z >= 0.0) return at;
          return (1.0 - abs(at.yx)) * vec2(at.x >= 0.0 ? 1.0 : -1.0, at.y >= 0.0 ? 1.0 : -1.0);
        }
        ${LAMPS}
        void main() {
          vec4 sum = texelFetch(counted, ivec2(gl_FragCoord.xy), 0);
          if (sum.a < 0.05) discard;
          vec3 toEye = normalize(eye - vPlace);
          float edge = pow(1.0 - clamp(dot(toEye, cut.xyz), 0.0, 1.0), 5.0);
          vec3 color = sum.rgb / sum.a * (lightFrom(cut.xyz) * 0.85 + 0.15) + (0.04 + 0.5 * edge) * mirroredFrom(reflect(-toEye, cut.xyz), 0.35);
          gl_FragColor = vec4(color, clamp(sum.a, 0.0, 1.0));
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`,
    }));
    this.mesh.matrixAutoUpdate = false;
    this.mesh.visible = false;
  }

  /** Lays the plane through a spot. */
  put(facing: Vector3, at: Vector3) {
    this.mesh.matrix.lookAt(facing, new Vector3(), new Vector3(0, 1, 0)).premultiply(new Matrix4().makeTranslation(at));
  }

  /** Counts for the picture that is drawn next. `draw` draws everything that is sawn with a material into a picture. */
  look(renderer: WebGLRenderer, camera: PerspectiveCamera, draw: (material: ShaderMaterial, picture: WebGLRenderTarget) => void) {
    const { x, y, z, w } = this.cut.value;
    // From behind there is nothing to be seen of it.
    this.mesh.visible = new Vector3().setFromMatrixPosition(camera.matrixWorld).dot(new Vector3(x, y, z)) > w;
    if (!this.mesh.visible) return;
    const { width, height } = renderer.getDrawingBufferSize(new Vector2());
    this.picture.setSize(width, height);
    draw(this.count, this.picture);
  }

  dispose() {
    this.mesh.geometry.dispose();
    for (const thing of [this.mesh.material, this.count, this.picture]) thing.dispose();
  }
}
