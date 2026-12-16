"""NEW product ideas (not from the banners): Gemini invents a 3D-printable product idea, Gemini image draws a concept picture, the Reel is built from it.
Fallback: a built-in idea list. If image generation fails, the caller uses a banner product instead.
Env: GEMINI_API_KEY, GEMINI_IMAGE_MODEL (optional)."""
import base64, io, json, os, random, re, sys
from pathlib import Path
import requests
from PIL import Image, ImageFilter, ImageOps, ImageChops, ImageDraw

API = "https://generativelanguage.googleapis.com/v1beta"
TEXT_MODELS = ["gemini-3.6-flash", "gemini-3.5-flash", "gemini-3.7-flash"]
IMG_MODELS = [m for m in dict.fromkeys([os.getenv("GEMINI_IMAGE_MODEL") or "", "gemini-3.1-flash-image", "gemini-2.5-flash-image", "gemini-3-pro-image"]) if m]

# (Marathi name, English name, English object description for the picture, tag group)
BUILTIN = [
    ("मोबाईल स्टँड", "Mobile phone stand", "a sculpted phone stand shaped like a lotus", "decor"),
    ("पेन होल्डर", "Desk pen holder", "a geometric desk pen holder with hexagon pattern", "decor"),
    ("की-होल्डर", "Wall key holder", "a wall-mounted key holder shaped like a small house", "decor"),
    ("नेम प्लेट", "Custom name plate", "a modern desk name plate with raised letters and a small lotus", "gift"),
    ("लॅम्पशेड", "Decorative lampshade", "a lattice-pattern table lamp shade glowing warmly", "decor"),
    ("प्लांटर पॉट", "Planter pot", "a faceted geometric planter pot with a small green plant", "decor"),
    ("हेडफोन स्टँड", "Headphone stand", "a curved headphone stand holding headphones", "decor"),
    ("गणपती मूर्ती (मिनी)", "Mini Ganpati idol", "a small detailed Ganpati idol seated on a lotus", "god"),
    ("कार फोन होल्डर", "Car phone holder", "a car dashboard phone holder with a clean modern design", "utility"),
    ("कस्टम ट्रॉफी", "Custom trophy", "a stylish award trophy with an abstract star shape", "gift"),
    ("केबल ऑर्गनायझर", "Cable organizer", "a desk cable organizer with multiple slots", "utility"),
    ("मंदिर दीपमाळ", "Mini deepmala", "a small temple lamp stand (deepmala) with intricate rings", "god"),
    ("कीचेन", "Custom keychain", "a custom 3D name keychain with a small map pin shape", "gift"),
    ("गेअर सेट (प्रोटोटाइप)", "Gear set prototype", "a set of precise interlocking gears, prototype part", "industrial"),
    ("पाण्याची बाटली होल्डर", "Bottle holder", "a wall mounted bottle holder with a clean design", "utility"),
    ("किल्ला मॉडेल", "Fort miniature", "a detailed miniature of a Maratha hill fort on a rock base", "shivaji"),
    ("तोरण / दारावरची पाटी", "Door sign", "a decorative traditional door sign with floral border", "decor"),
    ("शिवमुद्रा", "Shivmudra wall art", "a round wall art of a royal seal with ornate border", "shivaji"),
    ("तुळशी वृंदावन (मिनी)", "Mini Tulsi Vrindavan", "a small Tulsi Vrindavan planter with carved base", "god"),
    ("स्मार्टफोन कॅमेरा स्टँड", "Camera tripod mount", "a sturdy mini tripod adapter for a phone camera", "utility"),
]
TAGS = {"decor": ["#homedecor", "#decor", "#interiordesign", "#deskdecor"], "gift": ["#customgifts", "#giftideas", "#personalizedgifts", "#birthdaygift"],
        "god": ["#murti", "#devghar", "#devotionalart", "#homedecor"], "utility": ["#utilitydesign", "#smarthome", "#customdesign", "#madeinindia"],
        "industrial": ["#prototyping", "#cad", "#industrialdesign", "#manufacturing"], "shivaji": ["#shivrajya", "#jaishivray", "#maratha", "#fortsofmaharashtra"]}


