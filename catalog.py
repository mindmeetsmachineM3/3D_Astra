"""Product catalogue + Marathi text for 3DAstra: names, hooks (curiosity), narration lines, captions and hashtags.
Banners are read from the repo (PNG/JPG in the main folder and in assate/). The product name comes from the file name; edit NAMES to correct a name.
Marvel characters are listed in EXCLUDE: they are other companies' trademarks, and Instagram can remove such posts. Edit exclude.txt if you decide otherwise."""
import random
from pathlib import Path

ROOT = Path(__file__).parent
PHONE = "+91 9146427108"
EMAIL = "3dastrainnovation@gmail.com"
HANDLE = "3dastra_global_innovation"
CITY = "कोल्हापूर"

# file name (lower case, no extension) -> (Marathi name, English name, category)
NAMES = {
    "chatrapati shivaji maharaj ashwarudh": ("छत्रपती शिवाजी महाराज (अश्वारूढ)", "Chhatrapati Shivaji Maharaj on horse", "shivaji"),
    "ch shivaji maharaj afajal cha kotala kadtana": ("छत्रपती शिवाजी महाराज (प्रतापगड प्रसंग)", "Chhatrapati Shivaji Maharaj, Pratapgad episode", "shivaji"),
    "ch sambhaji maharaj ashwarudh": ("छत्रपती संभाजी महाराज (अश्वारूढ)", "Chhatrapati Sambhaji Maharaj on horse", "sambhaji"),
    "ch sambhaji maharaj ani siwha fight": ("छत्रपती संभाजी महाराज आणि सिंह", "Chhatrapati Sambhaji Maharaj and the lion", "sambhaji"),
    "devi annapurna": ("देवी अन्नपूर्णा", "Devi Annapurna", "god"),
    "panch mukhe hanuman ji": ("पंचमुखी हनुमान", "Panchmukhi Hanuman", "god"),
    "ram sita lakshman hanuman ji": ("राम-सीता-लक्ष्मण-हनुमान", "Ram Sita Lakshman Hanuman", "god"),
    "hunuman ji seating position": ("हनुमान (बैठी मूर्ती)", "Hanuman seated", "god"),
    "standing hanuman ji": ("उभे हनुमान", "Hanuman standing", "god"),
    "mata laxami": ("माता लक्ष्मी", "Mata Lakshmi", "god"),
    "mata padmavati": ("माता पद्मावती", "Mata Padmavati", "god"),
    "shree datta": ("श्री दत्त", "Shree Datta", "god"),
    "bal swarup datta": ("बालस्वरूप दत्त", "Bal Swarup Datta", "god"),
    "standing dattatry": ("उभे श्री दत्तात्रेय", "Shree Dattatreya standing", "god"),
    "shree ganesh ji": ("श्री गणेश", "Shree Ganesh", "god"),
    "shree narsiwha on lotus": ("श्री नृसिंह (कमळावर)", "Shree Narsimha on lotus", "god"),
    "shree narsiwha": ("श्री नृसिंह", "Shree Narsimha", "god"),
    "bhagaan parshuram": ("भगवान परशुराम", "Bhagwan Parshuram", "god"),
    "shree mahadev": ("श्री महादेव", "Shree Mahadev", "god"),
    "mahadev ji sobat nandi maharaj": ("महादेव आणि नंदी", "Mahadev with Nandi", "god"),
    "vitthal rukumai": ("विठ्ठल-रुक्मिणी", "Vitthal Rukmini", "god"),
    "shree 1008 mahavir bhagwan on lotus": ("श्री १००८ भगवान महावीर (कमळावर)", "Bhagwan Mahavir on lotus", "jain"),
    "shree 1008 mahavir bhagwan": ("श्री १००८ भगवान महावीर", "Bhagwan Mahavir", "jain"),
    "bhagwan shree 1008 parshwanath": ("श्री १००८ भगवान पार्श्वनाथ", "Bhagwan Parshwanath", "jain"),
    "bhagwan bahubali on lotus": ("भगवान बाहुबली (कमळावर)", "Bhagwan Bahubali on lotus", "jain"),
    "bhagwan bahubali": ("भगवान बाहुबली", "Bhagwan Bahubali", "jain"),
    "santh balumama": ("संत बाळूमामा", "Sant Balumama", "saint"),
    "swami samarth": ("स्वामी समर्थ", "Swami Samarth", "saint"),
    "swami vivekanand": ("स्वामी विवेकानंद", "Swami Vivekananda", "saint"),
    "captain america": ("सुपरहिरो मॉडेल", "Superhero model", "hero"),
    "drdoom": ("सुपरहिरो मॉडेल", "Superhero model", "hero"),
    "hulk": ("सुपरहिरो मॉडेल", "Superhero model", "hero"),
    "ironman": ("सुपरहिरो मॉडेल", "Superhero model", "hero"),
    "thor": ("सुपरहिरो मॉडेल", "Superhero model", "hero"),
    "couple statue": ("कपल स्टॅच्यू", "Couple statue", "custom"),
    "family statue": ("फॅमिली स्टॅच्यू", "Family statue", "custom"),
    "car key holder in car design": ("कार डिझाईन की-होल्डर", "Car-design key holder", "utility"),
    "blade storage": ("ब्लेड स्टोरेज बॉक्स", "Blade storage box", "utility"),
    "industrail parts": ("इंडस्ट्रियल पार्ट्स", "Industrial parts", "industrial"),
    "industrail parts reverse engineering": ("इंडस्ट्रियल पार्ट्स (रिव्हर्स इंजिनिअरिंग)", "Industrial parts (reverse engineering)", "industrial"),
}
EXCLUDE = set()      # nothing is skipped by default (add names to exclude.txt to skip a banner)

