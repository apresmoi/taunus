import { notices } from './land/notices';
import { Surface } from './surfaces';
export { countryside } from '../../sim/scenery';
import { canvas } from './tile';
import { BufferGeometry, Float32BufferAttribute, Vector3 } from 'three';

export function foliage(phone: boolean, sprays: ImageBitmap) {
  const size = phone ? 192 : 384;
  const brush = canvas(size * 4, size * 4);
  brush.drawImage(sprays, 0, 0);
  brush.scale(size / 384, size / 384);
  const names = ['SALDUNGARAY', 'R P   72', 'LA ELVIRA', 'SAN PEDRO', 'EL CARMEN', 'EL SAUCE', 'VADO', 'PASO A NIVEL'];
  for (let i = 0; i < names.length; i++) {
    brush.save();
    brush.translate(384, 768 + i * 48);
    brush.fillStyle = i >= 6 ? '#f0af31' : i < 2 ? '#154932' : '#5a3524';
    brush.fillRect(0, 0, 384, 48);
    brush.fillStyle = brush.strokeStyle = i >= 6 ? '#27241c' : '#fbf2db';
    brush.strokeRect(5, 3, 374, 42);
    brush.textAlign = 'center';
    brush.font = 'bold 36px sans-serif';
    brush.fillText(names[i], 192, 37, 351);
    brush.restore();
  }
  for (let card = 11; card < 16; card++) {
    brush.save();
    brush.translate((card % 4) * 384, Math.floor(card / 4) * 384);
    brush.fillStyle = ['#18543c', '#f1b52f', '#e3dbbd', '#884332', '#f1e6cb', '#296254', '#d4b981'][card - 9];
    brush.fillRect(0, 0, 384, 384);
    brush.strokeStyle = brush.fillStyle =
      card === 10 || card === 11 || card === 13 || card === 15 ? '#262a28' : '#f7eed7';
    brush.lineWidth = 9;
    brush.strokeRect(12, 12, 360, 360);
    brush.textAlign = 'center';
    brush.font = 'bold 86px sans-serif';
    brush.fillText(['km', '↰', 'SERVICIO', 'KIOSCO', 'ALMACÉN', 'EL SOL', 'TALLER'][card - 9], 192, 160, 340);
    brush.fillText(['147', 'CURVA', 'ESTACIÓN', 'HELADOS', 'DE CAMPO', 'CAFÉ', 'MECÁNICO'][card - 9], 192, 284, 330);
    brush.restore();
  }
  for (let i = 0; i < 7; i++) {
    brush.save();
    brush.translate(768 + i % 3 * 128, 768 + Math.floor(i / 3) * 128);
    if (i === 6) {
      brush.fillStyle = '#ecac2b';
      brush.fillRect(0, 0, 128, 128);
      brush.strokeStyle = brush.fillStyle = '#272924';
      brush.lineWidth = 4;
      brush.strokeRect(5, 5, 118, 118);
      brush.font = 'bold 86px sans-serif';
      brush.fillText('↰', 27, 92, 87);
      brush.restore();
      continue;
    }
    brush.scale(1, 2 / 3);
    brush.fillStyle = '#e3dfcf';
    brush.fillRect(0, 0, 128, 192);
    brush.fillStyle = '#28584b';
    brush.fillRect(0, 0, 128, 72);
    brush.fillStyle = '#eeeade';
    brush.textAlign = 'center';
    brush.font = 'bold 52px sans-serif';
    brush.fillText('RP72', 64, 56, 112);
    brush.fillStyle = '#26261d';
    brush.font = 'bold 72px sans-serif';
    brush.fillText(String(147 + i), 64, 154, 115);
    brush.restore();
  }
  notices(brush);
  return brush.canvas;
}
const heights = [12, 11, 10, 17, 20, 24, 16, 28, 19, 22, 12, 21, 25, 18];
const woods = [2, 3, 3, 3, 0, 1, 0, 1, 3, 3, 1, 0, 1, 0];

