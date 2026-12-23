"""Renders the two looping water films used in the profile README.

    npm i @fontsource/marcellus ; pip install fonttools brotli numpy opencv-python-headless pillow
    python tools/build_film.py path/to/node_modules [still]

Choices follow published vision research: smooth 1/f texture instead of stripes, slow motion,
waves that roll toward the viewer, a far bank with a mid-range fractal outline, one bright focus.
"""
import io, pathlib, subprocess, sys
import cv2, numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE.parent / "assets"
FONT = pathlib.Path(sys.argv[1]) / "@fontsource/marcellus/files/marcellus-latin-400-normal.woff2"
STILL = "still" in sys.argv
_f = TTFont(FONT); _f.flavor = None; _b = io.BytesIO(); _f.save(_b)
font = lambda size: ImageFont.truetype(io.BytesIO(_b.getvalue()), size)
lin = lambda h: np.array([(int(h[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)], np.float32)


def noise(h, w, beta, seed, stretch=1.0):              # beta 3 power = 1/f-like, as in natural scenes
    r = np.random.default_rng(seed)
    fy, fx = np.fft.fftfreq(h)[:, None] * stretch, np.fft.rfftfreq(w)[None]
    k = np.sqrt(fx ** 2 + fy ** 2); k[0, 0] = 1
    a = k ** (-beta / 2); a[0, 0] = 0
    n = np.fft.irfft2(a * np.exp(2j * np.pi * r.random(k.shape)), (h, w))
    return ((n - n.mean()) / n.std()).astype(np.float32)


def bank(w, seed, H=.7):                      # fractal dimension = 2 - H = 1.3
    f = np.fft.rfftfreq(w); f[0] = 1
    a = f ** -(H + .5); a[0] = 0; a[1:3] *= .3
    y = np.fft.irfft(a * np.exp(2j * np.pi * np.random.default_rng(seed).random(f.size)), w)
    return (y - y.min()) / np.ptp(y)


def film(name, W, H, hor, stops, text, size, base, secs, fps, seed, stars=0, glow=(1, .86, .68), quality=62):
    EW, EH = W * 2, hor * 3
    up = (EH - 1 - np.arange(EH, dtype=np.float32)) / hor        # 0 at horizon, 1 at top of frame
    pos, col = [s[0] for s in stops], np.stack([lin(s[1]) for s in stops])
    env = np.stack([np.interp(up, pos, col[:, j]) for j in range(3)], 1)[:, None].repeat(EW, 1).astype(np.float32)
    k = int(hor * .16) | 1; ker = np.hanning(k + 2)[1:-1]; ker /= ker.sum()
    prof = np.stack([np.convolve(np.pad(env[:, 0, j], k // 2, mode="edge"), ker, "valid") for j in range(3)], 1)
    env = prof[:, None].repeat(EW, 1).astype(np.float32)      # no visible bands in the gradient
    cl = noise(EH, EW, 3.0, seed, .22)
    m = np.clip(cl * .42 + .18, 0, 1)[..., None] * np.exp(-((up - .55) / .5) ** 2)[:, None, None]
    env = env * (1 - .5 * m) + m * lin(stops[1][1]) * .34
    if stars:
        r = np.random.default_rng(seed)
        for x, y, b in zip(r.integers(0, EW, stars), (r.random(stars) ** 1.0 * (EH - hor * .35)).astype(int), r.random(stars) ** 5):
            env[y, x] += .12 + 1.3 * b
        env = cv2.GaussianBlur(env, (0, 0), .7)
    h = (bank(EW, seed) * 20 + 3) * hor / 400
    bankmask = (np.arange(EH)[:, None] > EH - 1 - h[None]).astype(np.float32)
    bankmask = cv2.GaussianBlur(bankmask, (0, 0), .6)[..., None]
    env = env * (1 - bankmask) + lin("#0a141d") * bankmask
    g = Image.new("L", (EW, EH)); d = ImageDraw.Draw(g); ft = font(size)
    d.text((EW / 2, EH - base), text, font=ft, fill=255, anchor="ms")
    g = np.asarray(g, np.float32) / 255; tint = np.array(glow, np.float32)
    bloom = sum(cv2.GaussianBlur(g, (0, 0), s) * k for s, k in ((6, .16), (22, .15), (80, .17)))
    direct = env * (1 - g[..., None]) + (g * 2.6)[..., None] * np.array([1, .95, .87], np.float32) + bloom[..., None] * tint * .55
    soft = cv2.GaussianBlur(g, (0, 0), 3.2)
    mirror = env * (1 - soft[..., None]) + (soft * 2.7 + bloom * .8)[..., None] * tint
    mirror.astype(np.float32).tofile("/tmp/env.raw")
    sky = 1 - np.exp(-direct[EH - hor:, EW // 2 - W // 2:EW // 2 + W // 2] * 1.25)
    sky = sky ** (1 / 2.2) * 255 + np.random.default_rng(1).random((hor, W, 1)) - .5     # dither against banding
    sky = np.clip(sky + .5, 0, 255).astype(np.uint8)
    exe = "/tmp/water"
    subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp", str(HERE / "water.c"), "-o", exe, "-lm"], check=True)
    n = secs * fps
    p = subprocess.Popen([exe, "/tmp/env.raw", *map(str, (W, H, hor, EW, EH, n, 0 if STILL else -1, secs, .115))], stdout=subprocess.PIPE)
    frames = []
    for _ in range(1 if STILL else n):
        w = np.frombuffer(p.stdout.read(3 * W * (H - hor)), np.uint8).reshape(H - hor, W, 3)
        frames.append(Image.fromarray(np.vstack([sky, w])))
    p.wait()
    frames[0].save(f"/tmp/{name}.png")
    if not STILL:
        frames[0].save(OUT / f"{name}.webp", save_all=True, append_images=frames[1:], duration=round(1000 / fps), loop=0,
                       quality=quality, method=6, minimize_size=False)
        print(name, round((OUT / f"{name}.webp").stat().st_size / 1e6, 2), "MB")


DUSK = [(0, "#f0a878"), (.13, "#c98a86"), (.38, "#5d6f8c"), (.8, "#243d5c"), (1.6, "#0f2238"), (3, "#091624")]
NIGHT = [(0, "#35586b"), (.2, "#1f3d52"), (.7, "#11263a"), (1.6, "#0a1826"), (3, "#060f1a")]
if __name__ == "__main__":
    film("dusk", 1200, 636, 336, DUSK, "Junaid Ahmed", 150, 65, 8, 14, 5, quality=40)
    film("night", 1200, 424, 204, NIGHT, "Write to me", 92, 41, 8, 14, 9, stars=260, quality=40)
