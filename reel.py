"""3DAstra Reel (1080x1920, 30 fps) built from the banner itself: hook -> idea/CAD -> layer-by-layer print -> ready -> contact + follow.
render(prod, out, seed, fake) makes  out.mp4 (voice + generated music)  and  out_trend.mp4 (no audio, for adding a trending song in the Instagram app)."""
import math, os, random, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

import catalog, voice, music
from ff import FFMPEG

W, H, FPS = 1080, 1920, 30
MUSIC = float(os.getenv("ASTRA_MUSIC") or 0)      # background music volume; 0 = voice only (default)
F = Path(__file__).parent / "fonts"
NAVY, NAVY2, ORANGE, GOLD, WHITE, CYAN = (7, 14, 32), (14, 28, 62), (255, 122, 24), (255, 200, 70), (255, 255, 255), (80, 200, 255)
REG = {"hero": (.335, .375, .665, .615), "cad": (.725, .425, .99, .605), "printer": (.55, .20, 1.0, .455), "contact": (0, .895, 1, 1.0), "logo": (.075, .055, .245, .175)}


def font(name, size):
    return ImageFont.truetype(str(F / name), size)


def crop(im, key):
    w, h = im.size
    a, b, c, d = REG[key]
    return im.crop((int(a * w), int(b * h), int(c * w), int(d * h))).convert("RGB")


def fit(im, w, h):
    """cover-fit to w x h"""
    s = max(w / im.width, h / im.height)
    im = im.resize((int(im.width * s) + 1, int(im.height * s) + 1), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def rounded(im, r):
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, im.width - 1, im.height - 1), r, fill=255)
    o = im.convert("RGBA"); o.putalpha(m)
    return o


def wrap(d, text, fnt, maxw):
    out, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=fnt) <= maxw or not cur:
            cur = t
        else:
            out.append(cur); cur = w
    if cur:
        out.append(cur)
    return out


def text_block(img, text, fnt, cx, y, maxw, fill=WHITE, stroke=(0, 0, 0), sw=6, gap=1.18, anchor_bottom=False):
    d = ImageDraw.Draw(img)
    lines = wrap(d, text, fnt, maxw)
    lh = int(fnt.size * gap)
    if anchor_bottom:
        y -= lh * len(lines)
    for i, ln in enumerate(lines):
        d.text((cx, y + i * lh), ln, font=fnt, fill=fill, anchor="ma", stroke_width=sw, stroke_fill=stroke)
    return y + lh * len(lines)


def ease(x):
    x = min(max(x, 0), 1)
    return x * x * (3 - 2 * x)


class Bg:
    def __init__(self, seed):
        rg = np.random.RandomState(seed)
        yy = np.linspace(0, 1, H)[:, None, None]
        base = np.array(NAVY) * (1 - yy) + np.array(NAVY2) * yy
        self.base = np.repeat(base, W, axis=1).astype(np.float32)
        self.pts = rg.rand(70, 4)                                   # x, y, speed, size
        self.hue = rg.rand()

    def frame(self, t):
        img = Image.fromarray(self.base.astype(np.uint8))
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        gx = int((t * 24) % 90)                                     # moving blueprint grid
        for x in range(-90 + gx, W, 90):
            d.line((x, 0, x, H), fill=(80, 160, 255, 14))
        for y in range(0, H, 90):
            d.line((0, y, W, y), fill=(80, 160, 255, 14))
        r = 520 + 40 * math.sin(t * 1.3)
        d.ellipse((W * .5 - r, 560 - r, W * .5 + r, 560 + r), fill=(255, 122, 24, 26))
        for x, y, s, z in self.pts:
            yy = (y - t * (.03 + s * .05)) % 1
            a = int(70 + 80 * math.sin(t * 2 + x * 9))
            zz = 2 + z * 4
            d.ellipse((x * W - zz, yy * H - zz, x * W + zz, yy * H + zz), fill=(255, 200, 110, max(0, a)))
        ov = ov.filter(ImageFilter.GaussianBlur(1.2))
        return Image.alpha_composite(img.convert("RGBA"), ov)


