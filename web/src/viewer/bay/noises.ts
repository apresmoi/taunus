// The noises that were located from the recordings, drawn as heat on the engine.

import { BufferAttribute, type BufferGeometry, Color, Mesh, ShaderMaterial } from 'three';

/** A microphone where it was while it recorded, or the source of a noise, on the scan. */
export interface NamedSpot {
  name: string;
  position: [number, number, number];
}

/** An entry of noise.json, as far as it is shown here. */
export interface Noise {
  id: string;
  name: string;
  description: string;
  candidates: string[];
  wouldConfirm: string;
  /** What speaks for the place and the candidates, a sentence or two each. */
  evidence?: string[];
  heat: string;
  audio: string;
  /** The day of the recording, such as 2026-12-26. */
  recorded?: string;
  /** The microphones in the recording that is played. Missing for the first ones, which all had the same. */
  microphones?: NamedSpot[];
  /** Where it most likely comes from, also when other parts hide the spot. Missing if that is too vague. */
  source?: NamedSpot;
  /** Where it comes from, in words if several places of the microphones told. Missing for noises that could not be located. */
  position: { words?: string; leftRight?: { cmFromMiddle: number; uncertaintyCm: number } } | null;
}

export class Noises {
  /** Add this to the scene. */
  readonly map: Mesh<BufferGeometry, ShaderMaterial>;

  private readonly heats = new Map<string, Promise<Uint8Array>>();
  private chosen: Noise | null = null;

  private constructor(
    readonly list: Noise[],
    private readonly folder: string,
    geometry: BufferGeometry,
    private readonly signal: AbortSignal,
  ) {
    const heat = new BufferAttribute(new Uint8Array(geometry.getAttribute('position').count), 1, true);
    const own = geometry.clone().setAttribute('heat', heat);
    this.map = new Mesh(
      own,
      new ShaderMaterial({
        uniforms: { cool: { value: new Color(0xffc83d) }, hot: { value: new Color(0xff2a12) } },
        vertexShader: `
          attribute float heat;
          varying float vHeat;
          void main() {
            vHeat = heat;
            gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
          }`,
        // The files hold how well each spot explains the noise. A vague position is pale all over.
        fragmentShader: `
          uniform vec3 cool;
          uniform vec3 hot;
          varying float vHeat;
          void main() {
            float strength = smoothstep(0.08, 0.75, vHeat);
            gl_FragColor = vec4(mix(cool, hot, strength), 0.85 * smoothstep(0.05, 0.6, vHeat));
            #include <colorspace_fragment>
          }`,
        transparent: true,
        depthWrite: false,
        polygonOffset: true,
        polygonOffsetFactor: -1,
        polygonOffsetUnits: -1,
      }),
    );
    this.map.visible = false;
  }

  static async load(folder: string, geometry: BufferGeometry, signal: AbortSignal): Promise<Noises> {
    const response = await fetch(`${folder}noise.json`, { signal });
    if (!response.ok) throw new Error(`${folder}noise.json: ${response.status}`);
    const { noises }: { noises: Noise[] } = await response.json();
    signal.throwIfAborted();
    return new Noises(noises, folder, geometry, signal);
  }

  dispose() {
    this.heats.clear();
    this.map.geometry.dispose();
    this.map.material.dispose();
    this.map.removeFromParent();
  }

  audioOf(noise: Noise): string {
    return this.folder + noise.audio;
  }

  get showing(): Noise | null {
    return this.chosen;
  }

  hide() {
    this.map.visible = false;
  }

  /** Shows where a noise comes from, or hides the map. */
  async show(noise: Noise | null) {
    this.chosen = noise;
    if (!noise) {
      this.hide();
      return;
    }
    const file = this.folder + noise.heat;
    if (!this.heats.has(file)) {
      const loading = fetch(file, { signal: this.signal }).then(async (response) => {
        if (!response.ok) throw new Error(`${file}: ${response.status}`);
        return new Uint8Array(await response.arrayBuffer());
      });
      this.heats.set(file, loading);
      void loading.catch(() => this.heats.delete(file));
    }
    const values = await this.heats.get(file)!;
    if (this.signal.aborted || this.chosen !== noise) return;
    const heat = this.map.geometry.getAttribute('heat') as BufferAttribute;
    heat.array.set(values);
    heat.needsUpdate = true;
    this.map.visible = true;
  }
}

/** Where a noise is, in words. */
export function placeInWords({ position }: Noise): string {
  if (position?.words) return position.words;
  const side = position?.leftRight;
  if (!side) return 'Too low a sound to locate.';
  const { cmFromMiddle, uncertaintyCm } = side;
  const range = `, give or take ${Math.round(uncertaintyCm)} cm`;
  const towards = cmFromMiddle < 0 ? 'the battery side' : 'the brake booster side';
  return `${Math.abs(cmFromMiddle)} cm from the middle, towards ${towards}${range}. How far front to back is not known yet.`;
}
