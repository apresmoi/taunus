"""On the Colab machine: the surfaces' own colours in photos, without light, shadows and shine. Started by flat.sh.

Usage: python flat.py <photos-folder> <model-folder>

Shows each .jpg to the albedo model of Marigold V2 (Apache 2.0 licence), once as a whole and once in four enlarged
quarters. The whole view knows best how bright things are, the quarters see small things. Writes both joined as a .jpg
1536 pixels long, whose brightness is a logarithm, so that dark things keep fine steps:
colour = (501 ** (value / 255) - 1) / 500. flatten.py on the Mac turns these into photos-flat/.

A T4 is just big enough, because the two networks take turns: all photos are read first, then looked at, then drawn.
Measured there: 6 minutes to load and 75 seconds per photo. Photos that are already there are not made again.
"""
import gc
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import torch
from diffusers import AutoencoderKLQwenImage, BitsAndBytesConfig, QwenImageTransformer2DModel
from huggingface_hub import hf_hub_download
from peft import LoraConfig, prepare_model_for_kbit_training
from PIL import Image
from safetensors.torch import load_file

BASE, MARIGOLD, LENGTH = "Qwen/Qwen-Image-Edit-2509", "huawei-bayerlab/marigold-v2-0", 1536
TRAINED = [
    "img_in", "txt_in", "to_q", "to_k", "to_v", "to_out.0", "attn.add_q_proj", "attn.add_k_proj", "attn.add_v_proj",
    "attn.to_add_out", "img_mlp.net.0.proj", "img_mlp.net.2", "txt_mlp.net.0.proj", "txt_mlp.net.2", "norm_out.linear",
]
HALF, BRAIN = torch.float16, torch.bfloat16
FAST = BRAIN if torch.cuda.is_bf16_supported(including_emulation=False) else HALF  # a T4 is 10 times slower in bfloat16
DARK = 0.004  # added before taking logarithms
photos, model = Path(sys.argv[1]), Path(sys.argv[2])
latents = model / "latents"
latents.mkdir(parents=True, exist_ok=True)
started = time.time()


def say(*words):
    print(*words, f"{time.time() - started:.0f} s", flush=True)


# The two networks

def weights(part):
    trained = load_file(hf_hub_download(MARIGOLD, "albedo/trainables.safetensors"))
    return {name.removeprefix(part + "."): value for name, value in trained.items() if name.startswith(part + ".")}


def fill(network, values):
    result = network.load_state_dict(values, strict=False)
    assert not result.unexpected_keys and not any("lora_" in name for name in result.missing_keys)


def careful(layer):
    """What is too large for float16 is computed again in bfloat16."""
    quick = layer.forward

    def forward(x, *more, **named):
        out = quick(x, *more, **named)
        if out.isfinite().all():
            return out
        with torch.autocast("cuda", BRAIN):
            return quick(x.float(), *more, **named)
    layer.forward = forward


def load_network():
    small = BitsAndBytesConfig(
        load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=FAST,
        llm_int8_skip_modules=["transformer_blocks.0.img_mod", "proj_out"],
    )
    network = QwenImageTransformer2DModel.from_pretrained(
        BASE, subfolder="transformer", torch_dtype=BRAIN, quantization_config=small, device_map="cuda")
    network = prepare_model_for_kbit_training(network, use_gradient_checkpointing=False)
    network.add_adapter(LoraConfig(r=128, lora_alpha=128, target_modules=TRAINED))
    fill(network, weights("Diffuser"))
    for name, value in network.named_parameters():
        if "lora_" in name:
            value.data = value.data.to("cuda", FAST)
    if FAST is HALF:
        wrapped = tuple(name + "." for name, layer in network.named_modules() if hasattr(layer, "base_layer"))
        for name, layer in network.named_modules():
            if hasattr(layer, "base_layer") or isinstance(layer, torch.nn.Linear) and not name.startswith(wrapped):
                careful(layer)
    for first in (network.img_in, network.txt_in):  # the sums that run through the network keep full precision
        first.register_forward_hook(lambda layer, given, out: out.float())
    return network.eval().requires_grad_(False)


@torch.no_grad()
def read(picture):
    x = torch.from_numpy(np.array(picture)).cuda().permute(2, 0, 1)[None, :, None]
    return ((vae.encode((x / 127.5 - 1).to(HALF)).latent_dist.mode().float() - middle) / spread).cpu()


