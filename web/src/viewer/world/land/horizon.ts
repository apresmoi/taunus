/** The points and corners of the land in the distance, as tools/land/terrain.py has packed them. */
export function unpackRidges(data: ArrayBuffer) {
  const count = new DataView(data).getUint32(0, true);
  const packed = new Uint8Array(data, 4);
  const vertices = new Float32Array(count * 3);
  const faces = new Uint32Array(packed.length / 2 - vertices.length);
  // The low bytes of a column stand before its high ones, and those of the points are changes from one to the next.
  const column = (start: number, rows: number) => (row: number) => packed[start + row] + 256 * packed[start + rows + row];
  for (const [index, axis, scale, from] of [[0, 0, 2, 10000], [1, 2, 2, 5000], [2, 1, 50, 80]]) {
    const change = column(2 * index * count, count);
    let value = 0;
    for (let i = 0; i < count; i++) {
      value = (value + change(i)) & 65535;
      vertices[3 * i + axis] = value / scale - from;
    }
  }
  const rows = faces.length / 3;
  const [step, second, third] = [0, 1, 2].map((index) => column(6 * count + 2 * index * rows, rows));
  let first = 0;
  for (let i = 0; i < rows; i++) {
    first += step(i);
    faces[3 * i] = first;
    faces[3 * i + 1] = first + second(i);
    faces[3 * i + 2] = first + third(i);
  }
  return { vertices, faces };
}
