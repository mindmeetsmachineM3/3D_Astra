# 3DAstra – रोजचे Instagram Reels (ऑटोमॅटिक)

बॅनरवरूनच Reel बनतो: **हुक → कल्पना/CAD → थर थर प्रिंटिंग → तयार प्रॉडक्ट → संपर्क + फॉलो**. मराठी आवाज (Gemini), बॅकग्राउंड म्युझिक (कोडने बनवलेले, कॉपीराइट-फ्री), मराठी कॅप्शन + 3D printing / design / Kolhapur हॅशटॅग्स, पहिली कमेंट आपोआप.

## सेटअप (3D_Astra रेपोमध्येच)
1. या झिपमधील सर्व फाइल्स (`.py`, `fonts/`, `requirements.txt`, `.github/`) तुमच्या `3D_Astra` रेपोच्या रूटमध्ये अपलोड करा (बॅनर तिथेच राहू द्या).
2. Settings → Secrets and variables → Actions → **Secrets**: `IG_USER_ID`, `IG_ACCESS_TOKEN`, `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_UPLOAD_PRESET`, `GEMINI_API_KEY`.
3. Actions → **3DAstra MANUAL post** → Run workflow → `dry_run` ✔ → पहिली चाचणी (फक्त बनवतो, पोस्ट नाही). Output artifact मध्ये MP4 पाहा.
4. नंतर `dry_run` बंद करून `count 1` → खरी पोस्ट.
5. रोजचे ऑटो-पोस्ट: दिवसाला 6 Reels (सकाळी 9 ते रात्री 10, रँडम वेळा). बदलायचे: Variables → `ASTRA_PER_DAY` = 1, 2, 3 किंवा 6. GitHub schedule कधी कधी चुकतो, म्हणून cron-job.org चा ट्रिगर वापरा (आधीच्या रेपोसारखाच).

## ट्रेंडिंग गाणी – खरी गोष्ट
Instagram API ने ट्रेंडिंग/कॉपीराइट गाणी जोडता येत नाहीत; तशी गाणी ऑटो-पोस्टमध्ये टाकल्यास रील काढले जाऊ शकते. म्हणून:
- **ऑटो-पोस्ट**: मराठी आवाज + स्वतःचे कॉपीराइट-फ्री म्युझिक.
- **ट्रेंडिंग गाणे हवे तेव्हा**: Variable `ASTRA_TREND`=1 ठेवल्यास प्रत्येक रेंडरमध्ये `*_trend.mp4` (आवाज/म्युझिक नसलेला व्हिडिओ) मिळतो (Actions → output artifact). तो Instagram अॅपमध्ये अपलोड करा, तिथून ट्रेंडिंग गाणे निवडा, कॅप्शन `*.txt` मधून कॉपी करा.

## प्रॉडक्ट्स
- नावे बॅनरच्या फाइलनावावरून; मराठी नावे `catalog.py` मधील `NAMES` मध्ये बदलता येतात.
- सगळे बॅनर (assate मधले सुद्धा) वापरले जातात. सुपरहिरो मॉडेल्सचे नाव/कॅरेक्टरचे नाव व्हिडिओ-कॅप्शन-हॅशटॅगमध्ये येत नाही, फक्त "सुपरहिरो मॉडेल". एखादा बॅनर वगळायचा तर `exclude.txt` मध्ये फाइलनाव (एका ओळीत एक) लिहा.
- प्रत्येक बॅनर एकदा वापरून झाला की पुन्हा सुरुवात.
- नवीन बॅनर टाकले की तेही आपोआप येतात (`.png/.jpg`, रूट किंवा `assate/` मध्ये).

## फाइल्स
`post.py` (रोज/मॅन्युअल) · `reel.py` (व्हिडिओ) · `catalog.py` (नावे, हुक्स, कॅप्शन, हॅशटॅग्स) · `voice.py` · `music.py` · `ig.py` · `slots.py`/`due.py` (वेळा).
Variables (ऐच्छिक): `GEMINI_TTS_VOICE` (Orus/Charon/Puck…), `ASTRA_PER_DAY`, `ASTRA_TTS=edge` (फक्त Edge आवाज).

## नवीन ideas (बॅनरमध्ये नसलेले प्रॉडक्ट्स)
- Gemini रोज नवीन 3D-print करता येणारी idea (घर-डेकोर, गिफ्ट, देवघर, utility, industrial) शोधतो, Gemini image concept चित्र काढतो, आणि त्यावरून Reel बनतो (CAD hologram चित्रावरूनच बनतो).
- हे "Concept design" म्हणून दाखवले जाते आणि कॅप्शनमध्ये "(नवीन concept design)" लिहिले जाते: चित्र AI चे आहे, खरी प्रिंट नाही, हे प्रामाणिकपणे सांगितले आहे.
- पोस्ट्स आलटून पालटून येतात: बॅनरचे प्रॉडक्ट, नवीन idea, बॅनर, नवीन idea... (दिवसाला 6: 3 बॅनर + 3 नवीन ideas). फक्त नवीन ideas हव्या तर `ASTRA_ONLY_IDEAS=1`.
- चित्र बनले नाही तर त्या दिवशी बॅनरचे प्रॉडक्ट वापरले जाते. Image model बदलायचे असल्यास Variable `GEMINI_IMAGE_MODEL`.


## Tumche model clips (models/ folder)  – NAVA
1. GitHub repo madhe **models** naavacha folder ahe. Navin model cha video (turntable/360 clip, mp4) tyat upload kara: **Add file > Upload files** > clip drag kara > Commit.
2. **File cha naav = reel cha title.** Udaharan: `तुकाराम महाराज.mp4` => reel var "तुकाराम महाराज" disel ani caption madhe tech naav yeil. Naav chukla asel tar file var click > pencil (rename) > naav badla > Commit.
   - Kram thevayla naava adhi number lava: `15 गणपती मूर्ती.mp4` (number title madhe disnar nahi).
3. Baki sagla automatic: black patti kaadhne, zoom, sharpen, hook text, 360° badge, title card, shevti "STL / design hava asel tar contact kara" card, Marathi caption + hashtags + first comment.
4. Roj kiti clips: default **2 clips + baki banner/idea**. Badalayla: Settings > Secrets and variables > Actions > Variables > `ASTRA_CLIPS_PER_DAY` (0 = clips nako, 6 = sagle clips).
5. Test: Actions > 3DAstra auto-post > Run workflow > **dry_run** ani **only_clips** tick kara. Output artifact madhe mp4 + caption (.txt) milel. Post hot nahi.
6. Post zalelya clips `state.json` madhe nond hotat, punha post hot nahit. Clip parat post karaychi asel tar `state.json` madhun `clips_done` madhe tya file cha naav kaadha.

## Tumchya ideas (ideas.py)
- `ideas.py` madhe `BUILTIN` list madhe tumchya 200+ ideas ahet. **Aata aadhi tyach ideas vaparlya jatat** (random kram, ek idea parat yenar nahi). Sagalya sampalya tarach Gemini navin ideas banavto.
- Navin ideas jodayla: `ideas.py` ughda > pencil > `BUILTIN` chya shevti (`]` chya aadhi) navin oli takaa, format: `("मराठी नाव", "English name", "object cha short English description", "decor"),` > Commit. Group: decor, gift, god, utility, industrial, shivaji, (character/movie/car groups pan chalatat).
- Gemini ideas pahijet tar variable `ASTRA_GEMINI_IDEAS` = 1 thava.
