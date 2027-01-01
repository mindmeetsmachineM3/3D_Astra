"""3DAstra daily Reels. Picks the next product (rotation, no repeat until all are used), makes the Reel from its banner, posts it with caption + first comment.
python post.py            post what is due (catch-up of overdue slots)
python post.py --now N    post N Reels right now
python post.py --dry-run  build only (output/), no posting
python post.py --diagnose check Instagram / Cloudinary / Gemini
python post.py --fake
Reels alternate: banner product, new idea, banner product, ... (ASTRA_ONLY_IDEAS=1 = only new ideas)
Your own model clips: put them in the models/ folder (file name = title). They are edited and posted first (ASTRA_CLIPS_PER_DAY, default 2). ASTRA_ONLY_CLIPS=1 = only clips (test).     silent preview (no Gemini voice)"""
import json, os, random, shutil, sys, traceback
from datetime import datetime, timedelta, timezone
from pathlib import Path

import catalog, clips, reel, slots

ROOT = Path(__file__).parent
STATE = ROOT / "state.json"
OUT = ROOT / "output"
IST = timezone(timedelta(hours=5, minutes=30))


def load():
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save(st):
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")


def pick(st):
    cat = [c for c in catalog.find_banners() if not c["excluded"]]
    if not cat:
        raise SystemExit("no banners found (png/jpg in the repo root or in the assate/ folder)")
    used = set(st.get("used", []))
    left = [c for c in cat if c["key"] not in used]
    if not left:
        st["used"], left = [], cat
    random.Random(st.get("count", 0) * 7919 + len(cat)).shuffle(left)
    return left[0]


def pick_idea(st, today, fake):
    """a NEW idea + concept picture; None when the picture cannot be made (then a banner product is used)"""
    import ideas
    try:
        idea = ideas.new_idea(f"{today}-{st.get('count', 0)}", st.get("ideas", []))
        if fake:
            raise RuntimeError("fake mode")
        OUT.mkdir(exist_ok=True)
        idea["image"] = str(ideas.draw(idea, OUT / f"idea_{st.get('count', 0)}.png"))
        return idea
    except Exception as ex:
        print("new idea skipped:", str(ex)[:200])
        return None


def pick_clip(st):
    left = [f for f in clips.find_clips(ROOT) if f.name not in st.get("clips_done", [])]
    return left[0] if left else None


def want_clip(st, force):
    """own model clips get their share of the day (default 2 of 6), spread over the day"""
    if pick_clip(st) is None:
        return False
    if force or os.getenv("ASTRA_ONLY_CLIPS") == "1":
        return True
    per = max(0, int(os.getenv("ASTRA_CLIPS_PER_DAY") or 2))
    if per == 0 or st.get("clips_today", 0) >= per:
        return False
    spacing = max(1, 6 // per)
    return len(st.get("done", [])) % spacing == spacing // 2


def post_clip(st, today, dry, tag):
    f = pick_clip(st)
    OUT.mkdir(exist_ok=True)
    stem = f"{today.replace('-', '')}_{tag}_clip{len(st.get('clips_done', [])) + 1:02d}"
    mp4 = OUT / f"{stem}.mp4"
    tx = clips.make(f, mp4, len(st.get("clips_done", [])))
    (OUT / f"{stem}.txt").write_text(f"{clips.title_of(f)}\n\n" + tx["caption"] + "\n\n--- first comment ---\n" + tx["first_comment"], encoding="utf-8")
    print(f"built {mp4.name} from models/{f.name}")
    if dry:
        return True
    import ig
    mid = ig.reel(str(mp4), tx["caption"])
    ig.comment(mid, tx["first_comment"])
    st.setdefault("clips_done", []).append(f.name)
    st["clips_today"] = st.get("clips_today", 0) + 1
    print("POSTED CLIP", f.name, mid)
    return True


def make_and_post(st, today, dry, fake, tag, force_clip=False):
    if want_clip(st, force_clip):
        return post_clip(st, today, dry, tag)
    prod = None
    want_idea = st.get("next", "banner") == "idea" or os.getenv("ASTRA_ONLY_IDEAS") == "1"      # strict alternation: banner, new idea, banner, new idea...
    if want_idea:
        prod = pick_idea(st, today, fake)
    is_idea = prod is not None
    if not is_idea:
        prod = pick(st)
    OUT.mkdir(exist_ok=True)
    stem = f"{today.replace('-', '')}_{tag}_{prod['key'].replace(' ', '_')[:40]}"
    mp4 = OUT / f"{stem}.mp4"
    info = reel.render(prod, mp4, today + tag, fake=fake, tmp=ROOT / "tmp")
    tx = info["tx"]
    (OUT / f"{stem}.txt").write_text(tx["caption"] + "\n\n--- first comment ---\n" + tx["first_comment"], encoding="utf-8")
    print(f"built {mp4.name} voice={info['voice']} {info['total']:.1f}s")
    if dry:
        return True
    import ig
    mid = ig.reel(str(mp4), tx["caption"])
    ig.comment(mid, tx["first_comment"])
    if is_idea:
        st.setdefault("ideas", []).append(prod.get("src_en") or prod["en"])
    else:
        st.setdefault("used", []).append(prod["key"])
    st["count"] = st.get("count", 0) + 1
    st["next"] = "banner" if is_idea else "idea"
    print("POSTED", "IDEA" if is_idea else "BANNER", prod["key"], mid)
    return True


def main():
    a = sys.argv[1:]
    if "--diagnose" in a:
        import ig
        return ig.diagnose()
    dry, fake = "--dry-run" in a, "--fake" in a
    now = datetime.now(IST)
    today, hm = now.strftime("%Y-%m-%d"), now.strftime("%H:%M")
    st = load()
    if st.get("day") != today:
        st["day"], st["done"], st["clips_today"] = today, [], 0
    st.setdefault("done", [])
    if "--now" in a:
        i = a.index("--now")
        n = int(a[i + 1]) if i + 1 < len(a) and a[i + 1].isdigit() else 1
        todo = [(f"m{k}", None) for k in range(n)]
    else:
        todo = [(f"s{i}", i) for i, t in enumerate(slots.times(today)) if i not in st["done"] and t <= hm][: int(os.getenv("ASTRA_MAX_PER_RUN") or 3)]
    if not todo:
        print("nothing due. plan today:", slots.times(today))
        return
    for tag, idx in todo:
        try:
            make_and_post(st, today, dry, fake, tag, "--clip" in a)
            if idx is not None and not dry:
                st["done"].append(idx)
        except Exception as ex:
            traceback.print_exc()
            print("FAILED", tag, str(ex)[:300])
            try:
                import ig
                if isinstance(ex, ig.TokenError):
                    print("Instagram token expired: regenerate IG_ACCESS_TOKEN"); break
            except Exception:
                pass
        if not dry:
            save(st)
    if not dry:
        save(st)


if __name__ == "__main__":
    main()