@torch.no_grad()
def look(x):
    x = x.cuda()
    _, depth, _, height, width = x.shape
    high, wide = height // 2, width // 2
    patches = x.view(1, depth, high, 2, wide, 2).permute(0, 2, 4, 1, 3, 5).reshape(1, high * wide, depth * 4)
    with torch.autocast("cuda", FAST):
        light = network(
            hidden_states=patches.to(FAST), timestep=torch.full((1,), 499.0, device="cuda", dtype=BRAIN) / 1000,
            encoder_hidden_states=words.to(FAST), encoder_hidden_states_mask=mask, img_shapes=[[(1, high, wide)]],
            return_dict=False,
        )[0].float()
    assert light.isfinite().all()
    return (x - light.view(1, high, wide, depth, 2, 2).permute(0, 3, 1, 4, 2, 5).reshape(x.shape)).half().cpu()


@torch.no_grad()
def draw(x):
    colour = vae.decode((x.cuda().float() * spread + middle).to(HALF)).sample[0, :, 0].float()
    return ((colour + 1) / 2).clamp(0, 1).permute(1, 2, 0).cpu().numpy()


# The whole view and the quarters

def sized(size, length):
    return [round(side * length / max(size) / 16) * 16 for side in size]


def quarters(size):
    """Four boxes that overlap by a fifth, and how much each counts at each of its pixels."""
    width, height = (int(np.ceil(side * 5 / 9 / 16)) * 16 for side in size)
    fade = [np.minimum(np.minimum(np.arange(n) + 1, n - np.arange(n)) / (n * 0.1), 1) for n in (height, width)]
    corners = [(x, y) for y in (0, size[1] - height) for x in (0, size[0] - width)]
    return [(x, y, x + width, y + height) for x, y in corners], np.outer(*fade)[..., None].astype(np.float32)


def joined(views, size):
    """Small things from the quarters, large areas half from them and half from the whole view."""
    whole, near = draw(views[0]), sized(size, 2 * LENGTH)
    boxes, counts = quarters(near)
    total, weight = np.zeros((near[1], near[0], 3), np.float32), np.zeros((near[1], near[0], 1), np.float32)
    for (left, top, right, bottom), view in zip(boxes, views[1:]):
        total[top:bottom, left:right] += counts * draw(view)
        weight[top:bottom, left:right] += counts
    shape = whole.shape[1::-1]
    near, whole = np.log(cv2.resize(total / weight, shape, interpolation=cv2.INTER_AREA) + DARK), np.log(whole + DARK)
    colour = np.exp(near + cv2.GaussianBlur(whole - near, (0, 0), LENGTH / 17) / 2) - DARK
    return Image.fromarray((np.log1p(colour.clip(0, 1) * 500) / np.log(501) * 255 + 0.5).astype(np.uint8))


vae = AutoencoderKLQwenImage.from_pretrained(BASE, subfolder="vae", torch_dtype=torch.float32)
fill(vae, weights("VAE"))
vae.to("cuda", HALF).eval().requires_grad_(False)
middle, spread = (torch.tensor(values, device="cuda").view(1, -1, 1, 1, 1)
                  for values in (vae.config.latents_mean, vae.config.latents_std))
names = [photo.stem for photo in sorted(photos.glob("*.jpg")) if not (model / photo.name).exists()]
waiting = {}
for name in names:
    if not (latents / f"{name}.pt").exists():
        photo = Image.open(photos / f"{name}.jpg").convert("RGB")
        near = photo.resize(sized(photo.size, 2 * LENGTH), Image.LANCZOS)
        views = [photo.resize(sized(photo.size, LENGTH), Image.LANCZOS)] + [near.crop(box) for box in quarters(near.size)[0]]
        waiting[name] = [read(view) for view in views]
say("Read", len(waiting), "photos")

if waiting:
    vae.cpu()
    network = load_network()
    words, mask = (torch.load(hf_hub_download(
        MARIGOLD, f"qwen_text_embeddings/qwen_edit_2509_qwen_albedo_rgb_dummy512_prompt_{what}.pt"),
        weights_only=True).cuda() for what in ("embeds", "mask"))
    mask = mask > 0
    say("Network ready")
    for number, (name, views) in enumerate(waiting.items(), 1):
        torch.save([look(view) for view in views], latents / "part")
        (latents / "part").rename(latents / f"{name}.pt")
        if number % 5 == 0:
            say("Looked at", number)
    del network
    gc.collect()
    torch.cuda.empty_cache()
    vae.cuda()

for name in names:
    size = Image.open(photos / f"{name}.jpg").size
    joined(torch.load(latents / f"{name}.pt"), size).save(model / "part.jpg", quality=96, subsampling=0)
    (model / "part.jpg").rename(model / f"{name}.jpg")
say("DONE")
