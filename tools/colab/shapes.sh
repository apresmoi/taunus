#!/bin/bash
# On the Colab machine: installs TripoSG (MIT licence) and turns pictures into 3D shapes.
#
# Upload this file, shapes.py and pictures.tar (.png files, 1024 x 1024, one thing each on white),
# then run it in the background. shapes.py says what comes out.
set -e
cd /content
[ -d TripoSG ] || git clone -q --depth 1 https://github.com/VAST-AI-Research/TripoSG.git
# TripoSG needs older versions of these than the machine comes with.
[ -d oldlibs ] || pip install -q --target oldlibs --no-deps diffusers==0.32.2 transformers==4.49.0 \
  huggingface_hub==0.29.3 tokenizers==0.21.0 peft==0.14.0 accelerate==1.4.0
pip install -q einops omegaconf jaxtyping typeguard pymeshlab scikit-image trimesh
mkdir -p pictures && tar --warning=no-unknown-keyword -xf pictures.tar -C pictures
PYTHONPATH=/content/oldlibs python3 -u shapes.py pictures shapes
