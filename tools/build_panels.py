"""Animated SVG panels and project cards for the README.
npm i @fontsource/michroma @fontsource/hanken-grotesk @fontsource/jetbrains-mono
pip install fonttools brotli uharfbuzz ; python tools/build_panels.py path/to/node_modules"""
import io, math, pathlib, random, sys
from xml.sax.saxutils import escape
import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

NM = pathlib.Path(sys.argv[1]) / "@fontsource"
OUT = pathlib.Path(__file__).resolve().parent.parent / "assets"; OUT.mkdir(exist_ok=True)
BG, PANEL, LINE, BLUE, ICE, HOT, TEXT, SOFT = "#0d1117", "#0e1624", "#22365a", "#3f7cff", "#8fdcff", "#ffc06a", "#f0f8ff", "#a9bdd8"


class Face:
    def __init__(self, p):
        f = TTFont(NM / p); f.flavor = None; b = io.BytesIO(); f.save(b)
        self.gs, self.order, self.upm = f.getGlyphSet(), f.getGlyphOrder(), f["head"].unitsPerEm
        self.hb = hb.Font(hb.Face(b.getvalue()))

    def __call__(self, s, size, x, y, fill, anchor="start", track=0, liga=True):
        buf = hb.Buffer(); buf.add_str(s); buf.guess_segment_properties(); hb.shape(self.hb, buf, {"liga": liga, "calt": liga})
        k = size / self.upm; self.w = sum(p.x_advance * k + track for p in buf.glyph_positions) - track
        x -= {"start": 0, "middle": self.w / 2, "end": self.w}[anchor]
        pen = SVGPathPen(self.gs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
        for i, p in zip(buf.glyph_infos, buf.glyph_positions):
            self.gs[self.order[i.codepoint]].draw(TransformPen(pen, (k, 0, 0, -k, x, y))); x += p.x_advance * k + track
        return f'<path d="{pen.getCommands()}" fill="{fill}"/>'


WIDE = Face("michroma/files/michroma-latin-400-normal.woff2")
BODY = Face("hanken-grotesk/files/hanken-grotesk-latin-500-normal.woff2")
MONO = Face("jetbrains-mono/files/jetbrains-mono-latin-500-normal.woff2")


def save(name, w, h, label, css, body, page=None):
    bg = f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="16" fill="{PANEL}" stroke="{LINE}" stroke-width="2"/>' if not page else f'<rect width="{w}" height="{h}" fill="{page}"/>'
    (OUT / name).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img"><title>{escape(label)}</title>'
        f'<style>{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>'
        f'<defs><filter id="g" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="5"/></filter>'
        f'<radialGradient id="o"><stop offset="0" stop-color="{BLUE}" stop-opacity=".38"/><stop offset="1" stop-color="{BLUE}" stop-opacity="0"/></radialGradient></defs>{bg}{body}</svg>\n')


def typing(name="typing.svg", bg=BG, ink=TEXT, cur=HOT):
    W, H, S, T = 1200, 92, 33, 5
    says = ["I build AI that knows why, not just what.", "Causal machine learning.", "Fairness you can audit.", "Uncertainty you can trust."]
    css, body, tot = "@keyframes k{50%{opacity:0}}.k{animation:k 1s steps(1) infinite}", "", T * len(says)
    for i, s in enumerate(says):
        path = MONO(s, S, W / 2, 57, ink, "middle", liga=False); w = MONO.w; x = (W - w) / 2; n = len(s)
        p = lambda sec: f"{100*(i*T+sec)/tot:.3f}%"
        # a cover the colour of the page slides off to type and back on to erase
        css += (f"@keyframes c{i}{{0%,{p(0.01)}{{transform:translateX(0);animation-timing-function:steps({n})}}{p(1.9)}{{transform:translateX({w:.1f}px);animation-timing-function:linear}}"
                f"{p(4.2)}{{transform:translateX({w:.1f}px);animation-timing-function:steps({n})}}{p(4.9)},100%{{transform:translateX(0)}}}}"
                f"@keyframes v{i}{{0%{{opacity:{int(i==0)}}}{'' if i==0 else p(-.001)+'{opacity:0}'}{p(0)}{{opacity:1}}{p(4.95)}{{opacity:1}}{p(4.96)},100%{{opacity:0}}}}"
                f".c{i}{{animation:c{i} {tot}s infinite;transform:translateX({w if i==0 else 0:.1f}px)}}.v{i}{{animation:v{i} {tot}s infinite;opacity:{int(i==0)}}}")
        body += f'<g class="v{i}">{path}<g class="c{i}"><rect x="{x-1:.1f}" y="10" width="{w+30:.1f}" height="70" fill="{bg}"/><rect class="k" x="{x+3:.1f}" y="27" width="15" height="38" fill="{cur}"/></g></g>'
    save(name, W, H, " ".join(says), css, body, page=bg)


