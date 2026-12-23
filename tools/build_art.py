"""Draws every animated SVG in ../assets.

    npm i @fontsource/unbounded @fontsource/hanken-grotesk
    pip install fonttools brotli uharfbuzz
    python tools/build_art.py path/to/node_modules

Text is converted to outlines, because GitHub does not load web fonts inside images.
All motion is CSS, loops seamlessly, and stops for visitors who ask for reduced motion.
"""
import io, math, sys, pathlib
from xml.sax.saxutils import escape
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

NM = pathlib.Path(sys.argv[1]) / "@fontsource"
OUT = pathlib.Path(__file__).resolve().parent.parent / "assets"

DEEP, BLUE, LILAC, WHITE, GOLD = "#120b8f", "#1d14c9", "#a9a4ff", "#f4f2ff", "#ffb300"


class Face:
    def __init__(self, path):
        f = TTFont(path); f.flavor = None
        b = io.BytesIO(); f.save(b)
        self.gs, self.order = f.getGlyphSet(), f.getGlyphOrder()
        self.upm = f["head"].unitsPerEm
        self.hb = hb.Font(hb.Face(b.getvalue()))

    def run(self, s, size, x, y, anchor="start", track=0):
        buf = hb.Buffer(); buf.add_str(s); buf.guess_segment_properties(); hb.shape(self.hb, buf)
        k = size / self.upm
        w = sum(p.x_advance * k + track for p in buf.glyph_positions) - track
        x -= {"start": 0, "middle": w / 2, "end": w}[anchor]
        pen = SVGPathPen(self.gs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
        for i, p in zip(buf.glyph_infos, buf.glyph_positions):
            name = self.order[i.codepoint]
            assert name != ".notdef", s
            self.gs[name].draw(TransformPen(pen, (k, 0, 0, -k, x + p.x_offset * k, y)))
            x += p.x_advance * k + track
        return pen.getCommands(), w


BLACK = Face(NM / "unbounded/files/unbounded-latin-900-normal.woff2")
BOLD = Face(NM / "unbounded/files/unbounded-latin-800-normal.woff2")
TEXT = Face(NM / "hanken-grotesk/files/hanken-grotesk-latin-500-normal.woff2")
SEMI = Face(NM / "hanken-grotesk/files/hanken-grotesk-latin-600-normal.woff2")


def t(face, s, size, x, y, fill, anchor="start", track=0):
    return f'<path d="{face.run(s, size, x, y, anchor, track)[0]}" fill="{fill}"/>'


def save(name, w, h, label, css, body, bg=DEEP, r=18):
    (OUT / name).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">'
        f'<title>{escape(label)}</title><style>{css}'
        '@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>'
        f'<defs><clipPath id="c"><rect width="{w}" height="{h}" rx="{r}"/></clipPath></defs>'
        f'<g clip-path="url(#c)"><rect width="{w}" height="{h}" fill="{bg}"/>{body}</g></svg>\n')


