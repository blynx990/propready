"""Render a vertical motion-graphics Short (1080x1920, 30 fps) from a scene spec, piping frames to ffmpeg."""
import json, math, random, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
B = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
R = '/usr/share/fonts/truetype/google-fonts/Poppins-Regular.ttf'
try:
    ImageFont.truetype(R, 10)
except OSError:
    R = B
GOLD = [(255, 246, 176), (255, 214, 0), (226, 164, 0)]
VIO = (157, 144, 255)
INK = (245, 243, 255)
MUTE = (170, 164, 205)
FONTS = {}
GCACHE = {}


def font(path, size):
    k = (path, size)
    if k not in FONTS:
        FONTS[k] = ImageFont.truetype(path, size)
    return FONTS[k]


def background(seed=7):
    random.seed(seed)
    im = Image.new('RGB', (W, H), (6, 5, 13))
    g = ImageDraw.Draw(im)
    for r in range(1300, 0, -10):
        t = 1 - r / 1300
        g.ellipse((W * .75 - r, H * .18 - r, W * .75 + r, H * .18 + r),
                  fill=(int(6 + 46 * t), int(5 + 34 * t), int(13 + 120 * t)))
    # faint candlestick chart
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    price, x = 1250.0, 40
    while x < W - 20:
        o = price
        c = o + random.uniform(-70, 85)
        hi, lo = max(o, c) + random.uniform(5, 40), min(o, c) - random.uniform(5, 40)
        col = (120, 108, 255, 70) if c > o else (255, 92, 138, 55)
        d.line([(x + 9, H - hi), (x + 9, H - lo)], fill=col, width=3)
        d.rectangle([x, H - max(o, c), x + 18, H - min(o, c)], fill=col)
        price, x = c, x + 34
    im.paste(layer, (0, 0), layer)
    vign = Image.new('L', (W, H), 0)
    ImageDraw.Draw(vign).rectangle([0, 0, W, H], fill=0)
    return im


def gold_text(base, xy, text, size, anchor='mm'):
    f = font(B, size)
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).text(xy, text, font=f, fill=255, anchor=anchor)
    bb = m.getbbox()
    if not bb:
        return
    gr = Image.new('RGB', (W, H))
    gd = ImageDraw.Draw(gr)
    for y in range(bb[1], bb[3] + 1):
        t = (y - bb[1]) / max(1, bb[3] - bb[1])
        c = tuple(int(GOLD[0][i] + (GOLD[2][i] - GOLD[0][i]) * t) for i in range(3))
        gd.line([(bb[0], y), (bb[2], y)], fill=c)
    glow = m.filter(ImageFilter.GaussianBlur(18)).point(lambda v: int(v * .45))
    base.paste((255, 190, 0), (0, 0), glow)
    base.paste(gr, (0, 0), m)


def ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def logo(d, base, cx, cy, s=1.0):
    pts = [(cx, cy - 34 * s), (cx + 27 * s, cy), (cx, cy + 34 * s), (cx - 27 * s, cy)]
    d.polygon(pts, fill=(255, 214, 0))
    f = font(B, int(44 * s))
    d.text((cx + 46 * s, cy), 'Prop', font=f, fill=INK, anchor='lm')
    w = d.textlength('Prop', font=f)
    d.text((cx + 46 * s + w, cy), 'Ready', font=f, fill=(255, 214, 0), anchor='lm')


def efa_logo(d, cx, cy, s=1.0):
    """The Elite Finance Academy wordmark, centred on cx: gold diamond + ELITE FINANCE (ink) + ACADEMY (gold)."""
    f = font(B, int(40 * s))
    t1, t2 = 'ELITE FINANCE ', 'ACADEMY'
    w1, w2 = d.textlength(t1, font=f), d.textlength(t2, font=f)
    dw, gap = 46 * s, 22 * s
    x0 = cx - (dw + gap + w1 + w2) / 2
    mx = x0 + dw / 2
    d.polygon([(mx, cy - 30 * s), (mx + 23 * s, cy), (mx, cy + 30 * s), (mx - 23 * s, cy)], fill=(255, 214, 0))
    d.text((x0 + dw + gap, cy), t1, font=f, fill=INK, anchor='lm')
    d.text((x0 + dw + gap + w1, cy), t2, font=f, fill=(255, 214, 0), anchor='lm')


