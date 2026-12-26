// What a surface looks like close up, and how it takes the soft light of the dome.

import {
  Color,
  type IUniform,
  type Material,
  MeshPhysicalMaterial,
  MeshStandardMaterial,
  type Texture,
  Vector4,
} from 'three';
import { type Dome, DOME_SHADER } from './dome';
import { makePatterns, type Pattern, PATTERNS } from './patterns';

/** What a surface is made of, as far as one can see it. */
export interface Finish {
  /** 0 is a mirror, 1 is matt. */
  roughness: number;
  metalness?: number;
  /** The plain colour, if it isn't the one in the model file. */
  color?: number;
  /** A clear, hard layer on top, as on car paint: how much of it, and how matt. */
  coat?: [number, number];
  /** Fine relief: which pattern, how wide one picture of it is, and how deep. Both in metres. */
  relief?: [Pattern, number, number];
  /** How much its colour and its shine differ from spot to spot. */
  wear?: number;
  /** How much dust lies on what faces up. */
  dust?: number;
  /** Light shining through it, as in lamps, as a share of its colour. */
  glow?: number;
}

/** What the owner's photos show of a part. */
export interface Paint {
  /** The picture of its group, for which the model has places. */
  picture: IUniform<Texture | null>;
  /** The typical colour of the part, for the sides that no photo shows. */
  color?: string;
}

const LOOKS_LIKE = 0.25; // how much of a metal is left to the material, where a photo already shows how it looks

const LAMP = 0.22; // light from the viewer, so that nothing is quite black
const DUST = 'vec3(0.26, 0.235, 0.2)';

export class Surfaces {
  private readonly patterns = { value: makePatterns() };
  private readonly lamp = { value: LAMP };

  constructor(private readonly dome: Dome) {}

  /** A new material for a part. `own` is the plain one from the model file. */
  make(own: MeshStandardMaterial, finish: Finish, paint?: Paint): Material {
    const Kind = finish.coat ? MeshPhysicalMaterial : MeshStandardMaterial;
    const { opacity, transparent, side } = own;
    const { metalness = 0 } = finish;
    const material = new Kind({
      color: paint?.color ?? finish.color ?? withoutTint(own.color),
      roughness: finish.roughness,
      metalness: paint?.color ? metalness * LOOKS_LIKE : metalness,
      opacity,
      transparent,
      side,
      depthWrite: !transparent,
      premultipliedAlpha: transparent,
    });
    material.name = own.name;
    if (material instanceof MeshPhysicalMaterial && finish.coat) [material.clearcoat, material.clearcoatRoughness] = finish.coat;
    if (finish.glow) material.emissive.copy(material.color).multiplyScalar(finish.glow);
    return this.light(material, finish, paint);
  }

  /** Lets a material take the light of the dome. */
  light<T extends MeshStandardMaterial>(material: T, { relief, wear = 0, dust = 0 }: Partial<Finish> = {}, paint?: Paint): T {
    const [pattern, width, depth]: [Pattern, number, number] = relief ?? ['grains', 1, 0];
    const own: Record<string, IUniform> = {
      patterns: this.patterns,
      viewerLamp: this.lamp,
      reliefKind: { value: new Vector4(...PATTERNS[pattern]) },
      reliefSize: { value: [1 / width, depth] },
      wearAndDust: { value: [wear, dust] },
    };
    if (paint) own.paint = paint.picture;
    // One program for each mix of these
    const kinds = [relief ? 'RELIEF' : '', wear || dust ? 'WORN' : '', paint ? 'PAINTED' : '', material.transparent ? 'CLEAR' : ''].filter(Boolean);
    const defines = kinds.map((kind) => `#define ${kind}\n`).join('');
    const { onBeforeCompile, customProgramCacheKey } = material;
    const key = `dome ${kinds.join(' ')} ${customProgramCacheKey.call(material)}`;
    material.customProgramCacheKey = () => key;
    material.onBeforeCompile = (shader, renderer) => {
      onBeforeCompile.call(material, shader, renderer);
      Object.assign(shader.uniforms, this.dome.uniforms, own);
      shader.vertexShader = (defines + shader.vertexShader)
        .replace('#include <common>', `#include <common>\n${VARYINGS}`)
        .replace('#include <project_vertex>', `#include <project_vertex>\n${VERTEX}`);
      shader.fragmentShader = defines + CHANGES.reduce((text, [after, code]) => text.replace(after, `${after}\n${code}`), shader.fragmentShader);
    };
    return material;
  }
}

/** Black rubber and plastic have no colour of their own. The plain models give them a tinge of blue. */
function withoutTint(color: Color): Color {
  const { r, g, b } = color;
  return Math.max(r, g, b) < 0.1 && Math.min(r, g, b) > Math.max(r, g, b) * 0.6 ? new Color((r + g + b) / 3, (r + g + b) / 3, (r + g + b) / 3) : color;
}

