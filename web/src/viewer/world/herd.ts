import {
  BufferGeometry,
  CanvasTexture,
  DoubleSide,
  Float32BufferAttribute,
  Group,
  InstancedBufferAttribute,
  InstancedMesh,
  Matrix4,
  MeshBasicMaterial,
  PlaneGeometry,
  ShaderMaterial,
  SphereGeometry,
  Vector3,
} from 'three';
import { position, profile } from '../../sim/road';
import { cattleAngle } from '../../sim/scenery';
import { canvas } from './tile';
import { sunlight } from './light';

// Estimated dimensions of adult beef cattle, in metres. The shoulder is the origin of the swinging neck.
function cow() {
  const points: number[] = [],
    normals: number[] = [],
    parts: number[] = [],
    indices: number[] = [];
  function muscle(
    part: number,
    x: number,
    y: number,
    z: number,
    width: number,
    height: number,
    depth: number,
    tilt = 0,
    sides = 6,
    rings = 4,
  ) {
    const shape = new SphereGeometry(1, sides, rings).scale(width, height, depth).rotateZ(tilt).translate(x, y, z);
    const start = points.length / 3;
    for (const i of shape.index!.array) indices.push(i + start);
    points.push(...shape.attributes.position.array);
    normals.push(...shape.attributes.normal.array);
    for (let i = 0; i < shape.attributes.position.count; i++) parts.push(part);
    shape.dispose();
  }
  muscle(0, 0, 0.96, 0, 0.92, 0.45, 0.39, 0, 16, 9);
  muscle(0, -0.55, 1.02, 0, 0.39, 0.408, 0.38, 0, 10, 6);
  muscle(0, 0.55, 1.01, 0, 0.34, 0.4, 0.35, 0, 10, 6);
  muscle(5, -0.46, 0.535, 0, 0.19, 0.16, 0.16);
  muscle(1, 0.84, 1.19, 0, 0.49, 0.275, 0.26, 0.33, 10, 6);
  muscle(2, 1.249, 1.267, 0, 0.238, 0.351, 0.214, 0.52, 14, 9);

  muscle(3, 1.425, 0.997, 0, 0.126, 0.097, 0.173, 0.33, 8, 5);
  for (const side of [-1, 1]) {
    muscle(1, 1.114, 1.437, side * 0.24, 0.089, 0.065, 0.185, -0.23);
    muscle(4, 1.312, 1.327, side * 0.183, 0.044, 0.033, 0.024);
    muscle(4, 1.516, 1.019, side * 0.087, 0.031, 0.021, 0.028);
    for (const end of [-1, 1]) {
      const x = end * 0.61 + side * 0.047,
        z = side * 0.211;
      muscle(0, x, 0.806, z, end < 0 ? 0.23 : 0.172, 0.398, 0.155, -0.09, 8, 5);
      muscle(6, x - end * 0.032, 0.477, z, 0.103, 0.236, 0.089, -0.23 * end);
      muscle(7, x, 0.241, z, 0.065, 0.197, 0.068, 0.114);
      muscle(8, x + 0.024, 0.061, z, 0.098, 0.071, 0.081);
      muscle(5, -0.46 + end * 0.065, 0.427, side * 0.066, 0.019, 0.051, 0.02, 0, 4, 3);
    }
  }
  muscle(9, -0.863, 0.92, 0, 0.039, 0.462, 0.041, -0.17);
  muscle(10, -0.947, 0.445, 0, 0.068, 0.178, 0.056);
  const geometry = new BufferGeometry();
  geometry.setIndex(indices);
  geometry.setAttribute('position', new Float32BufferAttribute(points, 3));
  geometry.setAttribute('normal', new Float32BufferAttribute(normals, 3));
  geometry.setAttribute('part', new Float32BufferAttribute(parts, 1));
  return geometry;
}

export interface Animal {
  station: number;
  left: number;
  index: number;
}

