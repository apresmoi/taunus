import { BufferAttribute, BufferGeometry, DoubleSide, Mesh, ShaderMaterial, Texture } from 'three';
import { fetchFile } from '../../../data/files';
import { FILES } from '../../../lang';
import { fields } from '../fields';
import { common, type lighting } from '../light';

export async function reliefMap(phone: boolean, signal: AbortSignal) {
  async function read(name: string, extension: string) {
    const url = FILES + 'world/land/' + name + (phone ? '-small' : '') + extension;
    const response = await fetchFile(url, { signal });
    if (!response.ok) throw new Error(url);
    return response;
  }
  const [data, image] = await Promise.all([
    read('ridges', '.bin').then(response => new Response(response.body!.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()),
    read('fields', '.webp').then(response => response.blob()).then(blob => createImageBitmap(blob)),
  ]);
  const count = new DataView(data).getUint32(0, true);
  const packed = new Uint16Array(data, 4);
  const vertices = new Float32Array(count * 3);
  const faces = new Uint32Array(packed.length - vertices.length);
  for (let i = 0; i < vertices.length; i += 3) {
    vertices[i] = packed[i] / 2 - 10000;
    vertices[i + 1] = packed[i + 2] / 50 - 80;
    vertices[i + 2] = packed[i + 1] / 2 - 5000;
  }
  let first = 0;
  for (let i = 0, j = vertices.length; i < faces.length; i += 3, j += 3) {
    first += packed[j];
    faces[i] = first;
    faces[i + 1] = first + packed[j + 1];
    faces[i + 2] = first + packed[j + 2];
  }
  const terrain = new BufferGeometry();
  terrain.setAttribute('position', new BufferAttribute(vertices, 3));
  terrain.setIndex(new BufferAttribute(faces, 1));
  const texture = new Texture(image);
  texture.needsUpdate = true;
  return {
    attach(light: ReturnType<typeof lighting>) {
      light.uniforms.crops.value = texture;
      const material = new ShaderMaterial({
        uniforms: light.uniforms, side: DoubleSide,
        vertexShader: `
          varying vec3 place;
          void main(){
            place = position;
            vec4 p = modelViewMatrix * vec4(position, 1.);
            // Keep the angular extent of the distant peaks inside the mirrors' far plane.
            float d = length(p.xyz);
            if (d > 1100.) p.xyz *= (1100. + 1220. * (1. - exp((1100. - d) / 1220.))) / d;
            gl_Position = projectionMatrix * p;
          }`,
        fragmentShader: common + fields + `
          void main(){
            vec3 ray = normalize(place - eye);
            float d = distance(place, eye);
            vec3 normal = normalize(cross(dFdx(place), dFdy(place)));
            if (normal.y < 0.) normal = -normal;
            float light = .62 + .52 * max(0., dot(normal, sun));
            vec3 soil = fieldAt(place.xz, d);
            soil = mix(soil, vec3(.28,.27,.23) + .16 * noiseAt(place.xz * .045), smoothstep(.09, .36, 1. - normal.y));
            vec3 color = max(vec3(.025), soil * light * vec3(1.215,1.155,1.059) - .034);
            gl_FragColor = vec4(mix(color, air(ray), mistAt(d, ray)), 1.);
          }`,
      });
      const mesh = new Mesh(terrain, material);
      mesh.frustumCulled = false;
      mesh.renderOrder = 80;
      return mesh;
    },
    dispose() {
      image.close();
      texture.dispose();
      terrain.dispose();
    },
  };
}
