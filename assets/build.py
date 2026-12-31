"""Draw the profile README in the website's type. Text becomes outlines, so it renders the same everywhere.

uv run --with uharfbuzz --with fonttools --with brotli assets/build.py <path to host-grotesk.woff2>
"""
import io, pathlib, sys
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

OUT = pathlib.Path(__file__).parent
f = instantiateVariableFont(TTFont(sys.argv[1]), {"wght": 400}); f.flavor = None
buf = io.BytesIO(); f.save(buf)
font = hb.Font(hb.Face(buf.getvalue())); UPM = font.face.upem

def shape(s):
    b = hb.Buffer(); b.add_str(s); b.guess_segment_properties(); hb.shape(font, b)
    return list(zip(b.glyph_infos, b.glyph_positions))

def width(s, z, ls): return sum(p.x_advance for _, p in shape(s)) * z / UPM + ls * z * len(s)

def wrap(s, z, w, ls):
    lines, cur = [], ""
    for word in s.split():
        n = f"{cur} {word}".strip()
        if cur and width(n, z, ls) > w: lines.append(cur); cur = word
        else: cur = n
    return lines + [cur]

def draw(s, x, y, z, ls):
    out, k = [], z / UPM
    for i, p in shape(s):
        path = []
        def r(v): return f"{v:.0f}"
        funcs = hb.DrawFuncs()
        funcs.set_move_to_func(lambda a, b, c: path.append(f"M{r(a)} {r(b)}"))
        funcs.set_line_to_func(lambda a, b, c: path.append(f"L{r(a)} {r(b)}"))
        funcs.set_quadratic_to_func(lambda a, b, c, d, e: path.append(f"Q{r(a)} {r(b)} {r(c)} {r(d)}"))
        funcs.set_cubic_to_func(lambda a, b, c, d, e, g, h: path.append(f"C{r(a)} {r(b)} {r(c)} {r(d)} {r(e)} {r(g)}"))
        funcs.set_close_path_func(lambda c: path.append("Z"))
        font.draw_glyph(i.codepoint, funcs)
        if path: out.append(f'<path transform="translate({x + p.x_offset * k:.2f} {y:.2f}) scale({k:.5f} {-k:.5f})" d="{"".join(path)}"/>')
        x += p.x_advance * k + ls * z
    return "".join(out)

BIG, TXT = -.024, 0
def block(s, x, y, w, z, ls, lh, ink):
    g = []
    for line in wrap(s, z, w, ls):
        g.append(draw(line, x, y, z, ls)); y += lh
    return f'<g fill="{ink}">{"".join(g)}</g>', y

def save(name, W, H, body, alt):
    (OUT / f"{name}.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H:.0f}" role="img"><title>{alt}</title>{"".join(body)}</svg>\n')

HEAD = ("Mechanistic interpretability of language models.", "Computer science at Waterloo. Previously Shopify.")
MAIN = {
 "halt": ("The Halt Vector", "A single direction controls how long a 7B reasoning model thinks. Trained into the weights from 24 problems, without RL, it cuts thinking by 20–24% at held accuracy.", "COLM 2026 workshop, Spotlight. First author"),
 "truth": ("The Truth Was Never Gone", "On a model trained to lie in a controlled game, a truth probe scores 0.006 AUROC, as if the truth were gone. It isn’t: refitted on mixed contexts, a probe scores 1.000 on the same held-out activations.", "arXiv 2026. Sole author"),
}
MINOR = {
 "carcinoma": ("Carcinoma Detection in Histopathology Images", "IEEE CCECE 2025. Sole author"),
 "radar": ("Human Action Detection Using mmWave Radar", "JCVIS 2024. First author"),
}
for mode, ink, dim in (("light", "#1f2328", "#66707b"), ("dark", "#f0f6fc", "#8b949e")):
    for size, W in (("", 830), ("-phone", 380)):
        wide = not size; n = f"-{mode}{size}"
        z, lh = (29, 36) if wide else (25, 31)
        a, y = block(HEAD[0], 0, z, W, z, BIG, lh, ink); b, y = block(HEAD[1], 0, y, W, z, BIG, lh, dim)
        save("head" + n, W, y - lh + (52 if wide else 40), [a, b], " ".join(HEAD))
        for k, (t, d, v) in MAIN.items():
            z = 29 if wide else 25
            a, y = block(t, 0, 30, W, z, BIG, 32, ink)
            x, w, y = (372, W - 372, 26) if wide else (0, W, y + 1)
            b, y = block(d, x, y, w, 16, TXT, 24, ink); c, y = block(v, x, y + 4, w, 16, TXT, 24, dim)
            save(k + n, W, y + (10 if wide else 14), [a, b, c], f"{t}. {d} {v}.")
        for k, (t, v) in MINOR.items():
            a, y = block(t, 0, 20, 352 if wide else W, 16, TXT, 24, ink)
            b, y2 = block(v, 372 if wide else 0, 20 if wide else y, W, 16, TXT, 24, dim)
            save(k + n, W, max(y, y2) - 4 + (0 if wide else 10), [a, b], f"{t}. {v}.")
