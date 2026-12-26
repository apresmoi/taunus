"""On the Colab machine: train a Gaussian splat, a 3D scene made of small coloured blobs.

Usage: python train.py <scene-folder> <output-folder> [steps] [photo-width] [most-blobs]

<scene-folder> comes from prepare.py. Writes scene.ply, report.json and views/, which shows the
photo and the trained scene side by side. A few photos are held out of the training, so report.json
says how good the scene is from places it was not trained on.

Measured on a T4: 7,000 steps at 1200 px with 700,000 blobs took 9 minutes.
"""
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from gsplat import export_splats, rasterization
from gsplat.strategy import MCMCStrategy
from PIL import Image
from scipy.spatial import cKDTree

source, output = Path(sys.argv[1]), Path(sys.argv[2])
steps, width, most_blobs = [int(v) for v in sys.argv[3:]] + [20000, 1400, 1_000_000][len(sys.argv) - 3:]
(output / "views").mkdir(parents=True, exist_ok=True)
torch.manual_seed(0)
np.random.seed(0)
SH0 = 0.28209479  # turns a plain colour into the first spherical-harmonic value


def gpu(values):
    return torch.tensor(np.asarray(values), dtype=torch.float32, device="cuda")


# Photos and cameras

scene = np.load(source / "scene.npz")
names = [str(name) for name in scene["names"]]
count = len(names)


def load(i):
    image = Image.open(source / "dense/images" / names[i]).convert("RGB")
    scale = width / max(image.size)
    image = image.resize((round(image.width * scale), round(image.height * scale)), Image.LANCZOS)
    shrink = np.diag([image.width / scene["size"][i][0], image.height / scene["size"][i][1], 1])
    return torch.from_numpy(np.asarray(image).copy()), shrink @ scene["lens"][i]


with ThreadPoolExecutor(8) as pool:
    loaded = list(pool.map(load, range(count)))
photos = [photo for photo, _ in loaded]
lenses = gpu(np.array([lens for _, lens in loaded]))
cameras = gpu(scene["world_to_camera"])
centres = torch.linalg.inv(cameras)[:, :3, 3].cpu().numpy()
held_out = list(range(7, count, 28))
training = [i for i in range(count) if i not in held_out]

# Starting blobs: the points the photos agree on, minus strays. They have to start small. Large ones
# close to a camera fill its whole view like fog, and the training never recovers.

points, colors = scene["points"], scene["colors"] / 255
gap = cKDTree(points).query(points, k=4)[0][:, 1:].mean(1)
to_camera = cKDTree(centres).query(points)[0]
keep = (gap < np.percentile(gap, 98)) & (to_camera > 0.12)
points, colors, gap = points[keep], colors[keep], gap[keep]
n = len(points)
blobs = torch.nn.ParameterDict({
    "means": gpu(points),
    "scales": gpu(np.log(np.clip(gap * 0.15, 5e-4, 0.03)))[:, None].repeat(1, 3),
    "quats": torch.rand(n, 4, device="cuda"),
    "opacities": torch.zeros(n, device="cuda"),
    "sh0": ((gpu(colors) - 0.5) / SH0)[:, None],
    "shN": torch.zeros(n, 15, 3, device="cuda"),
})
rates = {"means": 2.4e-4, "scales": 5e-3, "quats": 1e-3, "opacities": 5e-2, "sh0": 2.5e-3, "shN": 1.25e-4}
optimizers = {name: torch.optim.Adam([{"params": blobs[name], "lr": rate}], eps=1e-15) for name, rate in rates.items()}
slowdown = torch.optim.lr_scheduler.ExponentialLR(optimizers["means"], 0.01 ** (1 / steps))
strategy = MCMCStrategy(cap_max=most_blobs, refine_stop_iter=int(steps * 0.83), verbose=False)
strategy_state = strategy.initialize_state()

# Every photo has its own exposure and white balance, and its camera may be off by a hair.

NEUTRAL = torch.eye(3, 4, device="cuda")
tones = torch.nn.Parameter(NEUTRAL.repeat(count, 1, 1))
nudges = torch.nn.Parameter(torch.zeros(count, 6, device="cuda"))
tone_optimizer = torch.optim.Adam([tones], lr=1e-3)
nudge_optimizer = torch.optim.Adam([nudges], lr=1e-5)


def camera_of(i, nudged):
    if not nudged:
        return cameras[i][None]
    x, y, z = nudges[i, :3]
    zero = torch.zeros_like(x)
    move = torch.stack([
        torch.stack([zero, -z, y, nudges[i, 3]]),
        torch.stack([z, zero, -x, nudges[i, 4]]),
        torch.stack([-y, x, zero, nudges[i, 5]]),
        torch.zeros(4, device="cuda"),
    ])
    return (torch.matrix_exp(move) @ cameras[i])[None]


