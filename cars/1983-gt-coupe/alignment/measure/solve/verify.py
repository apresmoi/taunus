import pycolmap, numpy as np, shutil, time, sys
src, db_path, min_n = sys.argv[1], sys.argv[2], int(sys.argv[3])
shutil.copy('sfm/all.db', db_path)
z = np.load(src)
db = pycolmap.Database.open(db_path)
ids = {im.name[:6]: im.image_id for im in db.read_all_images()}
lines = []
for key in z.files:
    m = z[key]
    if len(m) < min_n: continue
    a, b = key[:6], key[6:12]
    m = m.astype(np.uint32)
    if ids[a] > ids[b]: a, b, m = b, a, m[:, ::-1].copy()
    db.write_matches(ids[a], ids[b], m)
    lines.append(f'{a}.jpg {b}.jpg')
db.close()
open('sfm/vp.txt', 'w').write('\n'.join(lines) + '\n')
v = pycolmap.TwoViewGeometryOptions(); v.ransac.max_error = 6.0; v.ransac.min_inlier_ratio = .15; v.ransac.max_num_trials = 20000; v.ransac.num_threads = 1
v.min_num_inliers = 12; v.detect_watermark = False
t = time.time()
pycolmap.verify_matches(db_path, 'sfm/vp.txt', v)
print('verified in', time.time() - t)
db = pycolmap.Database.open(db_path)
n = []
for l in lines:
    a, b = l.split(); g = db.read_two_view_geometry(ids[a[:6]], ids[b[:6]])
    if len(g.inlier_matches): n.append((a[:6], b[:6], len(g.inlier_matches), int(g.config) if not hasattr(g.config, 'value') else g.config.value))
np.save(db_path + '.npy', np.array(n))
print(len(lines), 'pairs,', len(n), 'verified')
