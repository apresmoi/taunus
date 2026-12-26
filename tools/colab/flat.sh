#!/bin/bash
# On the Colab machine: installs Marigold V2 (Apache 2.0 licence) and takes the light out of photos.
#
# Upload this file, flat.py and the photos-*.tar from "flatten.py pack", then run it in the background.
# It downloads 42 GB, which took 3 minutes. flat.py says what comes out.
set -e
cd /content
pip install -q diffusers==0.43.0 transformers==5.27.1 peft==0.22.0 accelerate==1.16.0 bitsandbytes==0.51.0
for part in photos-*.tar; do [ -f "$part" ] && tar -xf "$part" && rm "$part"; done
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
python3 -u flat.py photos colours
