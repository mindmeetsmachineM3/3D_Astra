"""Professional edit of the client's turntable clips (models/ folder) -> 1080x1920 Reel: crop+zoom, grade, hook, title card, 360 badge, end card with contact, + caption."""
import math, os, re, subprocess
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import ff
from catalog import PHONE, EMAIL, HANDLE
FONT = str(Path(__file__).parent / "fonts") + "/"
FFMPEG = ff.FFMPEG
W, H, FPS, TOTAL, MAIN = 1080, 1920, 30, 15.0, 12.0
VY, VH = 430, 1100          # video region
AMB, GOLD, WHITE = (255, 184, 48), (255, 214, 120), (255, 255, 255)


def F(sz, bold="Mukta-ExtraBold.ttf"):
    return ImageFont.truetype(FONT + bold, sz)


def ease(x):
    x = min(max(x, 0), 1)
    return 1 - (1 - x) ** 3


def text_layer(lines, fonts, colors, pad=20, gap=14, align="center", stroke=0):
    d = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    ws = [d.textlength(l, font=f) for l, f in zip(lines, fonts)]
    hs = [int(f.size * 1.35) for f in fonts]
    w, h = int(max(ws)) + 2 * pad, sum(hs) + gap * (len(lines) - 1) + 2 * pad
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dd = ImageDraw.Draw(im)
    y = pad
    for l, f, c, tw, th in zip(lines, fonts, colors, ws, hs):
        x = (w - tw) / 2 if align == "center" else pad
        dd.text((x + 3, y + 4), l, font=f, fill=(0, 0, 0, 150))
        dd.text((x, y), l, font=f, fill=c + (255,), stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
        y += th + gap
    return im


def pill(w, h, fill, outline=None, ow=0, r=None):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), r or h // 2, fill=fill, outline=outline, width=ow)
    return im


def paste_rgba(dst, im, x, y, a=1.0):
    """dst uint8 HxWx3; im PIL RGBA"""
    if a <= 0:
        return
    arr = np.asarray(im)
    h, w = arr.shape[:2]
    x0, y0 = max(int(x), 0), max(int(y), 0)
    x1, y1 = min(int(x) + w, dst.shape[1]), min(int(y) + h, dst.shape[0])
    if x1 <= x0 or y1 <= y0:
        return
    sub = arr[y0 - int(y):y1 - int(y), x0 - int(x):x1 - int(x)]
    al = (sub[..., 3:4].astype(np.float32) / 255.0) * a
    reg = dst[y0:y1, x0:x1].astype(np.float32)
    dst[y0:y1, x0:x1] = (reg * (1 - al) + sub[..., :3].astype(np.float32) * al).astype(np.uint8)


def background():
    yy = np.linspace(0, 1, H)[:, None, None]
    top, bot = np.array([14, 14, 24]), np.array([30, 22, 46])
    bg = (top * (1 - yy) + bot * yy) * np.ones((1, W, 1))
    gy, gx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((gx - W / 2) / 620.0) ** 2 + ((gy - (VY + VH / 2)) / 760.0) ** 2)
    glow = np.clip(1 - r, 0, 1)[..., None] ** 2
    bg = bg + glow * np.array([34, 24, 6]) + glow * np.array([8, 8, 14])
    return np.clip(bg, 0, 255).astype(np.uint8)


def feather_mask(w, h, f=36):
    x = np.minimum(np.arange(w), np.arange(w)[::-1])[None, :]
    y = np.minimum(np.arange(h), np.arange(h)[::-1])[:, None]
    m = np.clip(np.minimum(x, y) / float(f), 0, 1)
    m = m * m * (3 - 2 * m)
    return m[..., None].astype(np.float32)


# ------------------------------------------------------------- clip analysis
def probe(path):
    r = subprocess.run([FFMPEG, "-hide_banner", "-i", str(path)], capture_output=True, text=True)
    m = re.search(r"Video:.*?, (\d{2,5})x(\d{2,5})", r.stderr)
    return int(m.group(1)), int(m.group(2)), ff.dur(path)


