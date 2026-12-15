# 3DAstra – रोजचे Instagram Reels (ऑटोमॅटिक)

बॅनरवरूनच Reel बनतो: **हुक → कल्पना/CAD → थर थर प्रिंटिंग → तयार प्रॉडक्ट → संपर्क + फॉलो**. मराठी आवाज (Gemini), बॅकग्राउंड म्युझिक (कोडने बनवलेले, कॉपीराइट-फ्री), मराठी कॅप्शन + 3D printing / design / Kolhapur हॅशटॅग्स, पहिली कमेंट आपोआप.

## सेटअप (3D_Astra रेपोमध्येच)
1. या झिपमधील सर्व फाइल्स (`.py`, `fonts/`, `requirements.txt`, `.github/`) तुमच्या `3D_Astra` रेपोच्या रूटमध्ये अपलोड करा (बॅनर तिथेच राहू द्या).
2. Settings → Secrets and variables → Actions → **Secrets**: `IG_USER_ID`, `IG_ACCESS_TOKEN`, `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_UPLOAD_PRESET`, `GEMINI_API_KEY`.
3. Actions → **3DAstra MANUAL post** → Run workflow → `dry_run` ✔ → पहिली चाचणी (फक्त बनवतो, पोस्ट नाही). Output artifact मध्ये MP4 पाहा.
4. नंतर `dry_run` बंद करून `count 1` → खरी पोस्ट.
5. रोजचे ऑटो-पोस्ट: दिवसाला 2 Reels (दुपारी 12–2, संध्याकाळी 7–9:30). बदलायचे: Variables → `ASTRA_PER_DAY` = 1, 2 किंवा 3. GitHub schedule कधी कधी चुकतो, म्हणून cron-job.org चा ट्रिगर वापरा (आधीच्या रेपोसारखाच).

## ट्रेंडिंग गाणी – खरी गोष्ट
Instagram API ने ट्रेंडिंग/कॉपीराइट गाणी जोडता येत नाहीत; तशी गाणी ऑटो-पोस्टमध्ये टाकल्यास रील काढले जाऊ शकते. म्हणून:
- **ऑटो-पोस्ट**: मराठी आवाज + स्वतःचे कॉपीराइट-फ्री म्युझिक.
- **ट्रेंडिंग गाणे हवे तेव्हा**: प्रत्येक रेंडरमध्ये `*_trend.mp4` (आवाज/म्युझिक नसलेला व्हिडिओ) मिळतो (Actions → output artifact). तो Instagram अॅपमध्ये अपलोड करा, तिथून ट्रेंडिंग गाणे निवडा, कॅप्शन `*.txt` मधून कॉपी करा.

## प्रॉडक्ट्स
- नावे बॅनरच्या फाइलनावावरून; मराठी नावे `catalog.py` मधील `NAMES` मध्ये बदलता येतात.
- **Marvel** (Captain America, Hulk, Iron Man, Thor, Dr Doom, Avengers) बाय डिफॉल्ट वगळले आहेत: त्या कंपनीचे ट्रेडमार्क, पोस्ट काढली जाऊ शकते/अकाउंटला धोका. हवे असल्यास `exclude.txt` फाइल बनवा (रिकामी चालेल) – तेव्हा ही यादी वापरली जाते.
- प्रत्येक बॅनर एकदा वापरून झाला की पुन्हा सुरुवात.
- नवीन बॅनर टाकले की तेही आपोआप येतात (`.png/.jpg`, रूट किंवा `assate/` मध्ये).

## फाइल्स
`post.py` (रोज/मॅन्युअल) · `reel.py` (व्हिडिओ) · `catalog.py` (नावे, हुक्स, कॅप्शन, हॅशटॅग्स) · `voice.py` · `music.py` · `ig.py` · `slots.py`/`due.py` (वेळा).
Variables (ऐच्छिक): `GEMINI_TTS_VOICE` (Orus/Charon/Puck…), `ASTRA_PER_DAY`, `ASTRA_TTS=edge` (फक्त Edge आवाज).
