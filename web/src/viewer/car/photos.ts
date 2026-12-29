// What the owner's photos show of the surfaces: a picture for each group of parts, all of them in one texture. They
// are packed so that the graphics card reads them as they are, see tools/texture.py.

import { type CompressedTextureMipmap, CompressedArrayTexture, DataArrayTexture, LinearFilter, LinearMipmapLinearFilter, RGBA_BPTC_Format, SRGBColorSpace, UnsignedByteType, type WebGLRenderer } from 'three';
import { download } from '../camera/download';

const SIZE = 4096; // pixels, the side of each
const BLOCK = 16; // bytes for four by four pixels

export class Photos {
  /** The pictures, and how many of them are there already. */
  readonly uniforms: { photos: { value: DataArrayTexture | CompressedArrayTexture }; photosShown: { value: number } };
  /** Called for each picture that has arrived. */
  readonly watchers = new Set<() => void>();
  /** How many cars on the page show them. */
  users = 0;
  private readonly lifetime = new AbortController();
  private loading: Promise<void> | null = null;

  /** `urls` has a picture for each group that has one. */
  constructor(private readonly renderer: WebGLRenderer, private readonly urls: string[]) {
    const none = new DataArrayTexture(new Uint8Array(4), 1, 1, 1);
    none.needsUpdate = true;
    this.uniforms = { photos: { value: none }, photosShown: { value: 0 } };
  }

  /** Loads them, unless that has been done. Without a graphics card that can read them the parts stay plain. */
  load(): Promise<void> {
    this.loading ??= this.fetchAll(this.lifetime.signal);
    this.loading.catch(() => (this.loading = null));
    return this.loading;
  }

  /** The graphics card has lost them. */
  forget() {
    this.uniforms.photosShown.value = 0;
    this.loading = null;
  }

  /** One after the other. */
  private async fetchAll(signal: AbortSignal) {
    const { renderer, uniforms, urls } = this;
    if (!urls.length || !renderer.extensions.get('EXT_texture_compression_bptc')) return;
    const sides = Array.from({ length: Math.log2(SIZE) + 1 }, (_, level) => SIZE >> level);
    const empty = sides.map((side) => ({ width: side, height: side, data: null }) as unknown as CompressedTextureMipmap);
    const texture = new CompressedArrayTexture(empty, SIZE, SIZE, urls.length, RGBA_BPTC_Format, UnsignedByteType);
    Object.assign(texture, { colorSpace: SRGBColorSpace, minFilter: LinearMipmapLinearFilter, magFilter: LinearFilter, anisotropy: 8 });
    // three.js only makes room for them. What it was handed itself it would keep in memory a second time.
    texture.source.dataReady = false;
    texture.needsUpdate = true;
    for (const [layer, url] of urls.entries()) {
      const packed = await download(url, signal, () => {});
      signal.throwIfAborted();
      renderer.initTexture(texture);
      const gl = renderer.getContext() as WebGL2RenderingContext;
      const { COMPRESSED_SRGB_ALPHA_BPTC_UNORM_EXT: format } = renderer.extensions.get('EXT_texture_compression_bptc') as EXT_texture_compression_bptc;
      renderer.state.bindTexture(gl.TEXTURE_2D_ARRAY, (renderer.properties.get(texture) as { __webglTexture: WebGLTexture }).__webglTexture);
      let from = 0;
      sides.forEach((side, level) => {
        const size = Math.ceil(side / 4) ** 2 * BLOCK;
        gl.compressedTexSubImage3D(gl.TEXTURE_2D_ARRAY, level, 0, 0, layer, side, side, 1, format, new Uint8Array(packed, from, size));
        from += size;
      });
      renderer.state.unbindTexture();
      uniforms.photos.value = texture;
      uniforms.photosShown.value = layer + 1;
      for (const tell of this.watchers) tell();
    }
  }

  dispose() {
    this.lifetime.abort();
    this.uniforms.photos.value.dispose();
  }
}
