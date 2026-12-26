"""On the Colab machine: find where every photo was taken.

Usage: python solve.py <photos.json> <images-folder> <output-folder>

photos.json lists the photos with their 35 mm focal length ("file", "f35"). Photos taken with the
1x lens share one lens model, zoomed photos another. The largest group of photos that fit together
ends up in <output-folder>/sparse/0.
"""
import json
import sys
from pathlib import Path

import pycolmap

photos, images, output = json.loads(Path(sys.argv[1]).read_text()), sys.argv[2], Path(sys.argv[3])
(output / "sparse").mkdir(parents=True, exist_ok=True)
database = output / "database.db"

extraction = pycolmap.FeatureExtractionOptions()
extraction.max_image_size = 3200
extraction.sift.max_num_features = 12000
# fx, fy, cx, cy, then four distortion terms, for photos 3200 x 1494. Measured on the Galaxy S23 Ultra.
lenses = {
    "1x": "2176,2172,1600,747,0.0535,-0.0583,0.0009,0.0045",
    "zoom": "6528,6516,1600,747,0,0,0,0",
}
for lens, params in lenses.items():
    names = sorted(p["file"] for p in photos if (p["f35"] < 40) == (lens == "1x"))
    if not names:
        continue
    reader = pycolmap.ImageReaderOptions()
    reader.camera_model, reader.camera_params = "OPENCV", params
    pycolmap.extract_features(
        database, images, image_names=names, reader_options=reader,
        camera_mode=pycolmap.CameraMode.SINGLE, extraction_options=extraction,
    )

matching = pycolmap.FeatureMatchingOptions()
matching.guided_matching = True
pycolmap.match_exhaustive(database, matching_options=matching)

mapping = pycolmap.IncrementalPipelineOptions()
mapping.min_model_size = 8
solutions = pycolmap.incremental_mapping(database, images, output / "sparse", options=mapping)
for number, solution in solutions.items():
    print(f"Group {number}: {solution.num_reg_images()} of {len(photos)} photos, "
          f"error {solution.compute_mean_reprojection_error():.2f} px")
print("DONE")