HOOKS = {   # curiosity first: the viewer must want to see the end. Marathi, short.
    "god": ["ही मूर्ती हाताने कोरलेली नाही... मग कशी बनली?", "इतकी बारीक कलाकुसर... machine ने कशी?", "देवघरातली मूर्ती layer by layer कशी बनते, बघा!", "ही मूर्ती किती layers मध्ये बनली असेल? Guess करा!"],
    "jain": ["ही मूर्ती हाताने कोरलेली नाही... मग कशी बनली?", "इतकी शांत, इतकी बारीक... ही कशी बनली?", "एक idea, आणि layer by layer मूर्ती! बघा कशी?"],
    "saint": ["ही मूर्ती हाताने कोरलेली नाही... मग कशी बनली?", "Computer वरच्या design पासून हातातल्या मूर्तीपर्यंत... बघा!", "इतकी हुबेहूब मूर्ती machine ने कशी बनते?"],
    "shivaji": ["छत्रपतींची ही मूर्ती... स्क्रीनवरून थेट तुमच्या हातात!", "इतकी बारीक कलाकुसर... machine ने कशी? शेवटपर्यंत बघा!", "ही मूर्ती कशी जन्माला आली, ते बघा!"],
    "sambhaji": ["शंभूराजांची ही मूर्ती... कशी बनली? बघा!", "Computer वर design, आणि मग layer by layer मूर्ती! पाहा कशी?", "इतकी जिवंत मूर्ती machine ने कशी? शेवटपर्यंत बघा!"],
    "hero": ["असे superhero models बनवायला किती वेळ लागतो? बघा!", "ही action figure machine ने कशी बनते? शेवटपर्यंत बघा!", "तुमच्या favourite superhero चं model, तुमच्या हातात!"],
    "idea": ["ही वस्तू आज कुठेच मिळणार नाही... आम्ही बनवू शकतो! बघा", "नवीन idea: {en}! कशी बनते बघा", "तुम्हाला अशी {en} हवी आहे का? बघा कशी बनते!", "हे आमचं नवीन concept: {en}. शेवटपर्यंत बघा!"],
    "custom": ["अशी मूर्ती कशी बनते? शेवटपर्यंत बघा!", "तुमच्या आठवणींना असं रूप मिळालं तर? बघा कसं!", "हे बघून विश्वास बसणार नाही... ही machine ने बनली!"],
    "utility": ["रोजच्या वापराची ही वस्तू... कशी बनली? बघा!", "ही वस्तू दुकानात मिळणार नाही... आम्ही बनवतो! बघा कशी?", "तुमची कल्पना, आमचं प्रिंटर... पाहा काय बनलं!"],
    "industrial": ["बाजारात न मिळणारा पार्ट? आम्ही बनवतो! बघा कसा?", "हा पार्ट कसा बनतो? शेवटपर्यंत बघा!", "एक idea, आणि layer by layer तयार part! बघा!"],
}
IDEA = ["सुरुवात होते एका idea पासून. आधी computer वर त्याचं 3D design बनतं.", "आधी एक idea, मग computer वर 3D design आणि CAD model तयार होतं."]
TO_PRINTER = ["मग हे design आमच्या 3D printer मध्ये जातं.", "यानंतर ही file आमच्या 3D printer ला दिली जाते."]
PRINT = ["आणि printer layer by layer, अगदी बारकाईने, तुमचं product तयार करतो.", "Printer layer by layer material रचत जातो, आणि पाहता पाहता shape तयार होतो."]
READY = ["आणि ही आहे तयार {name}! बघा किती detailing आहे.", "हीच ती तयार {name}! किती सुंदर finishing आहे बघा."]
USE = ["घरासाठी, office साठी किंवा gift साठी, तुमच्या मनासारखं custom design मिळतं.", "Home decor, gift किंवा business, तुम्हाला हवं तसं custom design बनवून मिळतं."]
CTA = ["तुमच्याकडे काही idea आहे? आम्हाला सांगा, आम्ही ती तयार करू. आता contact करा आणि follow करा!", "तुमची idea आम्हाला सांगा, आम्ही ती कोल्हापुरात तयार करू. आत्ताच contact करा आणि follow करा!"]
QUESTIONS = ["तुम्हाला पुढची कोणती मूर्ती किंवा वस्तू हवी? कमेंट करा 👇", "तुमच्या मनात कोणती आयडिया आहे? कमेंटमध्ये सांगा 👇", "ही वस्तू तुम्हाला कुठे ठेवायला आवडेल? कमेंट करा 👇"]

