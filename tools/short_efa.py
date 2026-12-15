"""Render a vertical Short (1080x1920, 30 fps) in The Elite Finance Academy theme: black and gold, animated.

Same scene format as tools/short.py (see tools/scenes/efa-*.json):
  {"duration": 15, "seed": 7, "elements": [ {kind, text, y, size, in, out, ...}, ... ]}
kinds:
  text   bold (default) = serif headline in ivory; "bold": false = sans body in muted ivory;
         "color": "vio" or "kick": true = small gold kicker with letter-spacing and an animated gold rule;
         "color": "gold1" + "pill": true = gold pill (call to action)
  gold   big serif number/keyword with a gold gradient, pop-in and shimmer; optional "count": [from, to, "fmt"]
  logo   Elite Finance Academy emblem + wordmark
Every line is shrunk automatically to fit 960 px. Scene changes (the "out" times) get a gold light sweep.
Usage: python3 tools/short_efa.py scene.json out.mp4
"""
import json, math, os, random, subprocess, sys, zlib
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

W, H, FPS = 1080, 1920, 30
GF = '/usr/share/fonts/truetype/google-fonts/'
SERIF = GF + 'ofl/cardo/Cardo-Bold.ttf'
SANS = GF + 'Poppins-Regular.ttf'
SANS_M = GF + 'Poppins-Medium.ttf'
SANS_B = GF + 'Poppins-Bold.ttf'
for p in (SERIF, SANS, SANS_M, SANS_B):
    if not os.path.isfile(p):
        raise SystemExit(f'missing font {p}')

BG = (9, 9, 9)
IVORY = (244, 240, 232)
MUTE = (176, 170, 160)
GOLD_L = (230, 207, 154)
GOLD = (201, 164, 92)
GOLD_GRAD = [(246, 232, 190), (214, 178, 104), (156, 122, 60)]
MAXW = 960
_F = {}


def font(path, size):
    k = (path, size)
    if k not in _F:
        _F[k] = ImageFont.truetype(path, size)
    return _F[k]


def ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def ease_back(t):
    t = max(0.0, min(1.0, t))
    c = 1.9
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2


# ---------------------------------------------------------------- background
def build_background(seed):
    rnd = random.Random(seed)
    base = Image.new('RGB', (W, H), BG)
    glow = Image.new('L', (W, H), 0)
    g = ImageDraw.Draw(glow)
    g.ellipse((W * .35, -H * .25, W * 1.45, H * .42), fill=95)
    g.ellipse((-W * .6, H * .62, W * .55, H * 1.25), fill=45)
    glow = glow.filter(ImageFilter.GaussianBlur(220))
    base.paste(GOLD, (0, 0), glow.point(lambda v: int(v * .85)))
    # fine grid
    d = ImageDraw.Draw(base)
    for y in range(160, H, 160):
        d.line([(0, y), (W, y)], fill=(22, 20, 16))
    # wide strip of faint gold candles that scrolls slowly
    sw = W * 3
    strip = Image.new('RGBA', (sw, H), (0, 0, 0, 0))
    s = ImageDraw.Draw(strip)
    price, x = H * .62, 20
    while x < sw - 30:
        o = price
        c = o + rnd.uniform(-60, 64)
        c = min(max(c, H * .38), H * .86)
        hi, lo = min(o, c) - rnd.uniform(8, 40), max(o, c) + rnd.uniform(8, 40)
        up = c < o
        col = (201, 164, 92, 72) if up else (130, 104, 64, 52)
        s.line([(x + 9, hi), (x + 9, lo)], fill=col, width=3)
        s.rectangle([x, min(o, c), x + 18, max(o, c)], fill=col)
        price, x = c, x + 36
    # vignette
    vig = Image.new('L', (W, H), 0)
    ImageDraw.Draw(vig).rectangle([0, 0, W, H], fill=0)
    edge = Image.new('L', (W, H), 255)
    ImageDraw.Draw(edge).rounded_rectangle([60, 60, W - 60, H - 60], radius=220, fill=0)
    vig = edge.filter(ImageFilter.GaussianBlur(120)).point(lambda v: int(v * .7))
    return base, strip, vig


