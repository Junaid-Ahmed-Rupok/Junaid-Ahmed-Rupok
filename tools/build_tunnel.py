"""Endless flight through a neural network; loops perfectly.
npm i @fontsource/michroma ; pip install numpy opencv-python-headless pillow fonttools brotli
python tools/build_tunnel.py path/to/node_modules [still]"""
import io, pathlib, sys
import cv2, numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

OUT = pathlib.Path(__file__).resolve().parent.parent / "assets"; OUT.mkdir(exist_ok=True)
W, H, SECS, FPS = 1200, 560, 8, 15
RINGS, M, DEPTH, FL = 16, 22, 24, 430                    # rings per loop, nodes per ring, view depth, focal length
GAP = .56; P = RINGS * GAP                            # distance flown per loop
BG = np.array([0x0d, 0x11, 0x17], np.float32)        # GitHub's dark page colour, so the edges dissolve
r = np.random.default_rng(4)

ring, k = np.meshgrid(np.arange(RINGS), np.arange(M), indexing="ij")
z0 = ((ring + r.uniform(-.4, .4, ring.shape)) * GAP).ravel()
th = ((k + .5 * (ring % 2) + r.uniform(-.34, .34, ring.shape)) * 2 * np.pi / M).ravel()
rad = r.uniform(.9, 1.16, z0.size)
n = z0.size
edges = set()
for i in range(n):                                   # link each node to its nearest neighbours, across the seam too
    dz = (z0 - z0[i] + P / 2) % P - P / 2
    da = np.angle(np.exp(1j * (th - th[i])))
    d = np.hypot(dz * 1.0, da * 1.6); d[i] = 9
    for j in np.argsort(d)[:4]:
        a, b, s = i, int(j), int(round((dz[j] - (z0[j] - z0[i])) / P))
        edges.add((a, b, s) if a < b else (b, a, -s))
edges = np.array(sorted(edges))
fire = r.random(len(edges)) < .20
phase, cyc, sgn = r.random(len(edges)), r.integers(2, 4, len(edges)), r.choice([0, 1], len(edges))
ICE, DEEP, HOT = np.array([120, 215, 255.]), np.array([38, 92, 235.]), np.array([255, 186, 92.])


def font(size):
    f = TTFont(pathlib.Path(sys.argv[1]) / "@fontsource/michroma/files/michroma-latin-400-normal.woff2"); f.flavor = None
    b = io.BytesIO(); f.save(b); return ImageFont.truetype(io.BytesIO(b.getvalue()), size)


t = Image.new("L", (W, H)); d = ImageDraw.Draw(t); ft = font(82)
wd = lambda s, tr: sum(d.textlength(c, font=ft) + tr for c in s) - tr
name, x = "JUNAID AHMED", (W - wd("JUNAID AHMED", 9)) / 2
for c in name:
    d.text((x, H / 2 + 6), c, font=ft, fill=255, anchor="lm"); x += d.textlength(c, font=ft) + 9
text = np.asarray(t, np.float32)[..., None] / 255
blur = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)
halo = (blur(text, 5) * .5 + blur(text, 26) * .8)[..., None]
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
calm = 1 - .86 * np.exp(-(((xx - W / 2) / 500) ** 4 + ((yy - H / 2) / 72) ** 4))[..., None]   # quiet zone behind the name
u = np.minimum.reduce([xx / 150, (W - xx) / 150, yy / 80, (H - yy) / 80]).clip(0, 1); edge = (u * u * (3 - 2 * u))[..., None]
core = np.exp(-(((xx - W / 2) / 210) ** 2 + ((yy - H / 2) / 130) ** 2))[..., None]