def glow_card(base, card, xy, color, k=1.0):
    x, y = xy
    g = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(g).rounded_rectangle((x - 6, y - 6, x + card.width + 6, y + card.height + 6), 44, fill=color + (int(150 * k),))
    g = g.filter(ImageFilter.GaussianBlur(26))
    base.alpha_composite(g)
    base.alpha_composite(card, (x, y))
    ImageDraw.Draw(base).rounded_rectangle((x, y, x + card.width, y + card.height), 40, outline=color + (255,), width=4)


class Reel:
    def __init__(self, prod, tx, seed):
        self.p, self.tx, self.seed = prod, tx, seed
        if prod.get("image"):                                    # a NEW idea: concept picture + hologram made from it; printer/logo from any banner
            import ideas
            pic = Image.open(prod["image"]).convert("RGB")
            self.hero, self.cad = pic, ideas.cad_look(pic)
            im = Image.open(catalog.find_banners()[0]["path"]).convert("RGB")
            self.prn, self.contact = crop(im, "printer"), crop(im, "contact")
        else:
            im = Image.open(prod["path"]).convert("RGB")
            self.hero, self.cad, self.prn, self.contact = (crop(im, k) for k in ("hero", "cad", "printer", "contact"))
        self.logo = crop(im, "logo")
        s = self.logo.width
        m = Image.new("L", self.logo.size, 0); ImageDraw.Draw(m).ellipse((0, 0, s - 1, self.logo.height - 1), fill=255)
        self.logo = self.logo.convert("RGBA"); self.logo.putalpha(m)
        self.bg = Bg(seed)
        self._rc = {}
        self.f_hook, self.f_big = font("Mukta-ExtraBold.ttf", 92), font("Mukta-ExtraBold.ttf", 120)
        self.f_mid, self.f_small = font("Mukta-Bold.ttf", 54), font("Mukta-Medium.ttf", 44)
        self.f_sub = font("Mukta-ExtraBold.ttf", 58)
        self.f_brand = font("Poppins-Bold.ttf", 54)
        self.cardw, self.cardh = 920, 960

    # ---- helpers
    def card_img(self, src, zoom=1.0, pan=(0, 0), size=None, vig=True):
        """src cropped to card size with slow zoom (+ soft vignette that hides banner label remnants at the corners)"""
        cw, ch = size or (self.cardw, self.cardh)
        w, h = int(cw / zoom), int(ch / zoom)
        s = max(w / src.width, h / src.height)
        key = (id(src), round(s, 3))
        if key not in self._rc:
            self._rc[key] = src.resize((int(src.width * s) + 2, int(src.height * s) + 2), Image.BICUBIC)
        im = self._rc[key]
        cx = im.width / 2 + pan[0] * (im.width - w) / 2
        cy = im.height / 2 + pan[1] * (im.height - h) / 2
        im = im.crop((int(cx - w / 2), int(cy - h / 2), int(cx - w / 2) + w, int(cy - h / 2) + h)).resize((cw, ch), Image.BICUBIC)
        if vig:
            yy, xx = np.mgrid[0:ch, 0:cw]
            rr = np.sqrt(((xx - cw / 2) / (cw / 2)) ** 2 + ((yy - ch / 2) / (ch / 2)) ** 2)
            k = np.clip(1.25 - 0.62 * np.clip(rr - .72, 0, None) * 2.0, .0, 1)[..., None]
            im = Image.fromarray((np.asarray(im).astype(np.float32) * k + np.array(NAVY2) * (1 - k)).astype(np.uint8))
        return rounded(im, 40)

    def header(self, img, t):
        img.alpha_composite(self.logo.resize((110, 110), Image.LANCZOS), (60, 56))
        d = ImageDraw.Draw(img)
        d.text((190, 52), "3DASTRA", font=self.f_brand, fill=WHITE)
        d.text((192, 118), "IDEA TO OBJECT", font=font("Poppins-Medium.ttf", 28), fill=ORANGE)
        pill = Image.new("RGBA", (260, 64), (0, 0, 0, 0))
        ImageDraw.Draw(pill).rounded_rectangle((0, 0, 259, 63), 32, fill=ORANGE + (255,))
        ImageDraw.Draw(pill).text((130, 32), "📍" if False else "कोल्हापूर", font=self.f_small, fill=WHITE, anchor="mm")
        img.alpha_composite(pill, (W - 320, 72))

    def progress(self, img, t, total):
        d = ImageDraw.Draw(img)
        d.rectangle((0, H - 10, W, H), fill=(255, 255, 255, 40))
        d.rectangle((0, H - 10, int(W * t / total), H), fill=ORANGE + (255,))

    def caption(self, img, text):
        if not text:
            return
        d = ImageDraw.Draw(img)
        lines = wrap(d, text, self.f_sub, 940)[:3]
        lh = 78
        y0 = 1735 - lh * len(lines)
        bw = max(d.textlength(l, font=self.f_sub) for l in lines) + 70
        box = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(box).rounded_rectangle((W / 2 - bw / 2, y0 - 16, W / 2 + bw / 2, 1735 + 14), 34, fill=(0, 0, 0, 150))
        img.alpha_composite(box)
        for i, ln in enumerate(lines):
            d.text((W / 2, y0 + i * lh), ln, font=self.f_sub, fill=WHITE, anchor="ma", stroke_width=4, stroke_fill=(0, 0, 0))

    def chip(self, img, text, y, color=ORANGE, t=0):
        s = 1 + .04 * math.sin(t * 6)
        f = self.f_mid
        d = ImageDraw.Draw(img)
        w = int(d.textlength(text, font=f) + 90)
        ch = Image.new("RGBA", (w, 96), (0, 0, 0, 0))
        ImageDraw.Draw(ch).rounded_rectangle((0, 0, w - 1, 95), 48, fill=color + (255,))
        ImageDraw.Draw(ch).text((w / 2, 48), text, font=f, fill=WHITE if color == ORANGE else NAVY, anchor="mm")
        ch = ch.resize((int(w * s), int(96 * s)), Image.LANCZOS)
        img.alpha_composite(ch, (int(W / 2 - ch.width / 2), y))

    # ---- scenes: u in 0..1 progress inside the scene
    def s_hook(self, img, u, t):
        z = 1.0 + .10 * u
        card = self.card_img(self.hero, z)
        pop = ease(u * 6)
        glow_card(img, card, (80, 520 + int((1 - pop) * 60)), ORANGE, .8 + .2 * math.sin(t * 5))
        hf = self.f_hook
        if len(wrap(ImageDraw.Draw(img), self.tx["hook"], hf, 960)) > 2:
            hf = font("Mukta-ExtraBold.ttf", 76)
        text_block(img, self.tx["hook"], hf, W // 2, 210, 960, fill=WHITE)
        self.chip(img, "शेवटपर्यंत बघा", 1610, ORANGE, t)

    def s_cad(self, img, u, t):
        card = self.card_img(self.cad, 1.0 + .15 * u, (0, 0))
        glow_card(img, card, (80, 520), CYAN, 1)
        sy = 520 + int(((u * 2.2) % 1) * self.cardh)
        d = ImageDraw.Draw(img)
        d.rectangle((90, sy - 3, 990, sy + 3), fill=CYAN + (255,))
        text_block(img, "१. Idea ते 3D मॉडेल", self.f_hook, W // 2, 270, 960, fill=CYAN)
        self.chip(img, "CAD model ready", 1610, CYAN, t)

    def s_printer(self, img, u, t):
        pr = self.card_img(self.prn, 1.0 + .12 * u, size=(920, 960))
        glow_card(img, pr, (80, 520), ORANGE, 1)
        text_block(img, "२. 3D printer मध्ये", self.f_hook, W // 2, 250, 960, fill=GOLD)
        self.chip(img, "Printing सुरू!", 1610, ORANGE, t)

    def s_use(self, img, u, t):
        card = self.card_img(self.hero, 1.0 + .08 * u)
        glow_card(img, card, (80, 520), GOLD, 1)
        text_block(img, "तुमच्या मनासारखं Custom!", self.f_hook, W // 2, 250, 960, fill=WHITE)
        names = ["घरासाठी", "Office साठी", "Gift साठी"]
        k = min(2, int(u * 3))
        self.chip(img, names[k], 1610, ORANGE, t)

    def s_print(self, img, u, t):
        d = ImageDraw.Draw(img)
        pr = self.card_img(self.prn, 1.0 + .1 * u, size=(920, 360))
        glow_card(img, pr, (80, 330), ORANGE, .8)
        size = (920, 760)
        card = self.card_img(self.hero, 1.0, size=size)
        p = ease(u * 1.12)
        k = int(card.height * p)
        base = Image.new("RGBA", card.size, (0, 0, 0, 0))
        ghost = Image.new("RGBA", card.size, (70, 140, 230, 30))
        ghost.putalpha(card.split()[3].point(lambda v: 30 if v else 0))
        base.alpha_composite(ghost)
        if k > 0:
            base.alpha_composite(card.crop((0, card.height - k, card.width, card.height)), (0, card.height - k))
        yy = 730
        glow_card(img, base, (80, yy), ORANGE, .7)
        if p < 1:
            ny = yy + card.height - k
            gl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(gl).rectangle((80, ny - 14, 1000, ny + 14), fill=(255, 150, 40, 170))
            img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(14)))
            ImageDraw.Draw(img).rectangle((80, ny - 4, 1000, ny + 4), fill=(255, 230, 150, 255))
        text_block(img, "३. Layer by layer प्रिंटिंग", self.f_hook, W // 2, 190, 960, fill=GOLD)
        self.chip(img, f"Layer {int(p * 100)}%", 1610, ORANGE, t)

    def s_ready(self, img, u, t):
        z = 1.0 + .12 * ease(u)
        card = self.card_img(self.hero, z)
        glow_card(img, card, (80, 520), GOLD, 1)
        text_block(img, "४. Ready!", self.f_hook, W // 2, 150, 960, fill=GOLD)
        text_block(img, self.p["mr"], self.f_mid, W // 2, 320, 940, fill=WHITE, sw=5)
        rg = random.Random(int(u * 12))
        d = ImageDraw.Draw(img)
        for i in range(16):                                           # sparkles
            a = (i / 16) * 6.283 + t * .8
            r = 430 + 40 * math.sin(t * 3 + i)
            x, y = W / 2 + r * math.cos(a), 1000 + 0.9 * r * math.sin(a) * .8
            s = 6 + 6 * abs(math.sin(t * 4 + i))
            d.polygon([(x, y - s * 2), (x + s * .6, y), (x, y + s * 2), (x - s * .6, y)], fill=GOLD + (230,))
        self.chip(img, "Concept design" if self.p["cat"] == "idea" else "तुमच्यासाठी custom", 1610, ORANGE, t)

    def s_cta(self, img, u, t):
        text_block(img, "तुमची आयडिया सांगा, आम्ही बनवू!", self.f_big, W // 2, 200, 960, fill=WHITE)
        card = Image.new("RGBA", (920, 470), (0, 0, 0, 0))
        ImageDraw.Draw(card).rounded_rectangle((0, 0, 919, 469), 40, fill=(255, 122, 24, 255))
        d0 = ImageDraw.Draw(card)
        d0.text((460, 70), "संपर्क करा", font=self.f_mid, fill=WHITE, anchor="mm")
        d0.text((460, 170), catalog.PHONE, font=font("Poppins-Bold.ttf", 82), fill=WHITE, anchor="mm")
        d0.text((460, 270), catalog.EMAIL, font=font("Poppins-Medium.ttf", 42), fill=WHITE, anchor="mm")
        d0.text((460, 345), "Instagram: @" + catalog.HANDLE, font=font("Poppins-Medium.ttf", 40), fill=WHITE, anchor="mm")
        d0.text((460, 415), "कोल्हापूर", font=self.f_mid, fill=NAVY, anchor="mm")
        glow_card(img, card, (80, 600), ORANGE, 1)
        d = ImageDraw.Draw(img)
        s = 1 + .06 * math.sin(t * 6)
        bw, bh = int(620 * s), int(120 * s)
        b = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        ImageDraw.Draw(b).rounded_rectangle((0, 0, bw - 1, bh - 1), bh // 2, fill=WHITE + (255,))
        ImageDraw.Draw(b).text((bw / 2, bh / 2), "फॉलो करा", font=font("Mukta-ExtraBold.ttf", int(78 * s)), fill=ORANGE, anchor="mm")
        img.alpha_composite(b, (W // 2 - bw // 2, 1200))
        d.text((W // 2, 1380), "रोज नवीन 3D प्रिंट्स पाहण्यासाठी", font=self.f_small, fill=WHITE, anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0))


    def frame(self, t, scenes, total, subtitles=True):
        img = self.bg.frame(t)
        acc = 0
        for i, (dur, fn, line) in enumerate(scenes):
            if t < acc + dur or i == len(scenes) - 1:
                u = min((t - acc) / dur, 1)
                fn(img, u, t)
                if t - acc < .15:                                      # quick flash-in
                    f = Image.new("RGBA", (W, H), (255, 255, 255, int(70 * (1 - (t - acc) / .15))))
                    img.alpha_composite(f)
                break
            acc += dur
        self.header(img, t)
        self.progress(img, t, total)
        return img.convert("RGB")


def encode(frames_fn, total, audio, out):
    n = int(total * FPS)
    cmd = [FFMPEG, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
    if audio:
        cmd += ["-i", str(audio)]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-maxrate", "4500k", "-bufsize", "9000k", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    cmd += (["-c:a", "aac", "-b:a", "160k", "-shortest"] if audio else ["-an"]) + [str(out)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        p.stdin.write(frames_fn(i / FPS).tobytes())
    p.stdin.close()
    if p.wait():
        raise RuntimeError("ffmpeg failed")


def render(prod, out, seed, fake=False, tmp="tmp", variants=None):
    tmp = Path(tmp); tmp.mkdir(parents=True, exist_ok=True)
    out = Path(out)
    tx = catalog.texts(prod, seed)
    r = Reel(prod, tx, int(abs(hash(seed + prod["key"])) % 10 ** 6))
    durs, vwav, vname = voice.build(tx["lines"], tmp, fake=fake)
    scenes = list(zip(durs, [r.s_hook, r.s_cad, r.s_printer, r.s_print, r.s_ready, r.s_use, r.s_cta], tx["lines"]))
    total = sum(durs)
    mus = music.make(total + 1, seed + prod["key"], tmp / "music.wav")
    mixed = tmp / "mix.m4a"
    subprocess.run([FFMPEG, "-v", "error", "-y", "-i", str(vwav), "-i", str(mus), "-filter_complex",
                    f"[1:a]volume={MUSIC}[m];[0:a]asplit=2[v][k];[m][k]sidechaincompress=threshold=0.03:ratio=8:attack=5:release=250[md];[v][md]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-15:TP=-1.5,aformat=sample_rates=44100:channel_layouts=stereo",
                    "-c:a", "aac", "-b:a", "160k", str(mixed)], check=True)
    fr = lambda t: r.frame(t, scenes, total)
    encode(fr, total, mixed, out)
    if variants is None:
        variants = os.getenv("ASTRA_TREND") == "1"        # the extra silent "_trend" file only when asked
    if variants:
        encode(fr, total, None, out.with_name(out.stem + "_trend.mp4"))
    return {"total": total, "voice": vname, "tx": tx}


if __name__ == "__main__":
    cat = catalog.find_banners()
    key = sys.argv[1] if len(sys.argv) > 1 else ""
    p = next((c for c in cat if key in c["key"]), cat[0])
    print(render(p, f"sample_{p['key'].split()[0]}.mp4", "2026-12-15", fake="--fake" in sys.argv, tmp="tmp"))