def particles(seed, n=46):
    rnd = random.Random(seed + 1)
    return [(rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(14, 46), rnd.uniform(1.2, 3.4), rnd.uniform(0, 6.28)) for _ in range(n)]


# ---------------------------------------------------------------- sprites
def fit(path, size, text, maxw, spacing=0):
    while size > 18:
        f = font(path, size)
        w = f.getlength(text) + spacing * max(0, len(text) - 1)
        if w <= maxw:
            return f, size
        size -= 2
    return font(path, size), size


def draw_spaced(d, xy, text, f, fill, spacing):
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=f, fill=fill)
        x += f.getlength(ch) + spacing


def gradient_fill(mask, stops):
    w, h = mask.size
    gr = Image.new('RGB', (w, h))
    gd = ImageDraw.Draw(gr)
    bb = mask.getbbox() or (0, 0, w, h)
    top, bot = bb[1], max(bb[1] + 1, bb[3])
    for y in range(h):
        t = min(1, max(0, (y - top) / (bot - top)))
        if t < .5:
            a, b, u = stops[0], stops[1], t * 2
        else:
            a, b, u = stops[1], stops[2], (t - .5) * 2
        gd.line([(0, y), (w, y)], fill=tuple(int(a[i] + (b[i] - a[i]) * u) for i in range(3)))
    out = gr.convert('RGBA')
    out.putalpha(mask)
    return out