def papers():
    W, H, cy = 1200, 300, 118
    items = [("2", "best paper", "awards"), ("11", "conference", "papers"), ("1", "journal", "article"), ("1", "invited", "book chapter"), ("3", "manuscripts", "under review")]
    xs = [140 + i * 230 for i in range(5)]
    css = ("@keyframes f{to{stroke-dashoffset:-1000}}.f{animation:f 5s linear infinite}"
           "@keyframes p{0%{transform:scale(1);opacity:.9}70%,100%{transform:scale(1.55);opacity:0}}.p{transform-box:fill-box;transform-origin:center;animation:p 5s ease-out infinite}")
    path = f"M-40 {cy}H1240"
    body = (f'<path d="{path}" stroke="{LINE}" stroke-width="3"/>'
            f'<g fill="none" stroke="{HOT}" stroke-linecap="round" stroke-dasharray="70 930"><path class="f" d="{path}" stroke-width="9" opacity=".5" filter="url(#g)" pathLength="1000"/>'
            f'<path class="f" d="{path}" stroke-width="4" pathLength="1000"/></g>')
    for i, (x, (n, a, b)) in enumerate(zip(xs, items)):
        c = HOT if i == 0 else ICE
        body += (f'<circle class="p" cx="{x}" cy="{cy}" r="62" fill="none" stroke="{c}" stroke-width="3" opacity="0" style="animation-delay:{(x+40)/1280*5-5+.2:.2f}s"/>'
                 f'<circle cx="{x}" cy="{cy}" r="92" fill="url(#o)"/><circle cx="{x}" cy="{cy}" r="62" fill="{PANEL}" stroke="{c}" stroke-width="3"/>'
                 + WIDE(n, 46, x, cy + 17, c if i == 0 else TEXT, "middle") + BODY(a, 25, x, 228, SOFT, "middle") + BODY(b, 25, x, 260, SOFT, "middle"))
    save("papers.svg", W, H, "2 best paper awards, 11 conference papers, 1 journal article, 1 invited book chapter, 3 manuscripts under review", css, body)


def card(name, title, lines, css, art):
    body = (f'<svg x="2" y="2" width="596" height="190" viewBox="0 0 596 190">{art}</svg>' + WIDE(title, 28, 32, 246, TEXT)
            + "".join(BODY(s, 25, 32, 292 + i * 34, SOFT) for i, s in enumerate(lines)))
    save(f"{name}.svg", 600, 354, f"{title}: {' '.join(lines)}", css, body)


