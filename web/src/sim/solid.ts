// A stiff body that moves freely in space, and how two of them push each other. Metres, kilograms, seconds and newtons in
// the axes of the world.
//
// Nothing here can make energy. A push only ever takes away speed that two bodies have towards or along each other, as
// far as what lies between them can bear, and springs give back less than they took.

export class Solid {
  /** Its centre of gravity, and how fast that goes. */
  x = 0;
  y = 0;
  z = 0;
  vx = 0;
  vy = 0;
  vz = 0;
  /** Radians a second about the axes of the world. */
  wx = 0;
  wy = 0;
  wz = 0;
  /** How it is turned, as a quaternion and as where its own axes x, y and z point. */
  real = 1;
  i = 0;
  j = 0;
  k = 0;
  xx = 1;
  xy = 0;
  xz = 0;
  yx = 0;
  yy = 1;
  yz = 0;
  zx = 0;
  zy = 0;
  zz = 1;
  /** How easily it is moved: one over its mass, and how much more easily along its own y. What stands fast has 0. */
  ease = 0;
  easeUp = 0;
  /** One over its moments of inertia about its own axes. */
  spinX = 0;
  spinY = 0;
  spinZ = 0;

  axes() {
    const { real, i, j, k } = this;
    this.xx = 1 - 2 * (j * j + k * k);
    this.xy = 2 * (i * j + real * k);
    this.xz = 2 * (i * k - real * j);
    this.yx = 2 * (i * j - real * k);
    this.yy = 1 - 2 * (i * i + k * k);
    this.yz = 2 * (j * k + real * i);
    this.zx = 2 * (i * k + real * j);
    this.zy = 2 * (j * k - real * i);
    this.zz = 1 - 2 * (i * i + j * j);
  }

  /** Goes on as fast as it is. */
  move(dt: number) {
    this.x += dt * this.vx;
    this.y += dt * this.vy;
    this.z += dt * this.vz;
    this.turn(this.wx * dt, this.wy * dt, this.wz * dt);
  }

  /** Turns by a small angle about the axes of the world. */
  turn(ax: number, ay: number, az: number) {
    const { real, i, j, k } = this;
    const x = ax / 2,
      y = ay / 2,
      z = az / 2;
    const r = real - x * i - y * j - z * k;
    const a = i + x * real + y * k - z * j;
    const b = j + y * real + z * i - x * k;
    const c = k + z * real + x * j - y * i;
    const scale = 1 / Math.sqrt(r * r + a * a + b * b + c * c);
    this.real = r * scale;
    this.i = a * scale;
    this.j = b * scale;
    this.k = c * scale;
    this.axes();
  }

  /** Joules of its movement. */
  get energy(): number {
    const { vx, vy, vz, wx, wy, wz } = this;
    const up = vx * this.yx + vy * this.yy + vz * this.yz;
    const mass = this.ease ? 1 / this.ease : 0;
    const sprung = this.ease ? 1 / (this.ease + this.easeUp) : 0;
    const about = (x: number, y: number, z: number, ease: number) => (ease ? (wx * x + wy * y + wz * z) ** 2 / ease : 0);
    return (
      (mass * (vx * vx + vy * vy + vz * vz - up * up) +
        sprung * up * up +
        about(this.xx, this.xy, this.xz, this.spinX) +
        about(this.yx, this.yy, this.yz, this.spinY) +
        about(this.zx, this.zy, this.zz, this.spinZ)) /
      2
    );
  }
}

/** One direction in which one body pushes another away or holds it, at a place or as a turn. Without the other it pushes off the world. */
export class Push {
  one!: Solid;
  other: Solid | null = null;
  /** Newton seconds of it in this step, and between which it has to stay. */
  sum = 0;
  least = 0;
  most = Infinity;
  /** How fast the two shall part, in m/s or radians a second, and how much that may give way for each newton second. */
  aim = 0;
  soft = 0;
  private nx = 0;
  private ny = 0;
  private nz = 0;
  // Its lever on each
  private ax = 0;
  private ay = 0;
  private az = 0;
  private bx = 0;
  private by = 0;
  private bz = 0;
  // What one newton second changes in the speed and the spin of each
  private vx = 0;
  private vy = 0;
  private vz = 0;
  private wx = 0;
  private wy = 0;
  private wz = 0;
  private ux = 0;
  private uy = 0;
  private uz = 0;
  private tx = 0;
  private ty = 0;
  private tz = 0;
  private give = 1;

