# decals.py: what is painted on the containers. invented shipping lines only. white = paint; one row per line, 12.192 x 2.591 m each
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np

W, H, N = 2560, 544, 16
rg = np.random.default_rng(4)
A = Image.new("L", (W, H * N), 0)
F = lambda s, n="arialbd.ttf": ImageFont.truetype("C:/Windows/Fonts/" + n, s)
L = [
    ("KALDVIK", "ariblk.ttf", 225, "KDVU"),
    ("OSTERA LINE", "arialbd.ttf", 190, "OSLU"),
    ("blåhavn", "GILB____.TTF", 270, "BLHU"),
    ("TANSHU", "bahnschrift.ttf", 280, "TSHU"),
    ("MARABU", "ROCKB.TTF", 240, "MRBU"),
    ("", "arialbd.ttf", 10, "NTXU"),
    ("Vesterlund", "georgiab.ttf", 210, "VSLU"),
    ("HOLMGARD", "ariblk.ttf", 180, "HMGU"),
    ("PACIFEX", "arialbd.ttf", 250, "PFXU"),
    ("NORSUND", "GILB____.TTF", 240, "NSDU"),
    ("BALTRAK", "bahnschrift.ttf", 260, "BTKU"),
    ("", "arialbd.ttf", 10, "TRLU"),
    ("SINOREX", "ariblk.ttf", 200, "SRXU"),
    ("Unifra", "georgiab.ttf", 250, "UFRU"),
    ("", "arialbd.ttf", 10, "CXDU"),
    ("HANSUN", "ROCKB.TTF", 230, "HSNU"),
]
for i, (t, f, s, c) in enumerate(L):
    d = ImageDraw.Draw(A)
    y = i * H
    num = f"{rg.integers(100, 999)} {rg.integers(100, 999)}"
    k = rg.integers(0, 9)
    if t:
        f_ = F(int(s * 0.92), {"impact.ttf": "ariblk.ttf"}.get(f, f))
        tr = s * 0.085
        w_ = sum(d.textlength(c_, font=f_) + tr for c_ in t) - tr
        x0 = W * 0.47 - w_ / 2 - 130
        cy = y + H * 0.46
        if i in (0, 9, 12, 3):
            x0 = -9999
        if i % 2 == 0:
            d.ellipse((x0 - 105, cy - 105, x0 + 105, cy + 105), fill=255)
            d.pieslice((x0 - 78, cy - 78, x0 + 78, cy + 78), 200 + i * 20, 380 + i * 20, fill=0)
            d.rectangle((x0 - 78, cy + 20, x0 + 78, cy + 36), fill=0)
        elif i % 4 == 1:
            d.polygon([(x0 - 105, cy + 90), (x0, cy - 100), (x0 + 105, cy + 90)], fill=255)
            d.polygon([(x0 - 45, cy + 90), (x0, cy + 5), (x0 + 45, cy + 90)], fill=0)
        else:
            [d.rectangle((x0 - 100, cy - 90 + q * 66, x0 + 100 - q * 40, cy - 50 + q * 66), fill=255) for q in range(3)]
        X_ = W * 0.47 - w_ / 2
        for c_ in t:
            d.text((X_, cy), c_, font=f_, fill=255, anchor="lm")
            X_ += d.textlength(c_, font=f_) + tr
    d.text((W - 110, y + 62), f"{c} {num}", font=F(40), fill=250, anchor="ra")
    d.text((W - 88, y + 62), str(k), font=F(40), fill=250)
    d.rectangle((W - 96, y + 60, W - 54, y + 104), outline=250, width=4)
    d.text((W - 110, y + 112), "45G1", font=F(40), fill=250, anchor="ra")
    for j, q in enumerate(
        ("MAX.GR. 30,480 KG", "67,200 LB", "TARE 3,900 KG", "8,600 LB", "NET 26,580 KG", "CU.CAP. 67.7 CU.M")
    ):
        d.text((80, y + 316 + j * 27), q, font=F(20), fill=235)
a = np.array(A, np.float32)
n = np.array(
    Image.fromarray((rg.random((H * N // 6, W // 6)) * 255).astype(np.uint8))
    .resize((W, H * N), Image.BICUBIC)
    .filter(ImageFilter.GaussianBlur(2)),
    np.float32,
)
a *= np.clip((n - 18) / 12, 0, 1)
for _ in range(260):
    x, y, l = rg.integers(0, W), rg.integers(0, H * N), rg.integers(60, 700)
    a[y : y + rg.integers(1, 4), x : x + l] *= rg.random() * 0.5
Image.fromarray(a.astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)).save("work/decals.png")
print("ok")