BASE_TAGS = ["#3dprinting", "#3dprintingindia", "#3dprintedart", "#3dmodeling", "#productdesign", "#3dastra", "#ideatoobject", "#kolhapur", "#kolhapurkar", "#kolhapurcity", "#maharashtra", "#marathi"]
CAT_TAGS = {
    "god": ["#murti", "#devghar", "#devotionalart", "#homedecor", "#giftideas"],
    "jain": ["#jainism", "#jainmurti", "#mahavir", "#homedecor", "#giftideas"],
    "saint": ["#murti", "#sant", "#homedecor", "#giftideas", "#devotionalart"],
    "shivaji": ["#chhatrapatishivajimaharaj", "#jaishivray", "#shivajimaharaj", "#maratha", "#shivrajya"],
    "sambhaji": ["#chhatrapatisambhajimaharaj", "#shambhuraje", "#jaishivray", "#maratha", "#shivajimaharaj"],
    "hero": ["#superhero", "#actionfigure", "#3dprintedfigure", "#collectibles", "#giftideas"],
    "custom": ["#customgifts", "#giftideas", "#personalizedgifts", "#homedecor", "#statue"],
    "utility": ["#customdesign", "#giftideas", "#keyholder", "#homedecor", "#madeinindia"],
    "industrial": ["#prototyping", "#reverseengineering", "#industrialdesign", "#cad", "#manufacturing"],
}


def _norm(name):
    return " ".join(Path(name).stem.lower().replace("_", " ").replace("-", " ").split())


def find_banners():
    """-> list of dicts (unique by name), skipping empty / unreadable files and the excluded ones"""
    from PIL import Image
    seen, out = {}, []
    ex = set(EXCLUDE)
    exf = ROOT / "exclude.txt"
    if exf.exists():
        ex = {_norm(x) for x in exf.read_text(encoding="utf-8").splitlines() if x.strip() and not x.startswith("#")}
    for folder in (ROOT, ROOT / "assate", ROOT / "banners"):
        if not folder.is_dir():
            continue
        for p in sorted(folder.iterdir()):
            if p.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp") or _norm(p.name) in seen or p.stat().st_size < 50_000:
                continue
            try:
                with Image.open(p) as im:
                    im.verify()
            except Exception:
                continue
            key = _norm(p.name)
            seen[key] = 1
            mr, en, cat = NAMES.get(key, (p.stem.replace("_", " ").title(), p.stem.replace("_", " ").title(), "god"))
            out.append({"key": key, "path": str(p), "mr": mr, "en": en, "cat": cat, "excluded": key in ex})
    return out


def texts(prod, seed):
    """everything the Reel says and writes for one product (the same seed gives the same text)"""
    rg = random.Random(f"{seed}-{prod['key']}")
    hook = rg.choice(HOOKS.get(prod["cat"], HOOKS["god"])).replace("{en}", prod["en"])
    lines = [hook, rg.choice(IDEA), rg.choice(TO_PRINTER), rg.choice(PRINT), rg.choice(READY).format(name=prod["mr"]), rg.choice(USE), rg.choice(CTA)]
    import ideas
    tags = BASE_TAGS + (ideas.TAGS.get(prod.get("group"), []) + ["#newidea", "#concept"] if prod["cat"] == "idea" else CAT_TAGS.get(prod["cat"], []))
    rg.shuffle(tags)
    q = rg.choice(QUESTIONS)
    caption = (f"{hook}\n\n"
               f"🔹 {prod['mr']}" + (" (नवीन concept design)" if prod["cat"] == "idea" else "") + "\n"
               f"✅ तुमची idea → CAD design → 3D प्रिंट → तयार प्रॉडक्ट\n"
               f"📍 {CITY}\n"
               f"📞 ऑर्डर / चौकशी: {PHONE}\n"
               f"📧 {EMAIL}\n\n"
               f"{q}\n"
               f"💾 सेव्ह करा आणि मित्रांना पाठवा 🙏\n\n"
               + " ".join(tags[:15]))
    return {"hook": hook, "lines": lines, "caption": caption[:2150], "question": q,
            "first_comment": f"{q}\nतुमची आयडिया सांगा, आम्ही बनवू! 📞 {PHONE}"}