  /** Pushes `one` along n and `other` the other way, both at a place in the world. */
  at(one: Solid, other: Solid | null, px: number, py: number, pz: number, nx: number, ny: number, nz: number) {
    this.nx = nx;
    this.ny = ny;
    this.nz = nz;
    let rx = px - one.x,
      ry = py - one.y,
      rz = pz - one.z;
    this.ax = ry * nz - rz * ny;
    this.ay = rz * nx - rx * nz;
    this.az = rx * ny - ry * nx;
    if (other) {
      rx = px - other.x;
      ry = py - other.y;
      rz = pz - other.z;
      this.bx = ry * nz - rz * ny;
      this.by = rz * nx - rx * nz;
      this.bz = rx * ny - ry * nx;
    }
    this.ready(one, other);
  }

  /** Turns `one` about an axis, and `other` the other way. */
  about(one: Solid, other: Solid | null, x: number, y: number, z: number) {
    this.nx = this.ny = this.nz = 0;
    this.ax = this.bx = x;
    this.ay = this.by = y;
    this.az = this.bz = z;
    this.ready(one, other);
  }

  private ready(one: Solid, other: Solid | null) {
    const { nx, ny, nz, ax, ay, az, bx, by, bz } = this;
    this.one = one;
    this.other = other;
    this.sum = this.aim = this.soft = this.least = 0;
    this.most = Infinity;
    let up = one.easeUp * (nx * one.yx + ny * one.yy + nz * one.yz);
    this.vx = one.ease * nx + up * one.yx;
    this.vy = one.ease * ny + up * one.yy;
    this.vz = one.ease * nz + up * one.yz;
    let x = one.spinX * (ax * one.xx + ay * one.xy + az * one.xz);
    let y = one.spinY * (ax * one.yx + ay * one.yy + az * one.yz);
    let z = one.spinZ * (ax * one.zx + ay * one.zy + az * one.zz);
    this.wx = x * one.xx + y * one.yx + z * one.zx;
    this.wy = x * one.xy + y * one.yy + z * one.zy;
    this.wz = x * one.xz + y * one.yz + z * one.zz;
    let give = nx * this.vx + ny * this.vy + nz * this.vz + ax * this.wx + ay * this.wy + az * this.wz;
    if (other) {
      up = other.easeUp * (nx * other.yx + ny * other.yy + nz * other.yz);
      this.ux = other.ease * nx + up * other.yx;
      this.uy = other.ease * ny + up * other.yy;
      this.uz = other.ease * nz + up * other.yz;
      x = other.spinX * (bx * other.xx + by * other.xy + bz * other.xz);
      y = other.spinY * (bx * other.yx + by * other.yy + bz * other.yz);
      z = other.spinZ * (bx * other.zx + by * other.zy + bz * other.zz);
      this.tx = x * other.xx + y * other.yx + z * other.zx;
      this.ty = x * other.xy + y * other.yy + z * other.zy;
      this.tz = x * other.xz + y * other.yz + z * other.zz;
      give += nx * this.ux + ny * this.uy + nz * this.uz + bx * this.tx + by * this.ty + bz * this.tz;
    }
    this.give = give;
  }

  /** How fast the two part there. */
  get speed(): number {
    const { one, other } = this;
    const own =
      this.nx * one.vx + this.ny * one.vy + this.nz * one.vz + this.ax * one.wx + this.ay * one.wy + this.az * one.wz;
    return other
      ? own - this.nx * other.vx - this.ny * other.vy - this.nz * other.vz - this.bx * other.wx - this.by * other.wy - this.bz * other.wz
      : own;
  }

  /** Comes one step closer to what is wanted. */
  solve() {
    const give = this.give + this.soft;
    if (give < 1e-12) return;
    const wanted = this.sum + (this.aim - this.soft * this.sum - this.speed) / give;
    this.add((wanted < this.least ? this.least : wanted > this.most ? this.most : wanted) - this.sum);
  }

