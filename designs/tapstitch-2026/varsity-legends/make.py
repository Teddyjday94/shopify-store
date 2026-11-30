"""Legends Never Die varsity backs (2026-11-30): the current 'natural border' art from the tees/hoodies
(src/<slug>-natural-border-final-5500.png, pulled from Printify) made DTF-ready for the Tapstitch varsity jackets.
The jackets come in light and bright bodies (red, green, coffee, light blue, navy, black), so soft edges are NOT
flattened over black (that leaves a dark halo on light colours): colour is kept and alpha is cut hard at 50%.
Out: <slug>-back.png, trimmed, 300 dpi."""
import glob, os
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
for f in sorted(glob.glob(os.path.join(HERE, "src", "*-natural-border-final-5500.png"))):
    slug = os.path.basename(f).replace("-natural-border-final-5500.png", "")
    a = np.asarray(Image.open(f).convert("RGBA")).copy()
    keep = ndimage.binary_opening(a[:, :, 3] >= 128, iterations=2)
    a[:, :, 3] = np.where(keep, 255, 0)
    a[~keep, :3] = 0
    im = Image.fromarray(a); im = im.crop(im.getbbox())
    out = os.path.join(HERE, f"{slug}-back.png")
    im.save(out, dpi=(300, 300), optimize=True)
    print(slug, im.size, f"{im.width/300*2.54:.0f}x{im.height/300*2.54:.0f} cm", f"{os.path.getsize(out)/1e6:.1f} MB")