def audio_args(spec, out):
    """Background music: spec['music'] (track name or path) or a track picked from tools/music by file name."""
    import os, zlib
    here = os.path.dirname(os.path.abspath(__file__))
    mdir = os.path.join(here, 'music')
    m = spec.get('music')
    tracks = sorted(f for f in os.listdir(mdir) if f.endswith('.wav')) if os.path.isdir(mdir) else []
    if m and not os.path.isfile(m):
        m = os.path.join(mdir, m if m.endswith('.wav') else m + '.wav')
    if not m and tracks:
        m = os.path.join(mdir, tracks[zlib.crc32(os.path.basename(out).encode()) % len(tracks)])
    if m and os.path.isfile(m):
        return ['-i', m, '-filter:a', f"volume=0.55,afade=t=out:st={spec['duration'] - 1.2}:d=1.2"]
    return ['-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo']


def render(spec, out):
    bg = background(spec.get('seed', 7))
    dur = spec['duration']
    n = int(dur * FPS)
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                           '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           *audio_args(spec, out), '-shortest',
                           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p',
                           '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for i in range(n):
        t = i / FPS
        fr = bg.copy()
        d = ImageDraw.Draw(fr)
        # progress bar
        d.rectangle([0, 0, int(W * t / dur), 10], fill=(255, 214, 0))
        for el in spec['elements']:
            a0, a1 = el['in'], el.get('out', dur + 1)
            if not (a0 <= t < a1):
                continue
            p = ease((t - a0) / 0.45)
            q = ease((a1 - t) / 0.3) if a1 <= dur else 1
            alpha = min(p, q)
            dy = int((1 - p) * 60)
            x, y = el.get('x', W // 2), el['y'] + dy
            kind = el['kind']
            if kind == 'gold':
                txt = el['text']
                if 'count' in el:
                    c0, c1, fmt = el['count']
                    txt = fmt.format(c0 + (c1 - c0) * ease((t - a0) / 1.2))
                key = (txt, el['size'], x, el['y'])
                if key not in GCACHE:
                    layer = Image.new('RGB', (W, H))
                    gold_text(layer, (x, el['y']), txt, el['size'])
                    GCACHE[key] = (layer, layer.convert('L').point(lambda v: min(255, v * 2)))
                layer, m = GCACHE[key]
                if alpha < 1:
                    m = m.point(lambda v: int(v * alpha))
                fr.paste(layer, (0, dy), m)
            elif kind == 'logo':
                lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
                if el.get('brand') == 'efa':
                    efa_logo(ImageDraw.Draw(lay), x, y, el.get('s', 1.0))
                else:
                    logo(ImageDraw.Draw(lay), lay, x - 150, y, el.get('s', 1.0))
                if alpha < 1:
                    lay.putalpha(lay.split()[3].point(lambda v: int(v * alpha)))
                fr.paste(lay, (0, 0), lay)
            else:
                col = {'ink': INK, 'mute': MUTE, 'vio': VIO, 'gold1': (255, 214, 0)}[el.get('color', 'ink')]
                col = tuple(int(c * alpha + 8 * (1 - alpha)) for c in col)
                f = font(B if el.get('bold', True) else R, el['size'])
                if el.get('pill'):
                    tw = d.textlength(el['text'], font=f)
                    pad = 36
                    d.rounded_rectangle([x - tw / 2 - pad, y - el['size'] * .8, x + tw / 2 + pad, y + el['size'] * .8],
                                        radius=int(el['size'] * .8), outline=(255, 214, 0), width=4,
                                        fill=(40, 30, 0))
                d.text((x, y), el['text'], font=f, fill=col, anchor='mm')
        ff.stdin.write(fr.tobytes())
    ff.stdin.close()
    ff.wait()


if __name__ == '__main__':
    render(json.load(open(sys.argv[1])), sys.argv[2])