def read_frame(path, t, w, h):
    r = subprocess.run([FFMPEG, "-v", "error", "-ss", f"{t:.2f}", "-i", str(path), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True)
    if len(r.stdout) < w * h:
        return None
    return np.frombuffer(r.stdout, np.uint8)[: w * h].reshape(h, w)


def analyse(path, sw, sh, dur):
    frames = [f for f in (read_frame(path, dur * k, sw, sh) for k in (0.03, 0.15, 0.27, 0.39, 0.51, 0.63, 0.75, 0.87)) if f is not None]
    mx = np.max(frames, axis=0)
    rows = np.where((mx > 14).sum(axis=1) > sw * .28)[0]
    cols = np.where((mx > 14).sum(axis=0) > sh * .1)[0]
    if len(rows) < 20 or len(cols) < 20:
        rows, cols = np.arange(sh), np.arange(sw)
    cy0, cy1, cx0, cx1 = rows.min() + 2, rows.max() - 1, cols.min() + 2, cols.max() - 1
    sub = np.max([f[cy0:cy1, cx0:cx1] for f in frames], axis=0).astype(np.int32)
    k = sw / 720.0
    sub[:int(44 * k), -int(200 * k):] = 0      # badge area of the source software
    ys, xs = np.where(sub > 78)
    if len(xs) < 50:
        xs, ys = np.array([0, sub.shape[1]]), np.array([0, sub.shape[0]])
    bx0, bx1, by0, by1 = np.percentile(xs, 0.5), np.percentile(xs, 99.5), np.percentile(ys, 0.5), np.percentile(ys, 99.5)
    bw, bh, ccx, ccy = bx1 - bx0, by1 - by0, (bx0 + bx1) / 2 + cx0, (by0 + by1) / 2 + cy0
    ar = W / VH
    cw = max(bw * 1.55, bh * 1.5 * ar, 450 * k)
    cw = min(cw, (cx1 - cx0), (cy1 - cy0) * ar)
    ch = cw / ar
    x0 = min(max(ccx - cw / 2, cx0), cx1 - cw)
    y0 = min(max(ccy - ch / 2, cy0), cy1 - ch)
    return dict(content=(cx0, cy0, cx1 - cx0, cy1 - cy0), crop=(int(x0) // 2 * 2, int(y0) // 2 * 2, int(cw) // 2 * 2, int(ch) // 2 * 2), k=k)


# ------------------------------------------------------------- render
def render_clip(src, out, title, hook, vwav=None):
    sw, sh, dur = probe(src)
    dur = min(dur, MAIN)
    info = analyse(src, sw, sh, dur)
    k = info["k"]
    cx0, cy0, cw_, ch_ = info["content"]
    x, y, w, h = info["crop"]
    vf = (f"delogo=x={int(cx0 + cw_ - 190 * k)}:y={max(cy0, 1)}:w={int(185 * k)}:h={int(46 * k)},crop={w}:{h}:{x}:{y},hqdn3d=1.6:1.6:5:5,scale={W}:{VH}:flags=lanczos,"
          f"unsharp=5:5:0.9:5:5:0.0,eq=contrast=1.1:gamma=0.97:saturation=1.0,colorbalance=rh=0.035:bh=-0.03")
    nloop = max(int(dur * FPS), 2)
    dec = subprocess.Popen([FFMPEG, "-v", "error", "-t", str(dur), "-i", str(src), "-vf", f"{vf},fps={FPS},loop=loop=-1:size={nloop}:start=0", "-t", str(TOTAL), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen([FFMPEG, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", *(["-i", str(vwav)] if vwav else ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]),
                            "-t", str(TOTAL), "-c:v", "libx264", "-preset", "medium", "-crf", "24", "-maxrate", "3800k", "-bufsize", "7600k", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-c:a", "aac", "-b:a", "96k", "-shortest", str(out)], stdin=subprocess.PIPE)
    bg = background()
    fm = feather_mask(W, VH)
    brand = text_layer(["3D  ASTRA"], [F(64, "Anton-Regular.ttf")], [WHITE], pad=10)
    bd = ImageDraw.Draw(brand)
    bd.text((13, 14), "3D", font=F(64, "Anton-Regular.ttf"), fill=AMB + (255,))
    place = text_layer(["KOLHAPUR  •  3D DESIGN"], [F(30, "Poppins-Bold.ttf")], [GOLD], pad=8)
    hook_l = text_layer(hook.split("\n"), [F(80)] * len(hook.split("\n")), [WHITE] * 2, pad=14, gap=0, stroke=2)
    tt = text_layer([title], [F(74)], [(30, 20, 6)], pad=0)
    tpill = pill(tt.width + 90, tt.height + 26, AMB + (255,), (255, 240, 200), 3)
    sub = text_layer(["3D स्कल्प्ट डिझाईन  •  STL"], [F(40, "Mukta-Bold.ttf")], [WHITE], pad=6)
    ctalab = text_layer(["असं STL / ३डी डिझाईन हवंय?"], [F(76)], [GOLD], pad=10)
    ctalab2 = text_layer(["आम्ही बनवून देतो!"], [F(64)], [WHITE], pad=10)
    card = pill(920, 380, (24, 18, 48, 235), AMB + (255,), 4, 44)
    cd = ImageDraw.Draw(card)
    rows_ = [("कॉल / WhatsApp", PHONE), ("ईमेल", EMAIL), ("Instagram", "@" + HANDLE)]
    for i, (a, b) in enumerate(rows_):
        yy = 36 + i * 112
        cd.text((50, yy), a, font=F(32, "Mukta-Bold.ttf"), fill=GOLD + (255,))
        cd.text((50, yy + 40), b, font=F(44, "Poppins-Bold.ttf") if i != 1 else F(38, "Poppins-Bold.ttf"), fill=WHITE + (255,))
    btn = text_layer(["संपर्क करा"], [F(62)], [(30, 20, 6)], pad=0)
    btnp = pill(btn.width + 120, btn.height + 30, AMB + (255,), (255, 240, 200), 3)
    n = int(TOTAL * FPS)
    fsz = W * VH * 3
    for i in range(n):
        t = i / FPS
        buf = dec.stdout.read(fsz)
        if len(buf) < fsz:
            break
        fr = np.frombuffer(buf, np.uint8).reshape(VH, W, 3).astype(np.float32)
        fr[:80, W - 190:] = 0
        canvas = bg.copy()
        reg = canvas[VY:VY + VH].astype(np.float32)
        canvas[VY:VY + VH] = np.maximum(reg, reg * (1 - fm) + fr * fm).astype(np.uint8)
        # brand bar
        paste_rgba(canvas, brand, 60, 60, ease(t / 0.5))
        paste_rgba(canvas, place, W - place.width - 50, 82, ease((t - .2) / 0.5))
        ImageDraw.Draw(Image.fromarray(canvas)) if False else None
        canvas[150:154, 60:W - 60] = (np.array(AMB) * ease((t - .1) / 0.8) + np.array([30, 22, 46]) * (1 - ease((t - .1) / 0.8))).astype(np.uint8)
        # hook
        if t < 3.2:
            a = ease((t - .25) / .5) * (1 - ease((t - 2.7) / .5))
            paste_rgba(canvas, hook_l, (W - hook_l.width) // 2, 190 - int((1 - ease((t - .25) / .6)) * 50), a)
        # 360 badge
        if 1.0 < t < MAIN:
            bimg = Image.new("RGBA", (170, 170), (0, 0, 0, 0))
            bdr = ImageDraw.Draw(bimg)
            bdr.ellipse((8, 8, 162, 162), fill=(20, 14, 40, 200), outline=AMB + (255,), width=4)
            a0 = (t * 140) % 360
            bdr.arc((20, 20, 150, 150), a0, a0 + 250, fill=GOLD + (255,), width=7)
            bdr.text((85, 88), "360°", font=F(44, "Poppins-Bold.ttf"), fill=WHITE + (255,), anchor="mm")
            paste_rgba(canvas, bimg, W - 230, VY + 10, ease((t - 1.0) / .5))
        # title card
        if 1.2 < t < MAIN - .2:
            q = ease((t - 1.2) / .6) * (1 - ease((t - (MAIN - .5)) / .4))
            ty = 1560 + int((1 - ease((t - 1.2) / .6)) * 70)
            paste_rgba(canvas, tpill, (W - tpill.width) // 2, ty, q)
            paste_rgba(canvas, tt, (W - tt.width) // 2, ty + 13, q)
            paste_rgba(canvas, sub, (W - sub.width) // 2, ty + tpill.height + 8, q)
        # handle
        if t < MAIN:
            hd = text_layer(["@" + HANDLE], [F(34, "Poppins-Medium.ttf")], [(200, 195, 225)], pad=6)
            paste_rgba(canvas, hd, (W - hd.width) // 2, 1790, ease((t - 1.5) / .5) * .9)
        # progress
        canvas[1896:1904, 60:60 + int((W - 120) * t / TOTAL)] = AMB
        # end card
        if t >= MAIN - .4:
            q = ease((t - (MAIN - .4)) / .6)
            canvas[160:] = (canvas[160:].astype(np.float32) * (1 - .88 * q) + np.array([12, 9, 24], np.float32) * .88 * q).astype(np.uint8)
            paste_rgba(canvas, ctalab, (W - ctalab.width) // 2, 430 + int((1 - ease((t - MAIN) / .6)) * 40), ease((t - MAIN - .1) / .5))
            paste_rgba(canvas, ctalab2, (W - ctalab2.width) // 2, 570, ease((t - MAIN - .5) / .5))
            paste_rgba(canvas, card, 80, 770 + int((1 - ease((t - MAIN - .8) / .6)) * 50), ease((t - MAIN - .8) / .6))
            pulse = 1 + .05 * math.sin(t * 7)
            bw_, bh_ = int(btnp.width * pulse), int(btnp.height * pulse)
            bp = btnp.resize((bw_, bh_), Image.LANCZOS)
            paste_rgba(canvas, bp, (W - bw_) // 2, 1260, ease((t - MAIN - 1.3) / .5))
            paste_rgba(canvas, btn, (W - btn.width) // 2, 1260 + (bh_ - btn.height) // 2, ease((t - MAIN - 1.3) / .5))
        if t < .35:
            canvas = (canvas.astype(np.float32) * (t / .35)).astype(np.uint8)
        enc.stdin.write(canvas.tobytes())
    enc.stdin.close(); enc.wait(); dec.kill()
    return out


# ------------------------------------------------------------- folder + caption
EXT = (".mp4", ".mov", ".m4v", ".webm", ".mkv")
HOOKS = ["हे शिल्प\nपाहिलंत का?", "३६०° फिरून\nबघा!", "बारकावे\nजवळून पाहा!", "प्रत्येक बाजूचे\nडिटेल्स पाहा!"]
HOOK_CAP = ["हे शिल्प पाहिलंत का? 👀", "३६०° फिरवून बघा! 🔄", "बारकावे जवळून पाहा! ✨"]
LINES = ["प्रत्येक बाजूने बारकावे पाहा – चेहरा, वस्त्र, दागिने आणि पीठ, सगळं बारकाईने घडवलेलं.",
         "३६०° फिरवून पाहा – कुठल्याही कोनातून सुबक आणि प्रमाणबद्ध.",
         "डिजिटल स्कल्प्टिंगमधून घडवलेलं हे मॉडेल ३डी प्रिंटिंगसाठी तयार करता येतं."]
BASE_TAGS = ["#3DAstra", "#3DPrinting", "#STLFile", "#3DModel", "#3DSculpt", "#3DDesign", "#मूर्तीकला", "#Kolhapur", "#कोल्हापूर"]
KEY_TAGS = [("गणपती|गणेश|गजानन", ["#गणपती", "#Ganesha", "#GaneshaIdol"]), ("दत्त", ["#दत्तगुरू", "#Dattaguru"]), ("विठ्ठल|विठोबा|रखुमाई|रुक्मिणी", ["#विठ्ठल", "#पंढरपूर"]),
            ("तुकाराम", ["#तुकाराम", "#संततुकाराम", "#वारकरी"]), ("ज्ञानेश्वर|माऊली", ["#ज्ञानेश्वर", "#माऊली", "#वारकरी"]), ("नृसिंह", ["#नृसिंह", "#Narasimha"]),
            ("स्वामी|समर्थ", ["#स्वामीसमर्थ"]), ("साई", ["#साईबाबा"]), ("हनुमान|मारुती", ["#हनुमान", "#मारुती"]), ("शिव|महादेव|शंकर", ["#महादेव", "#शंकर"]),
            ("लक्ष्मी", ["#लक्ष्मी"]), ("दुर्गा|भवानी|अंबाबाई|देवी", ["#देवी", "#भवानी"]), ("कृष्ण|राधा", ["#कृष्ण"]), ("राम|सीता", ["#राम"]), ("बस्ट|अर्धपुतळा", ["#Bust"]),
            ("संत", ["#संत", "#वारकरी"]), ("ऋषी|मुनी", ["#ऋषी"]), ("शिवाजी|शिवराय|छत्रपती", ["#छत्रपतीशिवाजीमहाराज", "#शिवराय"])]


def find_clips(root):
    d = Path(root) / "models"
    return sorted([p for p in d.iterdir() if p.suffix.lower() in EXT and not p.name.startswith(".")], key=lambda p: p.name.lower()) if d.exists() else []


def title_of(path):
    t = Path(path).stem
    t = re.sub(r"^\s*\d+\s*[-_. )]+\s*", "", t)      # "01 - name" -> "name"
    return re.sub(r"[_]+", " ", t).strip() or "३डी मूर्ती"


def caption_for(path, k=0):
    title = title_of(path)
    tags = list(BASE_TAGS)
    for pat, tg in KEY_TAGS:
        if re.search(pat, title):
            tags += [x for x in tg if x not in tags]
    tags = tags[:16]
    cap = (f"{HOOK_CAP[k % 3]}\n\n{title} – ३डी स्कल्प्ट डिझाईन.\n{LINES[k % 3]}\n\n"
           f"असे STL / ३डी डिझाईन तुम्हाला हवे असल्यास आमच्याशी संपर्क करा – तुमच्या कल्पनेनुसार बनवून देतो. 🙏\n\n"
           f"📞 {PHONE}\n📧 {EMAIL}\n📍 कोल्हापूर\n\nफॉलो करा 👉 @{HANDLE}\n\n" + " ".join(tags))
    return {"caption": cap, "first_comment": f"असे STL / डिझाईन हवे असल्यास DM करा किंवा 📞 {PHONE} वर संपर्क करा 🙏"}


def soft_music(total, seed, out):
    """Calm, royalty-free ambient pad + soft bell arpeggio made by code (no samples). Fades in/out."""
    import random, wave
    SR = 44100
    rg = random.Random(seed)
    root = rg.choice([130.81, 146.83, 164.81, 174.61])
    prog = rg.choice([[0, 5, 3, 7], [0, 3, 5, 7], [0, 7, 5, 3]])
    maj = [0, 4, 7, 12]
    n = int(total * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    bar = 3.75
    for i in range(int(total / bar) + 2):
        f0 = root * 2 ** (prog[i % 4] / 12)
        s0, ln = int(i * bar * SR), int((bar + 1.2) * SR)
        if s0 >= n:
            break
        tt = np.arange(min(ln, n - s0)) / SR
        env = np.minimum(tt / 1.2, 1) * np.minimum((bar + 1.2 - tt) / 1.2, 1)
        pad = sum(np.sin(2 * np.pi * f0 * 2 ** (m / 12) * tt + ph) + .5 * np.sin(2 * np.pi * f0 * 2 ** (m / 12) * 1.003 * tt) for m, ph in zip(maj, (0, 1, 2, 3)))
        x[s0:s0 + len(tt)] += pad * env * .05
        for j in range(8):
            bs = s0 + int(j * bar / 8 * SR)
            if bs >= n:
                break
            m = maj[(j * 3 + i) % 4] + 12
            bt = np.arange(min(int(1.4 * SR), n - bs)) / SR
            f = f0 * 2 ** (m / 12)
            x[bs:bs + len(bt)] += (np.sin(2 * np.pi * f * bt) + .3 * np.sin(2 * np.pi * 2 * f * bt)) * np.exp(-bt / .45) * np.minimum(bt / .005, 1) * .04
    x *= np.minimum(t / 1.0, 1) * np.minimum((total - t) / 1.5, 1)
    x = x / max(np.abs(x).max(), 1e-6) * .8
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype("<i2").tobytes())


def narrate(title, hook, tmp, seed=0):
    """Audio for the reel: soft background music (louder where nobody speaks, ducked under the voice) + Marathi voice-over.
    Voice: line 1 with the hook (0.3 s), line 2 (contact call) on the end card (11.7 s). Returns a 15 s wav, or None = silent."""
    tmp = Path(tmp); tmp.mkdir(parents=True, exist_ok=True)
    mvol = float(os.getenv("ASTRA_CLIP_MUSIC") or 0.3)
    music = None
    if mvol > 0:
        try:
            music = tmp / "music.wav"
            soft_music(TOTAL, seed, music)
        except Exception as ex:
            print("music failed:", str(ex)[:200]); music = None
    voice_wav = None
    if os.getenv("ASTRA_NO_VOICE") != "1" and (os.getenv("GEMINI_API_KEY") or (os.getenv("ASTRA_TTS") or "").lower() == "edge"):
        try:
            import voice
            l1 = f"{hook.replace(chr(10), ' ')} {title}. थ्रीडी स्कल्प्ट डिझाईन, सगळीकडून पाहा."
            l2 = "असे STL, थ्रीडी डिझाईन हवे असल्यास, आत्ताच संपर्क करा."
            parts = []
            for i, (txt, start, room) in enumerate(((l1, 0.3, 11.0), (l2, 11.7, 3.1))):
                d, w, _ = voice.build([txt], tmp / f"v{i}", fake=False)
                n = ff.dur(w) - 0.9  # build() adds a 0.9 s tail
                sp = max(1.0, n / room)
                f2 = tmp / f"p{i}.wav"
                subprocess.run([ff.FFMPEG, "-v", "error", "-y", "-i", str(w), "-af", f"atempo={min(sp, 1.6):.3f},adelay={int(start * 1000)}|{int(start * 1000)}", "-ar", "44100", "-ac", "1", str(f2)], check=True)
                parts.append(f2)
            voice_wav = tmp / "voice_all.wav"
            subprocess.run([ff.FFMPEG, "-v", "error", "-y", "-i", str(parts[0]), "-i", str(parts[1]), "-filter_complex", "amix=inputs=2:normalize=0,apad", "-t", str(TOTAL), "-ar", "44100", "-ac", "1", str(voice_wav)], check=True)
        except Exception as ex:
            print("voice failed:", str(ex)[:200]); voice_wav = None
    out = tmp / "narr.wav"
    F = ff.FFMPEG
    try:
        if music and voice_wav:
            # music rises in the silent parts, ducks under the voice
            fc = (f"[0:a]volume={mvol * 1.6:.2f}[m];[1:a]asplit=2[v][sc];[m][sc]sidechaincompress=threshold=0.02:ratio=8:attack=40:release=600:makeup=1[d];"
                  f"[d][v]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.95[o]")
            subprocess.run([F, "-v", "error", "-y", "-i", str(music), "-i", str(voice_wav), "-filter_complex", fc, "-map", "[o]", "-t", str(TOTAL), "-ar", "44100", "-ac", "2", str(out)], check=True)
        elif music:
            subprocess.run([F, "-v", "error", "-y", "-i", str(music), "-af", f"volume={mvol * 1.6:.2f},apad", "-t", str(TOTAL), "-ar", "44100", "-ac", "2", str(out)], check=True)
        elif voice_wav:
            subprocess.run([F, "-v", "error", "-y", "-i", str(voice_wav), "-t", str(TOTAL), "-ar", "44100", "-ac", "2", str(out)], check=True)
        else:
            return None
        return out
    except Exception as ex:
        print("audio mix failed, silent reel:", str(ex)[:200])
        return None


def make(path, out, k=0):
    """-> caption dict; writes the finished Reel (voice + soft music) to out"""
    hook = HOOKS[k % len(HOOKS)]
    render_clip(path, out, title_of(path), hook, narrate(title_of(path), hook, Path(out).parent / "_voice", k + 7))
    return caption_for(path, k)