def sprite_text(el):
    txt = el['text']
    kick = el.get('kick') or el.get('color') == 'vio'
    pill = el.get('pill')
    if kick:
        f, _ = fit(SANS_M, int(el['size'] * .72), txt.upper(), MAXW, spacing=6)
        txt = txt.upper()
        w = int(f.getlength(txt) + 6 * (len(txt) - 1)) + 4
        h = int(f.size * 1.5) + 22
        im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        draw_spaced(d, (2, 0), txt, f, GOLD_L + (255,), 6)
        return im, 'kick'
    if pill:
        f, _ = fit(SANS_M, el['size'], txt, MAXW - 90)
        tw = f.getlength(txt)
        pad, h = 44, int(f.size * 1.9)
        w = int(tw + pad * 2)
        im = Image.new('RGBA', (w + 8, h + 8), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([4, 4, w + 3, h + 3], radius=h // 2, fill=(28, 23, 12, 235), outline=GOLD + (255,), width=3)
        d.text(((w + 8) / 2, (h + 8) / 2), txt, font=f, fill=GOLD_L + (255,), anchor='mm')
        return im, 'pill'
    if el.get('bold', True):
        f, _ = fit(SERIF, int(el['size'] * 1.12), txt, MAXW)
        col = IVORY
    else:
        f, _ = fit(SANS, el['size'], txt, MAXW)
        col = MUTE
    if el.get('color') == 'gold1':
        col = GOLD_L
    bb = f.getbbox(txt, anchor='mm')
    w, h = bb[2] - bb[0] + 8, bb[3] - bb[1] + 12
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((w / 2, h / 2), txt, font=f, fill=col + (255,), anchor='mm')
    return im, 'text'


def sprite_gold(txt, size):
    f, _ = fit(SERIF, int(size * 1.08), txt, MAXW)
    bb = f.getbbox(txt, anchor='mm')
    pad = 40
    w, h = bb[2] - bb[0] + pad * 2, bb[3] - bb[1] + pad * 2
    m = Image.new('L', (w, h), 0)
    ImageDraw.Draw(m).text((w / 2, h / 2), txt, font=f, fill=255, anchor='mm')
    body = gradient_fill(m, GOLD_GRAD)
    glow = m.filter(ImageFilter.GaussianBlur(22)).point(lambda v: int(v * .5))
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    g = Image.new('RGBA', (w, h), (214, 170, 80, 0))
    g.putalpha(glow)
    out.alpha_composite(g)
    out.alpha_composite(body)
    return out, m


def sprite_logo(s=1.0):
    r = int(62 * s)
    fe = font(SERIF, int(54 * s))
    fw, _ = fit(SANS_M, int(26 * s), 'THE ELITE FINANCE ACADEMY', MAXW, spacing=int(7 * s))
    txt = 'THE ELITE FINANCE ACADEMY'
    ww = int(fw.getlength(txt) + 7 * s * (len(txt) - 1))
    w = max(ww, 2 * r) + 20
    h = 2 * r + int(70 * s)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = w // 2
    d.ellipse([cx - r, 4, cx + r, 4 + 2 * r], outline=GOLD + (255,), width=max(2, int(3 * s)))
    d.ellipse([cx - r + int(9 * s), 4 + int(9 * s), cx + r - int(9 * s), 4 + 2 * r - int(9 * s)], outline=GOLD + (120,), width=1)
    d.text((cx, 4 + r + int(4 * s)), 'EFA', font=fe, fill=GOLD_L + (255,), anchor='mm')
    draw_spaced(d, ((w - ww) / 2, 2 * r + int(28 * s)), txt, fw, GOLD_L + (255,), int(7 * s))
    return im


def with_alpha(im, a):
    if a >= .999:
        return im
    im = im.copy()
    im.putalpha(im.getchannel('A').point(lambda v: int(v * a)))
    return im


# ---------------------------------------------------------------- render
def audio_args(spec, out):
    """Original soundtrack + synced sound effects (tools/audio_efa.py); "music": "<file>.wav" forces a track."""
    m = spec.get('music')
    if m and m.endswith('.wav'):
        here = os.path.dirname(os.path.abspath(__file__))
        path = m if os.path.isfile(m) else os.path.join(here, 'music', m)
        return ['-i', path, '-filter:a', f"volume=0.6,afade=t=out:st={spec['duration'] - 1.2}:d=1.2"]
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import audio_efa
    wav = out + '.audio.wav'
    audio_efa.write_wav(audio_efa.soundtrack(spec), wav)
    return ['-i', wav]


def render(spec, out):
    dur = spec['duration']
    seed = spec.get('seed', 7)
    base, strip, vig = build_background(seed)
    parts = particles(seed)
    els = spec['elements']
    cuts = sorted({round(e['out'], 2) for e in els if e.get('out', dur + 1) < dur})
    cache = {}
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                           '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', *audio_args(spec, out), '-shortest',
                           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p',
                           '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    n = int(dur * FPS)
    for i in range(n):
        t = i / FPS
        fr = base.copy().convert('RGBA')
        # scrolling candles + gentle breathing glow
        off = int((t * 38) % (strip.width - W))
        fr.alpha_composite(strip.crop((off, 0, off + W, H)))
        d = ImageDraw.Draw(fr)
        for (px, py, sp, sz, ph) in parts:
            y = (py - t * sp) % H
            a = int(70 + 60 * math.sin(t * 2.2 + ph))
            d.ellipse([px - sz, y - sz, px + sz, y + sz], fill=(230, 200, 130, max(0, a)))
        black = Image.new('RGBA', (W, H), (0, 0, 0, 255))
        fr.paste(black, (0, 0), vig)
        # elements
        for k, el in enumerate(els):
            a0, a1 = el['in'], el.get('out', dur + 1)
            if not (a0 <= t < a1):
                continue
            pin = (t - a0)
            fade_out = ease_out((a1 - t) / 0.28) if a1 <= dur else 1.0
            kind = el['kind']
            cx, cy = el.get('x', W // 2), el['y']
            if kind == 'gold':
                txt = el['text']
                if 'count' in el:
                    c0, c1, fmt = el['count']
                    txt = fmt.format(c0 + (c1 - c0) * ease_out(pin / 1.1))
                key = ('g', txt, el['size'])
                if key not in cache:
                    cache[key] = sprite_gold(txt, el['size'])
                spr, m = cache[key]
                sc = 0.55 + 0.45 * ease_back(pin / 0.5)
                alpha = min(1, pin / 0.18) * fade_out
                # shimmer band
                ph = (pin - 0.6) % 2.6
                if pin > 0.6 and ph < 0.7:
                    spr = spr.copy()
                    w, h = spr.size
                    band = Image.new('L', (w, h), 0)
                    bx = -w * .3 + (w * 1.6) * (ph / 0.7)
                    ImageDraw.Draw(band).polygon([(bx, 0), (bx + w * .12, 0), (bx + w * .12 - h * .5, h), (bx - h * .5, h)], fill=190)
                    band = ImageChops.multiply(band.filter(ImageFilter.GaussianBlur(10)), m)
                    spr.paste((255, 250, 228), (0, 0), band)
            elif kind == 'logo':
                key = ('l', el.get('s', 1.0))
                if key not in cache:
                    cache[key] = sprite_logo(el.get('s', 1.0))
                spr = cache[key]
                sc = 0.8 + 0.2 * ease_back(pin / 0.55)
                alpha = min(1, pin / 0.3) * fade_out
            else:
                key = ('t', k)
                if key not in cache:
                    cache[key] = sprite_text(el)
                spr, style = cache[key]
                sc = 1.0
                alpha = ease_out(pin / 0.35) * fade_out
                if style == 'kick':
                    # wipe from left + gold rule drawn under it
                    w, h = spr.size
                    p = ease_out(pin / 0.55)
                    spr = spr.copy()
                    ImageDraw.Draw(spr).line([(2, h - 6), (2 + (w - 4) * p, h - 6)], fill=GOLD + (255,), width=3)
                    cut = Image.new('L', (w, h), 0)
                    ImageDraw.Draw(cut).rectangle([0, 0, int(w * p), h], fill=255)
                    spr.putalpha(ImageChops.multiply(spr.getchannel('A'), cut))
                elif style == 'pill':
                    sc = 0.85 + 0.15 * ease_back(pin / 0.45)
                else:
                    cy = cy + int((1 - ease_out(pin / 0.45)) * 46)
            if sc != 1.0:
                w, h = spr.size
                spr = spr.resize((max(1, int(w * sc)), max(1, int(h * sc))), Image.BICUBIC)
            spr = with_alpha(spr, alpha)
            fr.alpha_composite(spr, (int(cx - spr.width / 2), int(cy - spr.height / 2)))
        # gold light sweep on scene changes
        for c in cuts:
            u = (t - (c - 0.12)) / 0.42
            if 0 <= u <= 1:
                lay = Image.new('L', (W, H), 0)
                bx = -500 + (W + 1000) * u
                ImageDraw.Draw(lay).polygon([(bx, 0), (bx + 240, 0), (bx - 360, H), (bx - 600, H)], fill=int(120 * math.sin(math.pi * u)))
                lay = lay.filter(ImageFilter.GaussianBlur(40))
                fr.paste((240, 214, 150, 255), (0, 0), lay)
        # progress bar
        d = ImageDraw.Draw(fr)
        pw = int(W * t / dur)
        d.rectangle([0, 0, W, 8], fill=(30, 26, 18, 255))
        if pw > 0:
            d.rectangle([0, 0, pw, 8], fill=GOLD + (255,))
        ff.stdin.write(fr.convert('RGB').tobytes())
    ff.stdin.close()
    ff.wait()
    if os.path.isfile(out + '.audio.wav'):
        os.remove(out + '.audio.wav')


if __name__ == '__main__':
    render(json.load(open(sys.argv[1])), sys.argv[2])
