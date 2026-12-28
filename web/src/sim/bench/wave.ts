// The three recording benches use the same mono PCM header but different amplitude scales.
// Run node run.mjs src/sim/bench/record.ts <folder> to write a set at 24 bits.

export function wave(samples: number, rate: number, bytes: 2 | 3) {
  // The canonical WAVE layout has a 12-byte RIFF header, 24-byte format chunk and 8-byte data header.
  const file = Buffer.alloc(44 + samples * bytes);
  file.write('RIFF');
  file.writeUInt32LE(file.length - 8, 4);
  file.write('WAVEfmt ', 8);
  file.writeUInt32LE(16, 16);
  file.writeUInt16LE(1, 20);
  file.writeUInt16LE(1, 22);
  file.writeUInt32LE(rate, 24);
  file.writeUInt32LE(rate * bytes, 28);
  file.writeUInt16LE(bytes, 32);
  file.writeUInt16LE(bytes * 8, 34);
  file.write('data', 36);
  file.writeUInt32LE(samples * bytes, 40);
  return file;
}
