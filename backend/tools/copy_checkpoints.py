import shutil
import os

src_dir = os.path.join(os.path.dirname(__file__), '..', 'exoplanet-ml', 'astronet', 'model')
dst_dir = os.path.join(os.path.dirname(__file__), '..', 'checkpoints')

os.makedirs(dst_dir, exist_ok=True)

files = ['model.ckpt-625.meta', 'model.ckpt-625.index', 'model.ckpt-625.data-00000-of-00001']
for f in files:
    s = os.path.join(src_dir, f)
    d = os.path.join(dst_dir, f)
    print('Copying', s, '->', d)
    shutil.copy2(s, d)
print('Done')
