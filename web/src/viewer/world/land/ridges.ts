import { BufferAttribute, BufferGeometry, DoubleSide, Mesh, ShaderMaterial, Texture } from 'three';
import { fetchFile } from '../../../data/files';
import { FILES } from '../../../lang';
import { fields } from '../fields';
import { common, type lighting } from '../light';
import { unpackRidges } from './horizon';

// From the village the detail on the far side of the valley is mostly below
// the roof line. Keep the original survey close to town and merge distant
// vertices in plan, preserving the highest point in each cell for the skyline.
function beyondTown(vertices: Float32Array, faces: Uint32Array) {
  const representative = new Uint32Array(vertices.length / 3);
  const summit = new Uint32Array(representative.length);
  const cells = new Map<number, number>();
  for (let i = 0; i < representative.length; i++) {
    const x = vertices[i * 3], z = vertices[i * 3 + 2];
    const distance = Math.max(Math.abs(x + 1300) - 790, Math.abs(z + 2880) - 330);
    if (distance < 370) {
      representative[i] = summit[i] = i;
      continue;
    }
    const step = distance < 1550 ? 60 : distance < 3800 ? 120 : 240;
    const key = step * 1000000 + Math.floor(x / step) * 1000 + Math.floor(z / step);
    const first = cells.get(key);
    if (first === undefined) {
      cells.set(key, i);
      representative[i] = summit[i] = i;
    } else {
      const high = summit[first];
      if (vertices[3 * i + 1] > vertices[3 * high + 1]) summit[first] = i;
      representative[i] = first;
    }
  }
  for (let i = 0; i < representative.length; i++) representative[i] = summit[representative[i]];
  const coarse = [];
  for (let i = 0; i < faces.length; i += 3) {
    const a = representative[faces[i]], b = representative[faces[i + 1]], c = representative[faces[i + 2]];
    if (a !== b && b !== c && a !== c) coarse.push(a, b, c);
  }
  return coarse;
}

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
  const { vertices, faces } = unpackRidges(data);
  const terrain = new BufferGeometry();
  terrain.setAttribute('position', new BufferAttribute(vertices, 3));
  const coarse = beyondTown(vertices, faces);
  const indices = new Uint32Array(faces.length + coarse.length);
  indices.set(faces);
  indices.set(coarse, faces.length);
  terrain.setIndex(new BufferAttribute(indices, 1));
  terrain.setDrawRange(0, faces.length);
  const texture = new Texture(image);
  texture.needsUpdate = true;
  return {
    town(inside: boolean) {
      terrain.setDrawRange(inside ? faces.length : 0, inside ? coarse.length : faces.length);
    },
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
            vec3 soil = fieldAt(place.xz, d, dFdx(place.xz), dFdy(place.xz));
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
