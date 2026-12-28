import { BoxGeometry, CustomBlending, Group, Matrix4, Mesh, OneFactor, OneMinusSrcAlphaFactor, ShaderMaterial, Vector2, Vector3, Vector4 } from 'three';
import { FIRST, STATIONS, type Sight } from '../../sim/sight';
import { fragmentShader, turbulence, vertexShader } from './fire/volume';
import * as movements from './motion.mjs';
import type { Show } from './running';
import type { EngineMotion } from './works';

interface Options {
  motion: EngineMotion;
  cut: { value: Vector4 };
  bore: number;
  phone: boolean;
}

// The motion declaration only covers place and beltRunner.
const { crank } = movements as typeof movements & { crank: (sizes: unknown, cylinder: number, angle: number) => { pin: number } };
type Sizes = { cylinder_z: Record<number, number> };

export class Gases implements Show {
  readonly group = new Group();
  private readonly draws: Mesh<BoxGeometry, ShaderMaterial>[] = [];
  private readonly updates: ((sight: Sight) => void)[] = [];
  private readonly texture;

  constructor({ motion, cut, bore, phone }: Options) {
    const { frame } = motion;
    const sizes = (motion as EngineMotion & { crank: Sizes }).crank;
    const radius = bore < 1 ? bore * 500 : bore / 2;
    this.texture = turbulence(phone);
    this.group.position.fromArray(frame.origin);
    this.group.quaternion.setFromRotationMatrix(new Matrix4().makeBasis(new Vector3(...frame.x), new Vector3(...frame.y), new Vector3(...frame.z)));
    this.group.scale.setScalar(.001);
    this.group.visible = false;
    for (let i = 0; i < 4; i++) {
      const flow = new Vector2();
      const charge = new Vector4(), valves = new Vector4(), fire = new Vector4();
      const inlet = new Vector4(), outlet = new Vector4(), runner = new Vector4(), primary = new Vector4();
      const crown = { value: 0 }, seconds = { value: 0 }, phase = { value: 0 }, tumble = { value: 0 };
      // Head, valve lean, plug gap and crown measured on engine.glb. Port centres from fitted/engine/exhausts.json.
      const uniforms = {
        eddies: { value: this.texture }, cut, radius: { value: radius }, crown, seconds, phase, tumble,
        bendIn: { value: new Vector2([-4, 0, 1, 6][i], [-18, -3, 0, 17][i]) },
        bendOut: { value: new Vector2([4, 1, 3, 5][i], [-10, 1, -1, -4][i]) },
        offset: { value: [-41, -28, -11, 17][i] },
        flow: { value: flow }, charge: { value: charge }, valves: { value: valves }, fire: { value: fire },
        inlet: { value: inlet }, outlet: { value: outlet }, runner: { value: runner }, primary: { value: primary },
      };
      for (const port of [false, true]) {
        const geometry = port ? new BoxGeometry(234, 56, 102).translate(0, 253, 0) : new BoxGeometry(radius * 2, 97, radius * 2).translate(0, 180.5, 0);
        const material = new ShaderMaterial({
          uniforms, vertexShader, fragmentShader, transparent: true, depthWrite: false,
          blending: CustomBlending, blendSrc: OneFactor, blendDst: OneMinusSrcAlphaFactor,
          defines: { PORT: port, PHONE: phone, STEPS: (port ? 9 : 12) / (phone ? 3 : 1) },
        });
        const mesh = new Mesh(geometry, material);
        mesh.position.z = sizes.cylinder_z[i + 1];
        this.draws.push(mesh);
        this.group.add(mesh);
      }
      const input = FIRST.runners + i * STATIONS.runners / 4;
      const output = FIRST.primaries + i * STATIONS.primaries / 4;
      this.updates.push((sight) => {
        const angle = sight.get('crank');
        crown.value = crank(sizes, i + 1, angle).pin + 40.4;
        seconds.value = sight.get('time');
        const temperature = sight.get('temperature', i);
        // Estimated optical density relative to air at 1 bar and 300 K. Saturate under compression.
        const density = Math.max(0, sight.get('pressure', i)) * .003 / Math.max(1, temperature);
        charge.set(.19 * Math.min(2.3, Math.sqrt(density)), temperature, sight.get('fuel', i), sight.get('burnt', i));
        valves.set(sight.get('inletLift', i) * 1000, sight.get('exhaustLift', i) * 1000, sight.get('inflow', i), sight.get('outflow', i));
        // Sight reports whether the arc conducts. Estimate its brightness from secondary voltage,
        // and the strength of the knock flash from the ringing pressure in pascals.
        fire.set(sight.get('flame', i) * 1000, sight.get('burned', i), sight.get('spark', i) * (.8 + Math.min(1, Math.abs(sight.get('secondaryVoltage')) / 12000)), Math.min(1, sight.get('knock', i) / 18000));
        inlet.set(sight.get('portFuel', i), sight.get('portBurnt', i), sight.get('portFlame', i), sight.get('portTemperature', i));
        outlet.set(sight.get('headerFuel', i), sight.get('gasBurnt', output), sight.get('headerFlame', i), sight.get('headerTemperature', i));
        runner.set(sight.get('gasFuel', input + 1), sight.get('gasBurnt', input + 1), sight.get('gasFlame', input + 1), sight.get('gasTemperature', input + 1));
        primary.set(sight.get('gasFuel', output + 1), sight.get('gasBurnt', output + 1), sight.get('gasFlame', output + 1), sight.get('gasTemperature', output + 1));
        // Estimate one turn of tumble per cycle, slowing down as the inlet shuts.
        const turn = (angle - motion.fires_at[i + 1]) * Math.PI / 360;
        tumble.value = turn + .68 * Math.sin(turn - 1.25 * Math.PI);
        // Cross-fade displacement over a bounded interval so a change of flow cannot drag the whole plume across the bore.
        flow.set(-1.6 * Math.tanh(valves.z * 28), -1.6 * Math.tanh(valves.w * 28));
        phase.value = i * .27 + seconds.value * 5 + 2 * turn / Math.PI;
      });
    }
  }

  follow(sight: Sight, _seconds?: number) {
    this.group.visible = true;
    for (const update of this.updates) update(sight);
  }

  dispose() {
    for (const mesh of this.draws) {
      mesh.geometry.dispose();
      mesh.material.dispose();
    }
    this.texture.dispose();
  }
}
