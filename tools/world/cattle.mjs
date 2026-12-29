// From the repository root, run node tools/world/cattle.mjs GLB_FOLDER TEMP_JSON,
// then python3 tools/world/cattle.py GLB_FOLDER TEMP_JSON. See public/world/cattle/credits.json.
import { readFileSync, writeFileSync } from 'node:fs';
import { GLTFLoader } from '../../web/node_modules/three/examples/jsm/loaders/GLTFLoader.js';
import { AnimationMixer, Vector3 } from '../../web/node_modules/three/build/three.module.js';
import { MeshoptSimplifier } from '../../web/node_modules/meshoptimizer/meshopt_simplifier.js';

globalThis.ProgressEvent ??= class extends Event {};
async function model(name) {
  const bytes = readFileSync(process.argv[2] + '/' + name + '.glb');
  const offset = bytes.readUInt32LE(12) + 20;
  const file = JSON.parse(bytes.toString('utf8', 20, offset));
  const data = bytes.subarray(offset + 8);
  delete file.images;
  delete file.textures;
  file.materials = [{}];
  file.buffers[0].uri = 'data:application/octet-stream;base64,' + data.toString('base64');
  return new GLTFLoader().parseAsync(JSON.stringify(file), '');
}
const cow = await model('99d333e3');
cow.scene.updateMatrixWorld();
let body;
cow.scene.traverse(node => {
  if (node.isMesh) body = node.geometry.applyMatrix4(node.matrixWorld);
});
const { position, uv } = body.attributes;
await MeshoptSimplifier.ready;
const [reduced] = MeshoptSimplifier.simplify(body.index.array, position.array, 3, 2700, 0.05, ['Permissive']);
const rig = await model('cfacf56d');
const mixer = new AnimationMixer(rig.scene);
const frames = [];
for (const [name, count] of [['Eat', 32], ['Idle_02_Chew', 16]]) {
  const clip = rig.animations.find(animation => animation.name === name);
  mixer.clipAction(clip).play();
  for (let i = 0; i < count; i++) {
    mixer.setTime(clip.duration * i / count);
    const joint = name => rig.scene.getObjectByName('Bip01_' + name).getWorldPosition(new Vector3()).toArray();
    frames.push([joint('Head_06'), joint('HeadNub_07'), joint('L_Hand_021'), joint('R_Hand_027')]);
  }
  mixer.stopAllAction();
}
writeFileSync(process.argv[3], JSON.stringify({
  points: Array.from(position.array), uv: Array.from(uv.array),
  faces: Array.from(body.index.array), reduced: Array.from(reduced), frames,
}));