def _gen_text(prompt):
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        return None
    for m in TEXT_MODELS:
        try:
            r = requests.post(f"{API}/models/{m}:generateContent", headers={"x-goog-api-key": key}, timeout=90,
                              json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 1.0, "responseMimeType": "application/json"}})
            if r.ok:
                return r.json()["candidates"][0]["content"]["parts"][0]["text"]
        except Exception as ex:
            print("idea text failed:", m, str(ex)[:100], file=sys.stderr)
    return None


def new_idea(seed, used):
    """-> dict like a catalog product (key, mr, en, cat='idea', group, prompt)"""
    rg = random.Random(seed)
    t = _gen_text("Invent ONE new, practical or decorative product that a 3D printing studio in Kolhapur, India could print (home decor, desk items, gifts, devotional items, "
                  "festival items, utility, small industrial parts). NOT a brand, NOT a movie/cartoon/game character, no logos. Avoid these already used: " + ", ".join(list(used)[-25:]) +
                  '. Reply JSON: {"mr":"short Marathi name (Devanagari, English words allowed)","en":"English name","prompt":"one sentence describing the object visually, for an image model","group":"decor|gift|god|utility|industrial|shivaji"}')
    idea = None
    if t:
        try:
            j = json.loads(re.sub(r"^```\w*|```$", "", t.strip()))
            if isinstance(j, list):
                j = j[0]
            if j.get("mr") and j.get("en") and j.get("prompt") and j["en"].lower() not in {u.lower() for u in used}:
                idea = (j["mr"], j["en"], j["prompt"], j.get("group") if j.get("group") in TAGS else "decor")
        except Exception:
            pass
    if not idea:
        left = [b for b in BUILTIN if b[1].lower() not in {u.lower() for u in used}] or BUILTIN
        idea = rg.choice(left)
    mr, en, pr, grp = idea
    return {"key": "idea " + en.lower(), "mr": mr, "en": en, "cat": "idea", "group": grp, "prompt": pr, "path": None, "excluded": False}


def draw(idea, out):
    """Gemini image -> out (PNG). Raises when no model works."""
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("no GEMINI_API_KEY")
    prompt = (f"Product photo of {idea['prompt']}, 3D printed in matte white PLA plastic with fine visible detail, placed on a warm wooden table, soft studio lighting, "
              "shallow depth of field, dark blue blurred background, centered, square composition, no text, no watermark, no logo, no people.")
    errs = []
    for m in IMG_MODELS:
        try:
            r = requests.post(f"{API}/models/{m}:generateContent", headers={"x-goog-api-key": key}, timeout=180,
                              json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"responseModalities": ["IMAGE"]}})
        except Exception as ex:
            errs.append(f"{m}: {str(ex)[:60]}"); continue
        if r.ok:
            for p in r.json().get("candidates", [{}])[0].get("content", {}).get("parts", []):
                d = p.get("inlineData") or p.get("inline_data")
                if d and d.get("data"):
                    Image.open(io.BytesIO(base64.b64decode(d["data"]))).convert("RGB").save(out)
                    return out
            errs.append(f"{m}: no image")
        else:
            errs.append(f"{m}: {r.status_code} {r.text[:80]}")
    raise RuntimeError("image generation failed: " + " | ".join(errs[-3:]))


def cad_look(im):
    """blue hologram / CAD wireframe look made from the picture itself (edges + grid)"""
    g = ImageOps.autocontrast(im.convert("L").filter(ImageFilter.GaussianBlur(1.2)))
    e = ImageOps.autocontrast(g.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(.6)))
    e = e.point(lambda v: min(255, int(v * 2.6)))
    w, h = im.size
    base = Image.new("RGB", (w, h), (8, 24, 52))
    d = ImageDraw.Draw(base)
    for x in range(0, w, max(24, w // 20)):
        d.line((x, 0, x, h), fill=(16, 46, 88))
    for y in range(0, h, max(24, w // 20)):
        d.line((0, y, w, y), fill=(16, 46, 88))
    glow = Image.merge("RGB", (e.point(lambda v: v // 6), e.point(lambda v: int(v * .85)), e.point(lambda v: v)))
    out = ImageChops.add(base, glow)
    return ImageChops.add(out, glow.filter(ImageFilter.GaussianBlur(5)))