export function herd(animals: Animal[], phone: boolean) {
  const group = new Group();
  const uniforms = { time: { value: 0 }, sun: { value: sunlight } };
  const material = new ShaderMaterial({
    uniforms,
    vertexShader: `
      uniform float time;
      uniform vec3 sun;
      attribute float part;
      varying vec3 coat;
      void main(){
        vec3 p=position,n=normal;
        float phase=instanceMatrix[3].z*.71;
        float cycle=time*.54+phase;
        bool down=instanceColor.g>.5,white=instanceColor.r>.5;
        vec3 hide=white?vec3(.41,.172,.085):vec3(.17,.149,.132);
        vec3 cream=vec3(.93,.88,.755);
        vec3 hair=hide;
        if(white&&(part==2.||part==7.||(part==0.&&p.y<.62)))hair=cream;
        if(part==3.||part==5.)hair=white?vec3(.69,.435,.36):vec3(.21,.17,.16);
        if(part==4.||part==8.||part==10.)hair=vec3(.082,.065,.055);
        if(part>=1.&&part<=4.){
          float angle=.035*sin(3.*cycle)-(down?.08:1.06*smoothstep(-.62,.12,sin(cycle)));
          mat2 turn=mat2(cos(angle),sin(angle),-sin(angle),cos(angle));
          p.xy=turn*(p.xy-vec2(.56,1.12))+vec2(.56,1.12);
          n.xy=turn*n.xy;
        }
        if(part>=9.)p.z+=.37*(1.34-p.y)*sin(3.9*cycle)*smoothstep(-.3,.7,sin(cycle*1.7));
        if(part>=6.&&part<=8.){
          if(down){p.x+=.46*(.57-p.y);p.y=.51+.22*p.y;}
          else{
            float stepTime=sin(cycle*2.+sign(p.z)*sign(p.x)*1.57);
            float bend=max(0.,.61-p.y)*smoothstep(.64,1.,cos(cycle));
            p.x+=.22*stepTime*bend;
            p.y+=.11*(1.-stepTime*stepTime)*bend;
          }
        }
        if(down)p.y-=.528;
        vec3 lightNormal=normalize(mat3(instanceMatrix)*n);
        coat=hair*(.56+.16*n.y+.46*max(0.,dot(sun,lightNormal)))*instanceColor.b;
        gl_Position=projectionMatrix*modelViewMatrix*instanceMatrix*vec4(p,1.);
      }`,
    fragmentShader: `
      varying vec3 coat;
      void main(){gl_FragColor=vec4(coat,1.);}`,
  });
  const near = new InstancedMesh(cow(), material, animals.length);
  // The two small silhouettes are seen only beyond the fence, at a dozen pixels tall.
  const portraits = [false, true].map((white) => {
    const brush = canvas(192, 128);
    brush.fillStyle = white ? '#632f1a' : '#211e1c';
    for (const x of [29, 42, 107, 118]) brush.fillRect(x, 64, 8, 62);
    for (const x of [44, 76, 104, 126]) {
      brush.beginPath();
      brush.ellipse(x, x === 126 ? 37 : 49, 33, 31, 0, 0, Math.PI * 2);
      brush.fill();
    }
    if (white) brush.fillStyle = '#c5b599';
    brush.beginPath();
    brush.ellipse(153, 37, 16, 25, -0.46, 0, Math.PI * 2);
    brush.fill();
    const map = new CanvasTexture(brush.canvas);
    return new InstancedMesh(
      new PlaneGeometry(2.7, 1.72).translate(0.31, 0.86, 0),
      new MeshBasicMaterial({ map, side: DoubleSide, alphaTest: 0.34, toneMapped: false }),
      animals.length,
    );
  });
  const shade = new InstancedMesh(
    new PlaneGeometry(3.4, 1.9).rotateX(-Math.PI / 2),
    new ShaderMaterial({
      transparent: true,
      depthWrite: false,
      vertexShader: `
        varying vec2 along;
        void main(){
          along=uv-.5;
          gl_Position=projectionMatrix*modelViewMatrix*instanceMatrix*vec4(position,1.);
        }`,
      fragmentShader: `
        varying vec2 along;
        void main(){gl_FragColor=vec4(.08,.06,.04,.63*(1.-smoothstep(.12,.49,length(along))));}`,
    }),
    animals.length,
  );
  shade.frustumCulled = false;
  group.add(shade);
  const meshes = [near, ...portraits];
  for (const mesh of meshes) {
    mesh.frustumCulled = false;
    group.add(mesh);
  }
  const herd = animals.map(({ station, left, index }) => {
    const { x, z, heading } = position(station, left);
    const foot = new Vector3(x, profile(station, left) - 0.025, z);
    return { foot, angle: heading - Math.PI / 2 + cattleAngle(index), index };
  });
  const matrix = new Matrix4(),
    scale = new Vector3();
  const colors = new Float32Array(animals.length * 3);
  function update(eye: Vector3, seconds: number) {
    uniforms.time.value = seconds;
    shade.count = 0;
    for (const mesh of meshes) mesh.count = 0;
    for (const { foot, angle, index } of herd) {
      const distance = foot.distanceTo(eye);
      if (distance > 395) continue;
      const white = index % 3 !== 0,
        down = index % 7 === 2;
      const size = 0.92 + 0.09 * Math.sin(index * 71);
      const close = distance < (phone ? 46 : 83);
      const mesh = close ? near : portraits[Number(white)];
      if (close) {
        colors[mesh.count * 3] = Number(white);
        colors[mesh.count * 3 + 1] = Number(down);
        colors[mesh.count * 3 + 2] = 0.96 + 0.09 * Math.sin(index);
      }
      const yaw = close ? angle : Math.atan2(eye.x - foot.x, eye.z - foot.z);
      matrix
        .makeRotationY(yaw)
        .scale(scale.set(size, !close && down ? 0.61 : size, size))
        .setPosition(foot);
      mesh.setMatrixAt(mesh.count++, matrix);
      matrix.makeRotationY(angle).setPosition(foot.x + 0.16, foot.y + 0.044, foot.z - 0.11);
      shade.setMatrixAt(shade.count++, matrix);
    }
    for (const mesh of [...meshes, shade]) {
      mesh.visible = mesh.count > 0;
      mesh.instanceMatrix.needsUpdate = true;
    }
    near.instanceColor!.needsUpdate = true;
  }
  near.instanceColor = new InstancedBufferAttribute(colors, 3);
  return {
    group,
    update,
    dispose() {
      for (const mesh of portraits) mesh.material.map!.dispose();
      for (const mesh of [...meshes, shade]) {
        mesh.dispose();
        mesh.geometry.dispose();
        mesh.material.dispose();
      }
    },
  };
}