// Blender writes paths in metres with Z up. The instance transform expects a ten metre tree.
export function crown(data: DataView, limits: DataView, variety: number, coarse: boolean, phone: boolean) {
  const positions: number[] = [], colors: number[] = [], details: number[] = [], coordinates: number[] = [], indices: number[] = [];
  const unit = 10 / heights[variety];
  const wood = woods[variety];
  const repeat = [1.82, 1.81, 1.5, 1][wood];
  let cursor = 0;
  function read() {
    cursor += 2;
    return data.getInt16(cursor - 2, true) / 1000;
  }
  function point() {
    const x = read(), y = read();
    return new Vector3(x, read(), -y);
  }
  function join(index: number, stride: number) {
    const next = index + stride;
    indices.push(index, index + 1, next, next, index + 1, next + 1);
  }
  const axis = new Vector3(), side = new Vector3(), normal = new Vector3(), outward = new Vector3();
  for (;;) {
    const count = data.getUint8(cursor++);
    if (!count) break;
    const radius = data.getInt16(cursor + 6, true) / 1000;
    const trunk = count > 10;
    if (radius < (coarse ? .035 : phone ? .018 : .008)) {
      cursor += count * 9;
      continue;
    }
    const sides = trunk ? (coarse ? 9 : 20) : coarse || phone ? 3 : radius > .065 ? 8 : 4;
    const path = Array.from({ length: count }, () => ({ centre: point(), width: read(), light: data.getUint8(cursor++) / 255 }));
    side.set(1, 0, 0);
    let distance = 0;
    const wraps = Math.max(1, Math.round(2 * Math.PI * path[1].width / repeat));
    for (let i = 0; i < count; i++) {
      const { centre, width, light } = path[i];
      if (i) distance += centre.distanceTo(path[i - 1].centre);
      if (!trunk && (coarse || radius < .02) && i && i < count - 1) continue;
      axis.subVectors(path[Math.min(i + 1, count - 1)].centre, path[Math.max(i - 1, 0)].centre).normalize();
      normal.crossVectors(axis, side).normalize();
      side.crossVectors(normal, axis);
      for (let j = 0; j <= sides; j++) {
        const angle = j * 2 * Math.PI / sides;
        outward.copy(side).multiplyScalar(Math.cos(angle)).addScaledVector(normal, Math.sin(angle));
        const flute = trunk ? 1 + .11 * Math.cos(5 * angle + variety) * Math.exp(-Math.max(0, centre.y) * .86) : 1;
        const reach = width * flute;
        if (i && j < sides) join(positions.length / 3 - sides - 1, sides + 1);
        positions.push((centre.x + reach * outward.x) * unit, (centre.y + reach * outward.y) * unit, (centre.z + reach * outward.z) * unit);
        // Normal length carries the baked light without an extra vertex attribute.
        const exposure = .48 + .52 * light;
        colors.push(exposure * outward.x, exposure * outward.y, exposure * outward.z);
        details.push(wood, centre.y * unit, Surface.GUM);
        coordinates.push(j * wraps / sides, distance * unit / repeat);
      }
    }
  }

  const gum = wood < 2;
  const stride = coarse ? (gum ? (phone ? 5 : 2) : phone ? 8 : 6) : phone ? 2 : 1;
  const segments = coarse || phone ? 1 : 2;
  for (let i = 0; cursor < data.byteLength; i++) {
    const centre = point();
    const angle = read(), size = read() * (coarse ? (gum ? (phone ? 1.93 : 1.54) : phone ? 2.37 : 2.18) : phone ? 1.36 : 1);
    const template = read(), light = read();
    if (i % stride) continue;
    const spray = coarse ? 24 + template % 8 : template;
    const card = 1 + Math.floor(spray / 4);
    const u = 2 * (card % 4) + spray % 2, v = 2 * Math.floor(card / 4) + Math.floor(spray / 2) % 2;
    // Crop the geometry as well as the UVs to avoid shading empty sky dozens of times.
    const left = limits.getUint8(spray * 4) / 192;
    const top = limits.getUint8(spray * 4 + 1) / 192;
    const right = limits.getUint8(spray * 4 + 2) / 192;
    const bottom = limits.getUint8(spray * 4 + 3) / 192;
    for (let j = 0; j <= segments; j++) {
      const across = j === 0 ? left : j === segments ? right : .5;
      if (j) join(positions.length / 3 - 2, 2);
      for (let i = 0; i < 2; i++) {
        const row = i ? bottom : top;
        const x = (across - .5) * size;
        const depth = size * (.115 * (Math.sin(across * Math.PI) - 1) + (row - .2) * .37 * Math.sin(angle * 7));
        positions.push((centre.x + x * Math.cos(angle) - depth * Math.sin(angle)) * unit,
          (centre.y + (.5 - row) * size) * unit, (-x * Math.sin(angle) - depth * Math.cos(angle) + centre.z) * unit);
        const sun = light * light;
        colors.push(.32 + 1.39 * sun, .42 + 1.29 * sun, .51 + .69 * sun);
        details.push(row - .2, light, Surface.LEAF);
        coordinates.push((u + across) / 8, (v + row) / 8);
      }
    }
  }
  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new Float32BufferAttribute(positions, 3));
  geometry.setAttribute('tint', new Float32BufferAttribute(colors, 3));
  geometry.setAttribute('detail', new Float32BufferAttribute(details, 3));
  geometry.setAttribute('uv', new Float32BufferAttribute(coordinates, 2));
  geometry.setIndex(indices);
  return geometry;
}
