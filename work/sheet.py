import sys, glob, numpy as np
from PIL import Image, ImageDraw

d = sys.argv[1]
e = float(sys.argv[2])
n = int(sys.argv[3])
F = sorted(glob.glob(f"work/film/{d}/f*.npy"))
F = F if len(F) <= n else [F[round(i * (len(F) - 1) / (n - 1))] for i in range(n)]
c = int(sys.argv[4]) if len(sys.argv) > 4 else 5
W = int(2000 / c)
H = W * 5 // 4
o = Image.new("RGB", (c * W, ((len(F) + c - 1) // c) * H))
for i, f in enumerate(F):
    a = np.load(f).astype(np.float32) * e
    a = np.clip(a * (2.51 * a + 0.03) / (a * (2.43 * a + 0.59) + 0.14), 0, 1) ** (1 / 2.2)
    im = Image.fromarray((a * 255).astype(np.uint8)).resize((W - 4, H - 4))
    ImageDraw.Draw(im).text((6, 4), f"{int(f[-8:-4]) / 30:.1f}s", fill="yellow")
    o.paste(im, ((i % c) * W, (i // c) * H))
o.save(f"work/{d}.jpg", quality=90)