const VARYINGS = /* glsl */ `
varying vec3 vPlace; // in the car
varying vec3 vPart; // and in the part itself, which goes along when that moves
varying vec3 vPartNormal;
#ifdef PAINTED
  varying vec2 vPaint;
#endif
`;

const VERTEX = /* glsl */ `
vPlace = (modelMatrix * vec4(transformed, 1.0)).xyz;
vPart = position;
vPartNormal = normal;
#ifdef PAINTED
  vPaint = uv;
#endif
`;

/** What to add to the fragment shader, and after which of its lines. */
const CHANGES: [string, string][] = [
  ['#include <common>', /* glsl */ `
${VARYINGS}
${DOME_SHADER}
uniform sampler2D patterns;
uniform float viewerLamp;
uniform vec4 reliefKind;
uniform float reliefSize[2];
uniform float wearAndDust[2];
#ifdef PAINTED
  uniform sampler2D paint;
#endif

/** The patterns laid over the part from three sides. */
vec4 patternAt(float scale) {
  vec3 share = pow(abs(normalize(vPartNormal)), vec3(4.0));
  share /= share.x + share.y + share.z;
  vec3 at = vPart * scale;
  return texture2D(patterns, at.zy) * share.x + texture2D(patterns, at.xz) * share.y + texture2D(patterns, at.xy) * share.z;
}`],
  ['#include <color_fragment>', /* glsl */ `
float stain = 0.5;
#ifdef WORN
  stain = patternAt(3.1).a;
  float dusty = wearAndDust[1] * smoothstep(-0.3, 0.9, normalize(vPartNormal).y) * smoothstep(0.25, 0.75, stain);
  diffuseColor.rgb = mix(diffuseColor.rgb * (1.0 + (stain - 0.5) * 1.6 * wearAndDust[0]), ${DUST}, dusty);
#endif
#ifdef PAINTED
  vec4 painted = texture2D(paint, vPaint);
  diffuseColor.rgb = mix(diffuseColor.rgb, painted.rgb, painted.a);
#endif`],
  ['#include <roughnessmap_fragment>', /* glsl */ `
#ifdef WORN
  roughnessFactor = clamp(roughnessFactor + (stain - 0.5) * 0.7 * wearAndDust[0] + dusty * 0.5, 0.05, 1.0);
#endif`],
  ['#include <metalnessmap_fragment>', /* glsl */ `
#ifdef WORN
  metalnessFactor *= 1.0 - dusty;
#endif
#ifdef PAINTED
  // The photo already shows how the metal looks.
  metalnessFactor = mix(metalnessFactor, min(metalnessFactor, ${LOOKS_LIKE}), painted.a);
#endif`],
  ['#include <normal_fragment_maps>', /* glsl */ `
#ifdef RELIEF
  {
    float height = dot(patternAt(reliefSize[0]), reliefKind) * reliefSize[1];
    vec3 alongX = dFdx(vViewPosition), alongY = dFdy(vViewPosition);
    vec3 r1 = cross(alongY, normal), r2 = cross(normal, alongX);
    float area = dot(alongX, r1);
    vec3 slope = sign(area) * (dFdx(height) * r1 + dFdy(height) * r2);
    normal = normalize(abs(area) * normal + slope);
  }
#endif`],
  ['#include <aomap_fragment>', /* glsl */ `
{
  vec3 mirrored = transformDirectionByInverseViewMatrix(reflect(-geometryViewDir, geometryNormal), viewMatrix);
  vec3 facet = normalize(cross(dFdx(vPlace), dFdy(vPlace)));
  vec2 dome = domeLight(vPlace, facet, transformNormalByInverseViewMatrix(geometryNormal, viewMatrix), mirrored, material.roughness);
  float lamp = viewerLamp * saturate(dot(geometryNormal, geometryViewDir));
  reflectedLight.indirectDiffuse = material.diffuseContribution * (dome.x + lamp);
  float gleam = 1.0;
  #ifndef USE_CLEARCOAT
    // Dull metal has no colour but what it mirrors. In a dark studio it would look like soot.
    gleam += 1.1 * material.metalness * smoothstep(0.15, 0.4, material.roughness);
  #endif
  reflectedLight.indirectSpecular = reflectedLight.indirectSpecular * dome.y * gleam + material.specularColorBlended * lamp * 0.5;
  #ifdef USE_CLEARCOAT
    clearcoatSpecularIndirect *= dome.y;
  #endif
  #ifdef CLEAR
    // What glass mirrors is as bright as on anything else.
    reflectedLight.indirectSpecular /= max(diffuseColor.a, 0.05);
  #endif
}`],
];