  add(push: number) {
    if (!push) return;
    const { one, other } = this;
    this.sum += push;
    one.vx += push * this.vx;
    one.vy += push * this.vy;
    one.vz += push * this.vz;
    one.wx += push * this.wx;
    one.wy += push * this.wy;
    one.wz += push * this.wz;
    if (!other) return;
    other.vx -= push * this.ux;
    other.vy -= push * this.uy;
    other.vz -= push * this.uz;
    other.wx -= push * this.tx;
    other.wy -= push * this.ty;
    other.wz -= push * this.tz;
  }
}

/** Two bodies that touch: they push each other apart, and rub. */
export class Contact {
  readonly normal = new Push();
  private readonly along = new Push();
  private readonly across = new Push();
  /** Away from the other body. */
  nx = 0;
  ny = 1;
  nz = 0;
  x = 0;
  y = 0;
  z = 0;
  grip = 0;
  /** Metres that the one is inside the other. Negative while they only come close. */
  depth = 0;
  private stiffness = 1;

  /** They touch at a place, where the first is pushed along n. `bear` has to follow. */
  set(one: Solid, other: Solid | null, x: number, y: number, z: number, nx: number, ny: number, nz: number, depth: number, grip: number) {
    const { normal } = this;
    this.x = x;
    this.y = y;
    this.z = z;
    this.nx = nx;
    this.ny = ny;
    this.nz = nz;
    this.depth = depth;
    this.grip = grip;
    normal.at(one, other, x, y, z, nx, ny, nz);
    // The first of the two ways to rub is the one in which it slides.
    const rx = x - one.x,
      ry = y - one.y,
      rz = z - one.z;
    let sx = one.vx + one.wy * rz - one.wz * ry,
      sy = one.vy + one.wz * rx - one.wx * rz,
      sz = one.vz + one.wx * ry - one.wy * rx;
    if (other) {
      const qx = x - other.x,
        qy = y - other.y,
        qz = z - other.z;
      sx -= other.vx + other.wy * qz - other.wz * qy;
      sy -= other.vy + other.wz * qx - other.wx * qz;
      sz -= other.vz + other.wx * qy - other.wy * qx;
    }
    const into = sx * nx + sy * ny + sz * nz;
    sx -= into * nx;
    sy -= into * ny;
    sz -= into * nz;
    let slip = Math.sqrt(sx * sx + sy * sy + sz * sz);
    if (slip < 1e-4) {
      // Any way will do
      [sx, sy, sz] = Math.abs(nx) < 0.7 ? [0, nz, -ny] : [-nz, 0, nx];
      slip = Math.sqrt(sx * sx + sy * sy + sz * sz);
    }
    sx /= slip;
    sy /= slip;
    sz /= slip;
    this.along.at(one, other, x, y, z, sx, sy, sz);
    this.across.at(one, other, x, y, z, ny * sz - nz * sy, nz * sx - nx * sz, nx * sy - ny * sx);
  }

  /**
   * They press on each other as a spring of so many newtons a metre does, damped by so many newton seconds a metre, and
   * with so many newtons at most.
   */
  bear(dt: number, stiffness: number, damping: number, most: number) {
    const { normal, depth } = this;
    this.stiffness = stiffness;
    const firm = dt * stiffness + (depth > 0 ? damping : 0);
    normal.soft = 1 / (dt * firm);
    // Only so much of the depth is a spring that pushes back. What is beyond that has given way.
    normal.aim = (Math.min(depth, most / stiffness) * stiffness) / firm;
    normal.most = most * dt;
  }

  solve() {
    const { normal, along, across } = this;
    normal.solve();
    const most = this.grip * normal.sum;
    along.most = across.most = most;
    along.least = across.least = -most;
    along.solve();
    across.solve();
  }

  /** Newtons with which they pressed on each other. */
  force(dt: number): number {
    return this.normal.sum / dt;
  }

  /** Metres that something has given way for good in this step, beyond what springs back. */
  flow(dt: number): number {
    const { normal } = this;
    return Math.max(0, this.depth - normal.speed * dt - normal.most / (dt * this.stiffness));
  }

  /** Newton seconds with which they rubbed, and how fast. */
  get rub(): number {
    return Math.hypot(this.along.sum, this.across.sum);
  }

  get slip(): number {
    return Math.hypot(this.along.speed, this.across.speed);
  }
}