def cards():
    f = lambda x: 95 - 46 * math.sin(x / 41) * math.sin(x / 113 + .6) - 16 * math.sin(x / 17)
    d = "M" + "L".join(f"{x} {f(x):.1f}" for x in range(-6, 606, 4))
    grid = "".join(f'<path d="M0 {y}H596" stroke="{LINE}" opacity=".5"/>' for y in range(23, 190, 36))
    card("reprohub", "ReproHub", ["Re-runs a paper's statistics on the raw", "data and checks if its claims hold up."],
         "@keyframes d{0%{stroke-dashoffset:1000}60%,88%{stroke-dashoffset:0;opacity:1}100%{stroke-dashoffset:0;opacity:0}}.d{stroke-dasharray:1000;animation:d 7s ease-in-out infinite}",
         f'{grid}<g fill="none"><path d="{d}" stroke="{BLUE}" stroke-width="3" stroke-dasharray="3 9" stroke-linecap="round"/><path class="d" pathLength="1000" d="{d}" stroke="{HOT}" stroke-width="9" opacity=".45" filter="url(#g)"/>'
         f'<path class="d" pathLength="1000" d="{d}" stroke="{HOT}" stroke-width="3.5"/></g>')
    bars, n = "", 34
    for i in range(n):
        z = (i - (n - 1) / 2) / 6.6; h = 8 + 142 * math.exp(-z * z / 2)
        bars += f'<rect class="b" x="{14+i*16.8:.1f}" y="{172-h:.1f}" width="10" height="{h:.1f}" rx="3" style="animation-delay:{i*.085-5:.2f}s"/>'
    card("statspro", "StatsPro", ["Turns a data file into a full statistical", "report: ten tests, six models."],
         f"@keyframes b{{0%{{fill:{HOT}}}25%{{fill:{ICE}}}60%,100%{{fill:{BLUE}}}}}.b{{fill:{BLUE};animation:b 5s linear infinite}}", bars)
    random.seed(8); links = ""
    for i in range(7):
        y = 22 + i * 24.5; hot = i == 4; c = HOT if hot else BLUE; de = i * .55
        links += (f'<rect x="38" y="{y-8:.1f}" width="{70+random.random()*70:.0f}" height="15" rx="4" fill="{c}" opacity="{1 if hot else .55}"/>'
                  f'<path d="M190 {y:.1f}C290 {y:.1f} 300 95 388 95" fill="none" stroke="{c}" stroke-width="{3 if hot else 1.6}" opacity="{.9 if hot else .5}"/>'
                  f'<path class="q" pathLength="100" d="M190 {y:.1f}C290 {y:.1f} 300 95 388 95" fill="none" stroke="{HOT if hot else ICE}" stroke-width="5" stroke-linecap="round" style="animation-delay:-{de:.2f}s"/>')
    card("rag", "Smart RAG Chatbot", ["Answers from your documents and cites the", "exact passage. No source, no answer."],
         "@keyframes q{to{stroke-dashoffset:-108}}.q{stroke-dasharray:8 100;animation:q 3.85s linear infinite}@keyframes u{0%,100%{opacity:.35}50%{opacity:1}}.u{animation:u 3.85s ease-in-out infinite}",
         f'{links}<circle class="u" cx="425" cy="95" r="80" fill="url(#o)"/><circle cx="425" cy="95" r="36" fill="{PANEL}" stroke="{ICE}" stroke-width="3"/><path d="M412 95l10 10 18-20" fill="none" stroke="{HOT}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>'
         f'<path d="M462 95H520" stroke="{ICE}" stroke-width="3"/><rect x="520" y="70" width="46" height="50" rx="8" fill="none" stroke="{ICE}" stroke-width="3"/><path d="M531 86h24M531 96h24M531 106h14" stroke="{HOT}" stroke-width="3"/>')
    dots = ""
    for a in range(7):
        for b in range(21):
            x, y = 18 + b * 28, 11 + a * 28; m = min(math.hypot(x - 170, y - 70), math.hypot(x - 440, y - 120))
            c = HOT if m < 38 else ICE if m < 85 else BLUE
            dots += f'<rect class="m" x="{x-9}" y="{y-9}" width="18" height="18" rx="4" fill="{c}" style="animation-delay:{m*.016-6:.2f}s"/>'
    card("crime", "Dhaka Crime Types", ["Fair classification when some classes are", "rare. Grew into a journal article."],
         "@keyframes m{0%,100%{opacity:.18}35%{opacity:1}}.m{opacity:.6;animation:m 4s ease-in-out infinite}", dots)


def shots():                                         # real screenshots in the same frame
    import base64
    from PIL import Image
    src = pathlib.Path(sys.argv[2])
    for f, name, title, lines in (("ch.png", "creative-hub", "Creative Hub", ["182 Bengali poems, 12 stories", "and my own songs."]),
                                  ("menu.jpg", "casefile", "CASEFILE", ["A detective game. Find who lied", "and who was only wrong."]),
                                  ("open.jpg", "last-shop", "The Last Shop", ["A management game. Thirty days", "to save a corner shop."]),
                                  ("templates-gallery.png", "seamline", "Seamline", ["A resume builder in English and", "Bangla. Never invents experience."])):
        m = Image.open(src / f).convert("RGB"); w = m.width; m = m.crop((0, 0, w, min(m.height, int(w * .56)))).resize((900, 504), Image.LANCZOS)
        b = io.BytesIO(); m.save(b, "JPEG", quality=80)
        body = (f'<defs><clipPath id="c"><path d="M2 338V18A16 16 0 0 1 18 2H582A16 16 0 0 1 598 18V338Z"/></clipPath><linearGradient id="s"><stop offset="0" stop-color="{ICE}" stop-opacity="0"/><stop offset=".5" stop-color="{ICE}" stop-opacity=".30"/><stop offset="1" stop-color="{ICE}" stop-opacity="0"/></linearGradient></defs>'
                f'<g clip-path="url(#c)"><image href="data:image/jpeg;base64,{base64.b64encode(b.getvalue()).decode()}" x="2" y="2" width="596" height="336" preserveAspectRatio="xMidYMid slice"/>'
                f'<rect class="s" x="-200" y="2" width="180" height="336" fill="url(#s)"/></g><path d="M2 338H598" stroke="{LINE}" stroke-width="2"/>'
                + WIDE(title, 28, 32, 390, TEXT) + "".join(BODY(s, 25, 32, 434 + i * 34, SOFT) for i, s in enumerate(lines)))
        save(f"{name}.svg", 600, 494, f"{title}: {' '.join(lines)}", "@keyframes s{0%,55%{transform:translateX(0)}100%{transform:translateX(820px)}}.s{animation:s 7s ease-in-out infinite}", body)


typing(); typing("typing-light.svg", "#ffffff", "#12305f", "#e08a1e"); papers(); cards(); shots()