def mix(a, b, k):
    a, b = ([int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (a, b))
    return "#" + "".join(f"{round(p + (q - p) * k):02x}" for p, q in zip(a, b))


# ---------------------------------------------------------------- hero
def hero():
    W, H, S, N = 1200, 640, 26, 16          # S: growth in stroke width per layer
    d = BLACK.run("JUNAID", 196, W / 2, 262, "middle")[0] + BLACK.run("AHMED", 196, W / 2, 452, "middle")[0]
    stops = [GOLD, "#ff7a3d", "#ff4f8b", "#a63dff", "#3a31ff"]
    def ramp(i):
        k = min(3.999, max(0, (i - 1) / 2.4))
        return mix(stops[int(k)], stops[int(k) + 1], k % 1)
    css, layers = "", ""
    for i in reversed(range(N)):
        a, b = (DEEP, DEEP) if i % 2 == 0 else (ramp(i), ramp(i + 2))
        css += f"@keyframes w{i}{{from{{stroke-width:{i*S}px;stroke:{a}}}to{{stroke-width:{(i+2)*S}px;stroke:{b}}}}}"
        layers += (f'<use href="#n" stroke-width="{(i+1)*S}" stroke="{a}" '
                   f'style="animation:w{i} 5s linear infinite"/>')
    body = (f'<defs><path id="n" d="{d}"/></defs>'
            f'<g fill="none" stroke-linejoin="round">{layers}</g><use href="#n" fill="{WHITE}"/>'
            f'<rect y="540" width="{W}" height="100" fill="{DEEP}"/>'
            + t(SEMI, "Causal machine learning and trustworthy AI", 34, 48, 602, WHITE)
            + t(SEMI, "Dhaka, Bangladesh", 34, W - 48, 602, LILAC, "end"))
    save("hero.svg", W, H, "Junaid Ahmed. Causal machine learning and trustworthy AI. Dhaka, Bangladesh.", css, body)


# ---------------------------------------------------------------- moire
def rings(n, step, sw, color):
    return "".join(f'<circle r="{step*(i+.5):.1f}" stroke-width="{sw}" stroke="{color}"/>' for i in range(n))


def moire():
    W, H = 1200, 520
    css = ("@keyframes ox{from{transform:translateX(-46px)}to{transform:translateX(46px)}}"
           "@keyframes oy{from{transform:translateY(-34px)}to{transform:translateY(34px)}}"
           ".x{animation:ox 11s cubic-bezier(.37,0,.63,1) infinite alternate}"
           ".y{animation:oy 7s cubic-bezier(.37,0,.63,1) infinite alternate}")
    body = (f'<defs><clipPath id="d"><circle cx="280" cy="260" r="410"/></clipPath></defs><g clip-path="url(#d)"><g transform="translate(280 260)" fill="none">{rings(52, 11, 4.6, WHITE)}'
            f'<g class="x"><g class="y">{rings(56, 11, 4.6, WHITE)}</g></g></g></g>')
    y = 142
    for s, c in (("Two sets of", WHITE), ("plain circles.", WHITE), ("The pattern is", GOLD), ("in neither.", GOLD)):
        body += t(BOLD, s, 43, 752, y, c); y += 56
    for i, s in enumerate(("Data does this too. I work on", "telling a real cause from a", "pattern that only looks like one.")):
        body += t(TEXT, s, 28, 752, 384 + i * 38, LILAC)
    save("moire.svg", W, H, "Two sets of plain circles. The pattern is in neither. Data does this too. "
         "I work on telling a real cause from a pattern that only looks like one.", css, body)


# ---------------------------------------------------------------- pendulum wave: one bob per paper
def papers():
    W, H, L, mid, amp = 1200, 560, 72, 210, 128
    step = (W - 2 * L) / 15
    css = f"@keyframes p{{from{{transform:translateY(-{amp}px)}}to{{transform:translateY({amp}px)}}}}.b{{animation:p 2s cubic-bezier(.37,0,.63,1) infinite alternate}}"
    body = ""
    for i in range(16):
        x, half = L + i * step, 72 / (2 * (12 + i))   # all sixteen realign every 72 s
        col = GOLD if i < 2 else WHITE
        body += f'<path d="M{x:.1f} {mid-amp}V{mid+amp}" stroke="#352cf0" stroke-width="3" stroke-linecap="round"/>'
        for g in (4, 3, 2, 1, 0):
            body += (f'<circle class="b" cx="{x:.1f}" cy="{mid}" r="{23-g*3.2:.1f}" fill="{mix(col, DEEP, g*.19)}" '
                     f'style="animation-duration:{half:.4f}s;animation-delay:{g*.075-9:.3f}s"/>')
    groups = [(0, 1, "2", "best paper", "awards", GOLD), (2, 10, "9", "more conference papers", "", WHITE),
              (11, 11, "1", "journal", "article", WHITE), (12, 14, "3", "under review", "", WHITE),
              (15, 15, "1", "book", "chapter", WHITE)]
    for a, b, n, l1, l2, c in groups:
        x0, x1 = L + a * step - 23, L + b * step + 23
        body += f'<path d="M{x0:.1f} 384H{x1:.1f}" stroke="{c}" stroke-width="4"/>'
        x, side = (x1, "end") if a == b else (x0, "start")
        body += t(BOLD, n, 52, x, 450, c, side) + t(SEMI, l1, 23, x, 488, c, side) + (t(SEMI, l2, 23, x, 515, c, side) if l2 else "")
    save("papers.svg", W, H, "Sixteen swinging dots, one for each paper: 2 best paper award winners, 9 more conference "
         "papers, 1 journal article, 3 manuscripts under review, 1 invited book chapter.", css, body)


# ---------------------------------------------------------------- project cards
CW, CH, BAND = 600, 400, 196


def card(name, title, lines, css, art, gold=False):
    bg, ink, sub = (GOLD, DEEP, DEEP) if gold else (DEEP, WHITE, LILAC)
    body = (f'<svg width="{CW}" height="{BAND}" viewBox="0 0 {CW} {BAND}">{art}</svg>' + t(BOLD, title, 36, 34, 262, ink)
            + "".join(t(TEXT, s, 25, 34, 312 + i * 35, sub) for i, s in enumerate(lines)))
    save(f"p-{name}.svg", CW, CH, f"{title}: {' '.join(lines)}", css, body, bg)


def sine(y, amp, lam, w):
    d, q = f"M{-lam} {y}", lam / 4
    for k in range(int((w + 2 * lam) / lam) + 1):
        d += f"c{.364*2*q:.1f} {-amp*1.333:.1f} {.636*2*q:.1f} {-amp*1.333:.1f} {2*q:.1f} 0" \
             f"c{.364*2*q:.1f} {amp*1.333:.1f} {.636*2*q:.1f} {amp*1.333:.1f} {2*q:.1f} 0"
    return d


def cards():
    # ReproHub: the same waves run twice, drifting in and out of agreement
    g = lambda c: "".join(f'<path d="{sine(y, 26, 200, CW)}" stroke="{c}"/>' for y in range(-10, 220, 15))
    card("reprohub", "ReproHub", ["Re-runs a paper's statistics on the raw", "data and checks if its claims hold up."],
         "@keyframes m{to{transform:translateX(200px)}}",
         f'<g fill="none" stroke-width="5"><g style="animation:m 9s linear infinite">{g("#4a42ff")}</g>'
         f'<g style="animation:m 14s linear infinite reverse">{g(WHITE)}</g></g>')
    # StatsPro: a wave travelling through a bell curve
    bars = ""
    for i in range(40):
        z = (i - 19.5) / 8.2; h = 14 + 158 * math.exp(-z * z / 2)
        bars += (f'<rect x="{6+i*14.8:.1f}" y="{(BAND-h)/2+6:.1f}" width="8" height="{h:.1f}" rx="4" fill="{mix("#5c54ff", WHITE, math.exp(-z*z/2))}" '
                 f'style="animation-delay:{-i*.16:.2f}s"/>')
    card("statspro", "StatsPro", ["Upload a CSV, get a full statistical report:", "ten tests, false discovery control, six models."],
         "@keyframes h{from{transform:scaleY(1)}to{transform:scaleY(.34)}}rect rect,svg svg rect{transform-box:fill-box;transform-origin:center;animation:h 1.6s cubic-bezier(.37,0,.63,1) infinite alternate}", bars)
    # RAG: everything narrows to one passage
    n = 14
    rr = "".join(f'<rect x="-420" y="-150" width="840" height="300" rx="60" fill="{BLUE if i%2 else "#3a31ff"}" '
                 f'style="animation:z{i} 7s linear infinite" transform="scale({.8**i:.4f})"/>' for i in range(n))
    kz = "".join(f"@keyframes z{i}{{from{{transform:scale({.8**i:.4f})}}to{{transform:scale({.8**(i+2):.4f})}}}}" for i in range(n))
    card("rag", "Smart RAG Chatbot", ["Answers from your documents and cites the", "exact passage. No source, no answer."], kz,
         f'<g transform="translate(300 98)">{rr}<circle r="13" fill="{GOLD}"/></g>')
    # Crime: ripples over a city grid
    dots = ""
    for r in range(8):
        for c in range(24):
            x, y = 14 + c * 25, 12 + r * 25
            dist = math.hypot(x - 410, y - 90)
            dots += f'<circle cx="{x}" cy="{y}" r="11" fill="{mix(GOLD, "#4a42ff", min(1, dist/230))}" style="animation-delay:{dist*.011-6:.2f}s"/>'
    card("crime", "Dhaka Crime Types", ["Fair classification when some classes are", "rare. Grew into a journal article."],
         "@keyframes d{from{transform:scale(.16)}to{transform:scale(1)}}circle{transform-box:fill-box;transform-origin:center;animation:d 1.5s cubic-bezier(.37,0,.63,1) infinite alternate}", dots)

    # Seamline: running stitches
    st = "".join(f'<path d="M-60 {12+i*19}H660" style="animation-duration:{5+3*abs(math.sin(i*1.1)):.2f}s;animation-direction:{"normal" if i%2 else "reverse"}"/>' for i in range(10))
    card("seamline", "Seamline", ["Resume builder in English and Bangla. Fits", "the job post, never invents experience."],
         "@keyframes s{to{stroke-dashoffset:-120px}}path[d$=H660]{animation:s 6s linear infinite}".replace("path[d$=H660]", ".st path"),
         f'<g class="st" stroke="{DEEP}" stroke-width="11" stroke-linecap="round" stroke-dasharray="44 16" fill="none">{st}</g>', True)
    # CASEFILE: two fans of light crossing
    fan = lambda k: "".join(f'<path d="M0 0L{700*math.cos(a):.1f} {700*math.sin(a):.1f}L{700*math.cos(a+math.pi/k):.1f} {700*math.sin(a+math.pi/k):.1f}Z"/>'
                            for a in (2 * math.pi * j / k for j in range(k)))
    card("casefile", "CASEFILE", ["A noir detective game. Find who lied, who", "was only wrong, and prove it."],
         "@keyframes r{to{transform:rotate(360deg)}}",
         f'<g fill="{DEEP}" fill-rule="evenodd"><g transform="translate(236 98)"><g style="animation:r 110s linear infinite">{fan(36)}</g></g></g>'
         f'<g fill="{GOLD}"><g transform="translate(364 98)"><g style="animation:r 110s linear infinite reverse">{fan(36)}</g></g></g>', True)
    # The Last Shop: awning
    aw = ""
    for row in range(4, -1, -1):
        y = row * 44 - 34
        for k in range(-3, 14):
            aw += (f'<path d="M{k*50} {y-20}h50v45a25 25 0 0 1-50 0Z" fill="{DEEP if (k+row)%2 else "#ffd98a"}" class="a{row%2}"/>')
    card("lastshop", "The Last Shop", ["Thirty days to save a nearly bankrupt corner", "shop. A management game with five endings."],
         "@keyframes a{from{transform:translateX(0)}to{transform:translateX(100px)}}.a0{animation:a 7s linear infinite}.a1{animation:a 7s linear infinite reverse}", aw, True)
    # Creative Hub: a turning rotorelief
    disc, r, ox = "", 250, 0
    for i in range(13):
        disc += f'<circle cx="{ox:.1f}" r="{r:.1f}" fill="{DEEP if i%2 == 0 else GOLD}"/>'
        r -= 19; ox += 11 if i < 6 else -11
    card("creative", "Creative Hub", ["182 Bengali poems, 12 stories and my songs,", "each genre with its own animated scene."],
         "@keyframes r{to{transform:rotate(360deg)}}",
         f'<rect width="600" height="196" fill="{GOLD}"/><g transform="translate(300 98)"><g style="animation:r 12s linear infinite">{disc}</g></g>', True)


# ---------------------------------------------------------------- closing spiral
def spiral():
    W, H, arms = 1200, 520, 5
    b = .30
    d = ""
    for a in range(arms):
        off = 2 * math.pi * a / arms
        def pt(th, o):
            r = 5 * math.exp(b * th); return f"{r*math.cos(th+o):.1f} {r*math.sin(th+o):.1f}"
        ths = [k * .08 for k in range(0, 244)]
        d += "M" + "L".join(pt(x, off) for x in ths) + "L" + "L".join(pt(x, off + math.pi / arms) for x in reversed(ths)) + "Z"
    body = (f'<g transform="translate(600 260)"><path d="{d}" fill="#3a31ff" style="animation:r 26s linear infinite"/></g>'
            f'<rect x="150" y="150" width="900" height="220" rx="110" fill="{DEEP}"/>'
            + t(BOLD, "Still looking? Write to me.", 45, 600, 252, WHITE, "middle")
            + t(SEMI, "junaidahmedrupok@gmail.com", 34, 600, 316, GOLD, "middle"))
    save("footer.svg", W, H, "Still looking? Write to me. junaidahmedrupok@gmail.com", "@keyframes r{to{transform:rotate(-360deg)}}", body)


hero(); moire(); papers(); cards(); spiral()
for f in sorted(OUT.glob("*.svg")):
    print(f.name, f.stat().st_size // 1024, "KB")
