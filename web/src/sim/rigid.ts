// World vectors are in metres, seconds and newtons. Columns of the rotation are left, up and forward.
export class Rigid {
  private real = 1;
  private i = 0;
  private j = 0;
  private k = 0;
  xx = 1;
  xy = 0;
  xz = 0;
  yx = 0;
  yy = 1;
  yz = 0;
  zx = 0;
  zy = 0;
  zz = 1;
  x = 0;
  y = 0;
  z = 0;
  yaw = 0;
  pitch = 0;
  roll = 0;
  yawRate = 0;
  pitchRate = 0;
  rollRate = 0;
  speed = 0;
  lateral = 0;
  vertical = 0;
  vx = 0;
  vz = 0;
  fx = 0;
  fy = 0;
  fz = 0;
  tx = 0;
  ty = 0;
  tz = 0;

  protected orient() {
    const halfYaw = this.yaw / 2,
      halfPitch = -this.pitch / 2,
      halfRoll = this.roll / 2;
    const cy = Math.cos(halfYaw),
      sy = Math.sin(halfYaw);
    const cx = Math.cos(halfPitch),
      sx = Math.sin(halfPitch);
    const cz = Math.cos(halfRoll),
      sz = Math.sin(halfRoll);
    this.real = cy * cx * cz + sy * sx * sz;
    this.i = cy * sx * cz + sy * cx * sz;
    this.j = sy * cx * cz - cy * sx * sz;
    this.k = cy * cx * sz - sy * sx * cz;
    this.axes();
  }

  private axes() {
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

  /** Kilograms, and moments of inertia in kg m² about the ways to the left, up and ahead. */
  protected weight = 1;
  protected pitchInertia = 1;
  protected yawInertia = 1;
  protected rollInertia = 1;

  protected weigh(mass: number, track: number, base: number) {
    // NHTSA SAE 1999-01-1336, figures 7–9. Estimated normalized radii squared for light cars.
    // Here X is pitch, Y yaw and Z roll. Remove the independently moving wheel masses from pitch and roll.
    this.weight = mass;
    this.pitchInertia = ((mass * 0.86 - 158) * base * base) / 4;
    this.yawInertia = (mass * 0.94 * base * base) / 4;
    this.rollInertia = (mass * 0.65 - 158) * track * track;
  }

  /** What the forces of a step do to its speed. */
  protected accelerate(dt: number) {
    const { weight, pitchInertia: pitch, yawInertia: yaw, rollInertia: roll } = this;
    const wx = -this.pitchRate,
      wy = this.yawRate,
      wz = this.rollRate;
    this.pitchRate -= (dt * (this.tx + (yaw - roll) * wy * wz)) / pitch;
    this.yawRate += (dt * (this.ty + (roll - pitch) * wz * wx)) / yaw;
    this.rollRate += (dt * (this.tz + (pitch - yaw) * wx * wy)) / roll;
    this.vx += (dt * this.fx) / weight;
    this.vz += (dt * this.fz) / weight;
    this.vertical += dt * (this.fy / weight - 9.81);
  }

  /** Goes on as fast as it is. */
  protected move(dt: number) {
    const x = (-this.pitchRate * dt) / 2,
      y = (this.yawRate * dt) / 2,
      z = (this.rollRate * dt) / 2;
    const { real, i, j, k } = this;
    const scale = 1 / Math.sqrt(1 + x * x + y * y + z * z);
    this.real = scale * (real - i * x - j * y - k * z);
    this.i = scale * (i + real * x + j * z - k * y);
    this.j = scale * (j + real * y + k * x - i * z);
    this.k = scale * (k + real * z + i * y - j * x);
    this.axes();
    // Follow the nearer of the two equivalent Euler triples through a vertical nose.
    const heading = Math.atan2(this.zx, this.zz);
    const inverted = Math.cos(heading - this.yaw) < 0;
    const flip = inverted ? Math.PI : 0;
    this.yaw = near(this.yaw, heading + flip);
    this.roll = near(this.roll, Math.atan2(this.xy, this.yy) + flip);
    const tilt = Math.asin(Math.max(-1, Math.min(1, this.zy)));
    this.pitch = near(this.pitch, inverted ? Math.PI - tilt : tilt);
    this.x += dt * this.vx;
    this.y += dt * this.vertical;
    this.z += dt * this.vz;
    const sine = Math.sin(this.yaw),
      cosine = Math.cos(this.yaw);
    this.speed = this.vx * sine + this.vz * cosine;
    this.lateral = this.vx * cosine - this.vz * sine;
  }
}
function near(previous: number, next: number) {
  return next + 2 * Math.PI * Math.round((previous - next) / (2 * Math.PI));
}
