export { countryside } from '../../sim/scenery';
import { canvas, Tile, type Point } from './tile';
import { randomSource } from './light';

export async function foliage(phone: boolean, pause: () => Promise<void>) {
  const random = randomSource(826);
  const size = phone ? 192 : 384;
  const brush = canvas(size * 4, size * 4);
  brush.scale(size / 384, size / 384);
  for (let card = 0; card < 16; card++) {
    brush.save();
    brush.translate((card % 4) * 384, Math.floor(card / 4) * 384);
    brush.beginPath();
    brush.rect(6, 6, 372, 372);
    brush.clip();
    if (!card) {
      for (let i = 0; i < 285; i++) {
        const x = 192 + (random() + random() - 1) * 145,
          y = 339 - 288 * random() ** 1.65;
        const lean = (random() - 0.5) * 76;
        brush.fillStyle = ['#9f8d44', '#ccad60', '#726d34', '#595829', '#d8bb72'][i % 5];
        brush.beginPath();
        brush.moveTo(x, 384);
        brush.quadraticCurveTo(x + lean * 0.24, y, x + lean, y);
        brush.quadraticCurveTo(x + lean * 0.24 + 1, y + 10, x + 1.8, 384);
        brush.fill();
        if (i % 11 === 0) {
          brush.fillStyle = '#e6d39c';
          brush.fillRect(x + lean, y, 1.7, 11);
        }
      }
    } else if (card < 9) {
      const plane = card <= 4;
      const needles = card === 8;
      // Estimated leaf dimensions relative to a two metre spray.
      for (let twig = 0; twig < 29; twig++) {
        const x = 192 + (random() + random() - 1) * 173;
        const y = 29 + random() * 225;
        brush.strokeStyle = '#534634';
        brush.lineWidth = 1.8;
        brush.beginPath();
        brush.moveTo(192, 266);
        brush.quadraticCurveTo(x, y - 42, x, y + 67);
        brush.stroke();
        for (let i = 0; i < (needles ? 46 : 21); i++) {
          const fraction = random();
          brush.save();
          brush.translate(x + (192 - x) * fraction ** 2, y + 67 - 218 * fraction + (417 - y) * fraction ** 2);
          brush.rotate((random() - 0.5) * (plane ? 5 : 1.8));
          const length = 15 + random() * (plane ? 16 : 58);
          brush.scale((random() < 0.5 ? -1 : 1) * (plane ? 0.74 : needles ? 0.033 : 0.129) * length, length);
          brush.fillStyle = (
            plane
              ? ['#26331a', '#485826', '#708132', '#9ba642', '#c2bb54']
              : ['#192c26', '#344631', '#506437', '#859059', '#b7ae6b']
          )[Math.floor(random() * 2.8 + (1 - y / 320) * 2)];
          brush.beginPath();
          brush.moveTo(0, 0);
          if (plane) {
            for (const [x, y] of [
              [-0.5, 0.12],
              [-0.33, 0.3],
              [-0.73, 0.51],
              [-0.24, 0.58],
              [0, 1],
              [0.24, 0.58],
              [0.71, 0.45],
              [0.3, 0.3],
              [0.46, 0.09],
            ])
              brush.lineTo(x, y);
          } else {
            brush.quadraticCurveTo(1.8, 0.27, 0, 1);
            brush.quadraticCurveTo(0.78, 0.39, 0, 0);
          }
          brush.fill();
          brush.restore();
        }
        if (twig % 6 === 0) await pause();
      }
    } else {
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
    }
    brush.restore();
    await pause();
  }
  return brush.canvas;
}
// Estimated shapes of mature street planes, eucalypts and she-oaks at ten metres high.
export function crown(tile: Tile, variety: number, coarse: boolean) {
  const random = randomSource(471 + variety);
  const plane = variety < 4,
    needles = variety >= 8;
  const spread = plane ? 4.6 : needles ? 2.1 : 3.2;
  function limb(from: Point, to: Point, radius: number, end: number) {
    const count = coarse ? 3 : radius > 0.12 ? 11 : 6;
    const angle = Math.atan2(to[1] - from[1], to[0] - from[0]);
    const slope = Math.atan2(Math.hypot(to[1] - from[1], to[0] - from[0]), to[2] - from[2]);
    const ring = (point: Point, width: number, index: number): Point => {
      const turn = (index * 2 * Math.PI) / count;
      if (radius > 0.18) return [point[0] + width * Math.cos(turn), point[1] + width * Math.sin(turn), point[2]];
      const x = Math.cos(turn) * width,
        z = Math.sin(turn) * width;
      return [
        point[0] + x * Math.cos(angle) * Math.cos(slope) - z * Math.sin(angle),
        point[1] + x * Math.sin(angle) * Math.cos(slope) + z * Math.cos(angle),
        point[2] - x * Math.sin(slope),
      ];
    };
    for (let i = 0; i < count; i++)
      tile.face(
        [ring(from, radius, i), ring(from, radius, i + 1), ring(to, end, i + 1), ring(to, end, i)],
        plane ? 0x86795d : needles ? 0x594533 : 0xb5a38b,
        0.74 + 0.19 * Math.sin(angle + (i * 6.28) / count),
        plane ? 5 : 6,
      );
  }
  let root: Point = [30, 0, 0];
  const rotation = random() * 6.28;
  if (!plane && !needles && !coarse)
    for (let i = 0; i < 12; i++) {
      const angle = i * 2.4;
      const peel = (height: number, offset: number): Point => [
        30 + Math.sin(angle + offset) * 0.32,
        Math.cos(angle + offset) * 0.32,
        height,
      ];
      tile.face(
        [peel(0.04, 0), peel(0.04, 0.21), peel(0.35 + random() * 0.69, 0.17), peel(0.73 + random() * 0.57, 0.05)],
        0x6a5240,
      );
    }
  for (let i = 0; i < 12; i++) {
    const tip: Point = [root[0] + (random() - 0.5) * 0.36, root[1] + (random() - 0.5) * 0.36, 1.38 + i * 0.73];
    limb(root, tip, 0.315 - i * 0.024, 0.291 - i * 0.024);
    root = tip;
    if (i === 0) continue;
    const angle = rotation + i * 2.4;
    const length = spread * (0.68 + random() * 0.49) * Math.sqrt(1 - i / 13);
    function fork(start: Point, direction: number, reach: number, rise: number, level: number) {
      const next: Point = [
        start[0] + reach * Math.cos(direction),
        start[1] + reach * Math.sin(direction),
        start[2] + rise,
      ];
      if (!coarse && !tile.phone) {
        const middle: Point = [
          (start[0] + next[0]) * 0.5 + 0.083 * Math.sin(direction * 7),
          (start[1] + next[1]) * 0.5 + 0.082 * Math.cos(direction * 5),
          (start[2] + next[2]) * 0.5 - 0.072,
        ];
        limb(start, middle, 0.012 * 2.13 ** level, 0.01 * 2.13 ** level);
        limb(middle, next, 0.01 * 2.13 ** level, 0.008 * 2.13 ** level);
      } else if (!coarse || level >= 2) limb(start, next, 0.012 * 2.13 ** level, 0.008 * 2.13 ** level);
      if (level) {
        for (const side of [-1, 1])
          fork(
            next,
            direction + side * (0.24 + random() * 0.84),
            reach * 0.78,
            rise * (0.08 + random() * 0.92),
            level - 1,
          );
      } else {
        for (let i = 0; i < 4; i++) {
          const width = (1.13 + random() * 0.98) * (plane ? 1.12 : 1);
          const offset = random() * 6.28;
          const x = next[0] + Math.cos(offset) * 0.56,
            z = next[1] + Math.sin(offset) * 0.56;
          const y = next[2] + random() * 1.4 - 0.7;
          if (coarse && i > (tile.phone ? 0 : 1)) continue;
          if (!coarse && !tile.phone) limb(next, [x, z, y], 0.01, 0.004);
          const size = width * (coarse ? (tile.phone ? 1.64 : 1.26) : 1);
          tile.card(
            x,
            z,
            y - size * 0.52,
            size,
            size,
            offset,
            plane ? 1 + (i % 4) : needles ? 8 : 5 + (i % 3),
            0.64 + 0.039 * y + 0.13 * Math.sin(offset),
          );
        }
      }
    }
    fork(root, angle, length * 0.49, (plane ? 1.55 : 1.19) * (1 - i / 14) + 0.18, 3);
  }
  const geometry = tile.geometry();
  geometry.translate(0, 0, -30);
  return geometry;
}
