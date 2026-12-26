import pycolmap, numpy as np
db = pycolmap.Database.open('sfm/all.db')
n = []
for im in db.read_all_images():
    k = np.asarray(db.read_keypoints(im.image_id)); 
    d = db.read_descriptors(im.image_id); d = np.asarray(getattr(d, 'data', d))
    k = k if k.ndim == 2 else np.array([[q.x, q.y, q.a11, q.a12, q.a21, q.a22] for q in k])
    np.savez(f'feat/{im.name[:6]}.npz', k=k.astype(np.float32), d=d.astype(np.uint8), id=im.image_id)
    n.append(len(k))
print(len(n), np.percentile(n, [0, 10, 50, 90, 100]), k.shape, d.shape)
