import { position, profile } from '../../sim/road';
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
export function tree(tile: Tile, station: number, left: number, village = false) {
  const random = tile.random;
  const height = village ? 6 + random() * 3 : 7 + random() * 11;
  const base = profile(station, left) - 0.1;
  const point = position(station, left);
  const variety = (village ? 0 : random() < 0.24 ? 8 : 4) + Math.floor(random() * 4);
  tile.trees.push({ x: point.x, y: base, z: point.z, height, variety, angle: random() * 6.28 });
  tile.shadow(station, left, height * 0.64, 0.35);
  for (let i = 0; i < 9; i++)
    tile.shadow(station + random() * 4 - 2, left + random() * 4 - 2, height * (0.55 + 0.4 * random()), 0.08, 3, 0.21);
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

export function countryside(tile: Tile, grass: Tile) {
  const random = tile.random;

  for (let i = 0; i < 100; i++) {
    const station = tile.begin + i;
    if ((station >= 4000 && station < 4300) || (station >= 3550 && station <= 3600)) continue;
    for (const side of [-1, 1]) {
      if ((i % 7 === 0 && station > 655 && station < 920 && side === 1) || random() < 0.033)
        tree(tile, station, side * (10 + random() * 7.9));
      {
        const random = randomSource(721 + station * 3 + side);
        if (!tile.phone && i % 4 === 1) {
          const x = station + random(),
            left = side * (5.32 + random() * 1.6);
          const base = profile(x, left);
          for (let stem = 0; stem < 4; stem++) {
            const tip: Point = [x + random() * 0.36, left + random() * 0.27, base + 0.42 + random() * 0.42];
            grass.beam([x, left, base - 0.03], tip, 0.009, 0x797937);
            for (let j = 0; j < 6; j++) {
              const end: Point = [tip[0] + Math.cos(j) * 0.053, tip[1] + Math.sin(j) * 0.053, tip[2] + 0.054];
              grass.beam(tip, end, 0.006, 0x8f8b43);
              grass.beam(end, [end[0], end[1], end[2] + 0.022], 0.038, i % 3 ? 0xd2b453 : 0x9c7192);
            }
          }
        }
        for (let j = 0; j < (tile.phone ? 3 : 9); j++) {
          const x = station + random(),
            left = side * (5.45 + random() ** 2 * 6.5);
          grass.card(
            x,
            left,
            profile(x, left) - 0.075,
            0.52 + random() * 0.48,
            0.26 + random() ** 2 * 0.48,
            random() * Math.PI,
            0,
            0.62 + random() * 0.35,
          );
        }
      }
    }
    if (station < 1850 && i === 0) {
      const grove = randomSource(191 * station + 71);
      const side = grove() > 0.5 ? 1 : -1;
      const offset = side * (74 + grove() * 205);
      for (let j = 0; j < 25; j++) {
        const point = position(station + j * 5, offset + grove() * 10);
        tile.trees.push({
          x: point.x,
          y: -0.18,
          z: point.z,
          height: 8 + grove() * 10,
          variety: 4 + Math.floor(grove() * 8),
          angle: grove() * 6.28,
        });
      }
    }
    if (station % 40 === 0) {
      const base = profile(station, -10);
      tile.box(station, -10, base, 0.24, 0.24, 9, 0x775840);
      tile.box(station, -10, base + 8.55, 0.15, 2.3, 0.15, 0x79583b);
      tile.shadow(station, -10, 9, 0.25);
      if (station === 3520 || station === 3960) continue;
      for (const left of [-11, -10, -9]) {
        tile.box(station, left, base + 8.7, 0.072, 0.072, 0.25, 0x526364);
        for (const rise of [8.77, 8.84, 8.91]) tile.box(station, left, base + rise, 0.156, 0.156, 0.038, 0xabbab1);
        const wire = (fraction: number): [number, number, number] => [
          station + 40 * fraction,
          left,
          8.94 + base + (profile(station + 40, -10) - base) * fraction - 4 * fraction * (1 - fraction),
        ];
        for (let j = 0; j < 8; j++) tile.beam(wire(j / 8), wire((j + 1) / 8), 0.033, 0x332e28);
      }
    }
    if (station >= 2030 && station < 3000) {
      if (i % 4 === 0) {
        const base = profile(station, -4.6);
        tile.box(station, -4.6, base, 0.13, 0.16, 0.81, 0x797c79);
        for (const rise of [0.49, 0.66])
          tile.beam(
            [station, -4.6, base + rise],
            [station + 4, -4.6, profile(station + 4, -4.6) + rise],
            0.178,
            rise > 0.5 ? 0xc7c7b8 : 0x878987,
          );
        for (const rise of [0.48, 0.66]) tile.box(station, -4.499, base + rise, 0.056, 0.035, 0.054, 0x60594e);
        tile.shadow(station, -4.6, 0.81, 0.15);
      }
      if (i % 2 === 0) {
        const height = 2 + 5 * (0.5 + 0.5 * Math.sin(station * 0.027));
        const base = profile(station, 9);
        // Fractured shelves with tapered ends and loose stone below the cut.
        for (let j = 0; j < 12; j++) {
          const loose = j > 5;
          const rock = loose ? 5.8 + random() * 1.8 : 8.6 + random() * 4;
          const size = loose ? 0.11 + random() * 0.53 : 1.55 + random() * 1.6;
          const x = station + random() * 2;
          const floor = loose ? profile(x, rock) - size * 0.22 : base - 1;
          const top = loose ? floor + size * 0.71 : floor + height * (0.51 + random() * 0.6) + 0.97;
          let last: Point[] = [];
          const tone = 0.64 + random() * 0.39;
          for (let layer = 0; layer <= (loose ? 1 : 3); layer++) {
            const fraction = layer / (loose ? 1 : 3);
            const ring: Point[] = [];
            for (let k = 0; k < 6; k++) {
              const angle = (k * Math.PI) / 3;
              const radius = size * (0.83 + 0.24 * random() - 0.44 * fraction ** 3);
              ring.push([
                x + Math.cos(angle) * radius,
                rock + Math.sin(angle) * radius * 0.66 + fraction * size * 0.62,
                floor + (top - floor) * fraction + size * (0.13 * Math.sin(angle) + 0.16 * random()),
              ]);
            }
            if (layer)
              for (let k = 0; k < 6; k++)
                tile.face(
                  [last[k], last[(k + 1) % 6], ring[(k + 1) % 6], ring[k]],
                  0x89776a,
                  tone * (0.74 + 0.23 * Math.sin(k + layer)),
                  4,
                );
            last = ring;
          }
          for (let k = 1; k < 5; k++) tile.face([last[0], last[k], last[k + 1], last[0]], 0xa6927a, tone, 4);
        }
      }
    }
  }
}
