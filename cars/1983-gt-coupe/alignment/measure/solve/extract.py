"""Features of all photos: affine and domain-size pooled SIFT, on the original 4000 pixel photos."""
import pycolmap
from pathlib import Path
names = sorted(p.name for p in Path('photos').glob('*.jpg'))
zoom = {'162552.jpg': 2, '162556.jpg': 3, '162559.jpg': 3, '162602.jpg': 3}
db = 'sfm/all.db'
Path(db).unlink(missing_ok=True)
o = pycolmap.FeatureExtractionOptions(); o.max_image_size = 4000; o.num_threads = 5
o.sift.max_num_features = 16384; o.sift.peak_threshold = 0.003; o.sift.first_octave = 0
o.sift.estimate_affine_shape = True; o.sift.domain_size_pooling = True
for z in (1, 2, 3):
    these = [n for n in names if zoom.get(n, 1) == z]
    r = pycolmap.ImageReaderOptions(); r.camera_model = 'OPENCV'
    r.camera_params = {1: '2720,2715,2000,934,0.0535,-0.0583,0.0009,0.0045', 2: '5440,5430,2000,934,0,0,0,0', 3: '7860,7860,2000,934,0,0,0,0'}[z]
    pycolmap.extract_features(db, 'photos', image_names=these, reader_options=r, camera_mode=pycolmap.CameraMode.PER_IMAGE, extraction_options=o)
