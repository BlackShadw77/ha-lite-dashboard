"""python tests/compare.py DIR_A DIR_B   - lists screenshots that differ. Run a baseline twice first: a few
screens (the Edit > Look section) can be noisy even with no code change."""
import sys, os
from PIL import Image, ImageChops
a, b = sys.argv[1], sys.argv[2]; bad = 0
for f in sorted(os.listdir(a)):
    if not f.endswith('.png'): continue
    if not os.path.exists(os.path.join(b, f)): print('MISSING', f); bad += 1; continue
    x = Image.open(os.path.join(a, f)).convert('RGB'); y = Image.open(os.path.join(b, f)).convert('RGB')
    if x.size != y.size: print('SIZE  ', f, x.size, '->', y.size); bad += 1; continue
    box = ImageChops.difference(x, y).getbbox()
    if box: print('DIFF  ', f, box); bad += 1
print('compared %d files, %d differ' % (len([f for f in os.listdir(a) if f.endswith('.png')]), bad))