def frame(q):
    img = np.zeros((H, W, 3), np.uint8)
    sway = .22 * np.sin(2 * np.pi * q)
    cx, cy = W / 2 + 26 * np.sin(2 * np.pi * q), H / 2 + 14 * np.cos(2 * np.pi * q)

    def light(z):
        fog = np.exp(-z / 8.5) * np.clip((z - .25) / .9, 0, 1) * np.clip((DEPTH - z) / 5, 0, 1)
        wave = np.exp(-((((z + 2 * 4.6 * q) / 4.6) % 1 - .5) / .15) ** 2)      # rings of light rolling toward you
        return fog, wave

    ln = lambda p0, p1, c, w: cv2.line(img, (int(p0[0] * 16), int(p0[1] * 16)), (int(p1[0] * 16), int(p1[1] * 16)), c, w, cv2.LINE_AA, 4)
    ok = lambda p: -4000 < p[0] < 5200 and -4000 < p[1] < 4600
    items = []
    for rep in range(-1, int(DEPTH / P) + 2):
        base = rep * P - P * q
        za = z0[edges[:, 0]] + base; zb = z0[edges[:, 1]] + base + edges[:, 2] * P
        for e in np.nonzero((np.minimum(za, zb) > .2) & (np.maximum(za, zb) < DEPTH))[0]:
            items.append((za[e] + zb[e], e, za[e], zb[e]))
    items.sort(reverse=True)
    for _, e, a, b in items:
        i, j = edges[e, :2]; zm = (a + b) / 2; fog, wave = light(zm)
        tj = th[i] + np.angle(np.exp(1j * (th[j] - th[i])))
        def cart(z, a, rr):
            a = a + sway + .055 * z; return np.array([1.55 * rr * np.cos(a), rr * np.sin(a), z])
        A, B = cart(a, th[i], rad[i]), cart(b, tj, rad[j])
        def at(s):
            v = A + (B - A) * s; return cx + FL * v[0] / v[2], cy + FL * v[1] / v[2]
        p0, p1 = at(0), at(1)
        if not (ok(p0) and ok(p1)): continue
        c = (DEEP + (ICE - DEEP) * min(1, wave + .15)) * min(1, fog * (.7 + 1.5 * wave)); wt = max(1, int(round(2.6 / max(zm, .8))))
        ln(p0, p1, c.tolist(), wt)
        if fire[e]:
            s = (phase[e] + cyc[e] * q) % 1; s1 = s if sgn[e] else 1 - s; s0 = np.clip(s1 - (.28 if sgn[e] else -.28), 0, 1)
            env = np.sin(np.pi * s) ** .5; h = HOT * min(1, fog * 1.9) * env
            ln(at(s0), at(s1), (h * .75).tolist(), wt + 1)
            px = at(s1); cv2.circle(img, (int(px[0] * 16), int(px[1] * 16)), int(16 * min(7, 5 / zm + 1.2)), np.minimum(255, h * 1.25).tolist(), -1, cv2.LINE_AA, 4)
        px = p0; cv2.circle(img, (int(px[0] * 16), int(px[1] * 16)), int(16 * min(9, 5.5 / a + .8)), (ICE * min(1, fog * (.8 + wave))).tolist(), -1, cv2.LINE_AA, 4)
    small = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    glow = cv2.resize(cv2.addWeighted(cv2.GaussianBlur(small, (0, 0), 2), .8, cv2.GaussianBlur(small, (0, 0), 9), 1.1, 0), (W, H), interpolation=cv2.INTER_CUBIC)
    net = (img.astype(np.float32) + glow) * calm + core * DEEP * (.20 + .05 * np.sin(4 * np.pi * q))
    net += halo * np.array([70, 150, 255]) * .62
    net = 255 * (1 - np.exp(-net / 135)) * edge
    out = BG + net * (1 - BG / 255)
    return np.clip(out * (1 - text) + text * np.array([240, 248, 255]) + .5, 0, 255).astype(np.uint8)


if __name__ == "__main__":
    N = SECS * FPS
    if "still" in sys.argv:
        Image.fromarray(frame(.30)).save("/tmp/tun.png")
    else:
        fr = [Image.fromarray(frame(i / N)) for i in range(N)]
        fr[36].save(OUT / "tunnel-still.jpg", quality=90)
        fr[0].save(OUT / "tunnel.webp", save_all=True, append_images=fr[1:], duration=round(1000 / FPS), loop=0, quality=int(sys.argv[2]) if len(sys.argv) > 2 else 45, method=6)
        print(round((OUT / "tunnel.webp").stat().st_size / 1e6, 2), "MB")