def render(i, detail=3, nudged=True):
    height, width = photos[i].shape[:2]
    picture, _, info = rasterization(
        blobs["means"], F.normalize(blobs["quats"], dim=-1), torch.exp(blobs["scales"]),
        torch.sigmoid(blobs["opacities"]), torch.cat([blobs["sh0"], blobs["shN"]], 1),
        camera_of(i, nudged), lenses[i][None], width, height,
        sh_degree=detail, near_plane=0.02, rasterize_mode="antialiased",
    )
    return picture[0], info


def photo_on_gpu(i):
    return photos[i].cuda(non_blocking=True).float() / 255


ramp = torch.exp(-((torch.arange(11, device="cuda") - 5.0) ** 2) / 4.5)
ramp /= ramp.sum()
window = (ramp[:, None] @ ramp[None])[None, None].repeat(3, 1, 1, 1)


def similarity(a, b):
    """SSIM: compares structure rather than single pixels."""
    a, b = a.permute(2, 0, 1)[None], b.permute(2, 0, 1)[None]
    blur = lambda x: F.conv2d(x, window, padding=5, groups=3)
    ma, mb = blur(a), blur(b)
    va, vb, both = blur(a * a) - ma * ma, blur(b * b) - mb * mb, blur(a * b) - ma * mb
    return (((2 * ma * mb + 1e-4) * (2 * both + 9e-4)) / ((ma * ma + mb * mb + 1e-4) * (va + vb + 9e-4))).mean()


def match_tones(picture, photo):
    """The held-out photos have no exposure of their own, so fit one before scoring them."""
    pixels = torch.cat([picture.reshape(-1, 3), torch.ones(picture[..., 0].numel(), 1, device="cuda")], 1)
    return (pixels @ torch.linalg.lstsq(pixels, photo.reshape(-1, 3)).solution).reshape(picture.shape).clamp(0, 1)


@torch.no_grad()
def scores():
    result = {}
    for i in held_out:
        photo = photo_on_gpu(i)
        error = (match_tones(render(i, nudged=False)[0], photo) - photo).square().mean()
        result[names[i]] = round((-10 * torch.log10(error)).item(), 2)
    return result


# Training

started, queue, average = time.time(), [], None
for step in range(steps):
    queue = queue or list(np.random.permutation(training))
    i = int(queue.pop())
    photo = photo_on_gpu(i)
    picture, info = render(i, detail=min(step // 1000, 3))
    picture = picture @ tones[i][:, :3].T + tones[i][:, 3]
    difference = (picture - photo).abs().mean()
    loss = (
        0.8 * difference + 0.2 * (1 - similarity(picture, photo))
        + 0.01 * torch.sigmoid(blobs["opacities"]).mean() + 0.01 * torch.exp(blobs["scales"]).mean()
        + 0.05 * (tones - NEUTRAL).square().mean()
    )
    loss.backward()
    for optimizer in [*optimizers.values(), tone_optimizer] + ([nudge_optimizer] if step > 2000 else []):
        optimizer.step()
    for optimizer in [*optimizers.values(), tone_optimizer, nudge_optimizer]:
        optimizer.zero_grad(set_to_none=True)
    slowdown.step()
    strategy.step_post_backward(blobs, optimizers, strategy_state, step, info, lr=slowdown.get_last_lr()[0])

    average = difference.item() if average is None else 0.99 * average + 0.01 * difference.item()
    if step % 500 == 0:
        print(f"step {step}/{steps}  error {average:.4f}  {len(blobs['means'])} blobs  {time.time() - started:.0f} s", flush=True)

result = scores()
print(f"Held-out photos: {np.mean(list(result.values())):.2f} dB", result, flush=True)
export_splats(*(blobs[k].data for k in ("means", "scales", "quats", "opacities", "sh0", "shN")), format="ply", save_to=str(output / "scene.ply"))
(output / "report.json").write_text(json.dumps({
    "steps": steps, "photo_width": width, "blobs": len(blobs["means"]), "held_out_db": result, "seconds": round(time.time() - started),
}, indent=1))
with torch.no_grad():
    for i in held_out + training[::16]:
        photo = photo_on_gpu(i)
        pair = torch.cat([photo, match_tones(render(i, nudged=False)[0], photo)], 0)
        label = "held-out" if i in held_out else "training"
        Image.fromarray((pair.cpu().numpy() * 255).astype(np.uint8)).save(output / "views" / f"{Path(names[i]).stem}-{label}.jpg", quality=88)
print("DONE", flush=True)
