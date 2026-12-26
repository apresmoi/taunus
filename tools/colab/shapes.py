"""On the Colab machine: make a 3D shape from each picture with TripoSG. Started by shapes.sh.

Usage: python shapes.py <pictures-folder> <shapes-folder>

Writes one .ply with 40,000 triangles per picture, without a size: about 2 units across. Takes about
two minutes each on a T4. Shapes that are already there are not made again.
"""
import sys
import time
from pathlib import Path

import numpy as np
import pymeshlab
import torch
import trimesh
from huggingface_hub import snapshot_download
from PIL import Image

sys.path[:0] = ["/content/TripoSG", "/content/TripoSG/scripts"]
from triposg.pipelines.pipeline_triposg import TripoSGPipeline  # noqa: E402

TRIANGLES = 40_000
pictures, shapes = Path(sys.argv[1]), Path(sys.argv[2])
shapes.mkdir(exist_ok=True)
snapshot_download("VAST-AI/TripoSG", local_dir="weights")
make = TripoSGPipeline.from_pretrained("weights").to("cuda", torch.float16)
started = time.time()
for picture in sorted(pictures.glob("*.png")):
    target = shapes / f"{picture.stem}.ply"
    if target.exists():
        continue
    with torch.no_grad():
        points, faces = make(
            image=Image.open(picture).convert("RGB"), generator=torch.Generator("cuda").manual_seed(1),
            num_inference_steps=40, guidance_scale=7.0, use_flash_decoder=False,
            dense_octree_depth=8, hierarchical_octree_depth=9,
        ).samples[0]
    trimesh.Trimesh(points.astype(np.float32), np.ascontiguousarray(faces)).export("raw.ply")
    mesh = pymeshlab.MeshSet()
    mesh.load_new_mesh("raw.ply")
    mesh.meshing_remove_connected_component_by_diameter(mincomponentdiag=pymeshlab.PercentageValue(4))
    mesh.meshing_decimation_quadric_edge_collapse(targetfacenum=TRIANGLES, preservenormal=True)
    mesh.save_current_mesh("part.ply")
    Path("part.ply").rename(target)
    print(f"{picture.stem}: {time.time() - started:.0f} s", flush=True)
print("DONE", flush=True)
