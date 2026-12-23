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


# ---------------------------------------------------------------- the wheel that isn't there
def wheel():
    """Eight dots, each sliding on its own straight line, read as one rolling wheel. Every 18 s the lines appear."""
    W, H, R, n, half = 1200, 600, 236, 8, 2.4
    ease = "cubic-bezier(.3642,0,.6358,1)"
    css = (f"@keyframes s{{from{{transform:translateX(-{R}px)}}to{{transform:translateX({R}px)}}}}"
           f".s{{animation:s {half}s {ease} infinite alternate}}"
           "@keyframes on{0%,44%{opacity:0}50%,94%{opacity:1}100%{opacity:0}}"
           "@keyframes off{0%,42%{opacity:1}47%,96%{opacity:0}100%{opacity:1}}"
           ".on{animation:on 18s linear infinite}.off{opacity:0;animation:off 18s linear infinite}")
    lines = dots = ""
    for j in range(n):
        turn, lag = f'transform="rotate({180*j/n})"', f'style="animation-delay:{-half*j/n:.3f}s"'
        lines += f'<path {turn} d="M-{R} 0H{R}" stroke="{GOLD if j == 0 else "#5a52ff"}" stroke-width="{7 if j == 0 else 4}" stroke-linecap="round"/>'
        dots += f'<g {turn}><circle class="s" {lag} r="23" fill="{WHITE}"/></g>'
    dots += f'<g class="on"><circle class="s" r="23.5" fill="{GOLD}"/></g>'
    body = f'<g transform="translate(300 300)"><circle r="{R+30}" fill="{BLUE}"/><g class="on">{lines}</g>{dots}</g>'
    say = lambda rows, c: "".join(t(BOLD, r, 43, 632, 200 + i * 58, c) for i, r in enumerate(rows))
    body += f'<g class="off">{say(("You see a", "wheel rolling."), WHITE)}{t(TEXT, "Keep watching.", 26, 632, 326, LILAC)}</g>'
    why = "".join(t(SEMI if i == 2 else TEXT, r, 26, 632, 326 + i * 42, WHITE if i == 2 else LILAC) for i, r in enumerate(
        ("Your brain made it up in a moment.", "Machine learning models do this with data.", "I build the tests that catch them.")))
    body += f'<g class="on">{say(("There is no wheel.", "Only straight lines."), GOLD)}{why}</g>'
    save("wheel.svg", W, H, "Eight dots look like a rolling wheel, but each one only moves in a straight line. Your brain made the "
         "wheel up. Machine learning models do the same with data. I build the tests that catch them.", css, body)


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


# ---------------------------------------------------------------- motion aftereffect, then the ask
def spiral():
    W, H, cy, arms, b = 1200, 760, 320, 6, .30
    d = ""
    for a in range(arms):
        off = 2 * math.pi * a / arms
        def pt(th, o):
            r = 5 * math.exp(b * th); return f"{r*math.cos(th+o):.1f} {r*math.sin(th+o):.1f}"
        ths = [k * .08 for k in range(0, 250)]
        d += "M" + "L".join(pt(x, off) for x in ths) + "L" + "L".join(pt(x, off + math.pi / arms) for x in reversed(ths)) + "Z"
    body = (f'<g transform="translate(600 {cy})"><path d="{d}" fill="{LILAC}" style="animation:r 9s linear infinite"/>'
            f'<circle r="26" fill="{DEEP}"/><circle r="13" fill="{GOLD}"/></g>'
            f'<rect y="640" width="{W}" height="120" fill="{DEEP}"/>'
            + t(BOLD, "Stare at the gold dot for 20 seconds.", 31, 600, 692, WHITE, "middle")
            + t(BOLD, "Then look at your hand.", 31, 600, 735, GOLD, "middle"))
    save("spiral.svg", W, H, "A turning spiral. Stare at the gold dot for 20 seconds, then look at your hand.",
         "@keyframes r{to{transform:rotate(-360deg)}}", body)


def contact():                              # deliberately still: the only panel that does not move
    W, H = 1200, 440
    save("contact.svg", W, H, "Your eyes were fooled twice. Your model shouldn't be. junaidahmedrupok@gmail.com", "",
         t(BOLD, "Your eyes were fooled twice.", 54, 600, 128, DEEP, "middle")
         + t(BOLD, "Your model shouldn't be.", 54, 600, 200, DEEP, "middle")
         + f'<rect x="270" y="268" width="660" height="100" rx="50" fill="{DEEP}"/>'
         + t(SEMI, "junaidahmedrupok@gmail.com", 38, 600, 331, WHITE, "middle"), GOLD)


hero(); wheel(); papers(); cards(); spiral(); contact()
for f in sorted(OUT.glob("*.svg")):
    print(f.name, f.stat().st_size // 1024, "KB")
