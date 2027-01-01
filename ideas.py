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
    ("पेन होल्डर", "Desk pen holder", "a geometric desk pen holder with hexagon pattern", "decor"),
    ("की-होल्डर", "Wall key holder", "a wall-mounted key holder shaped like a small house", "decor"),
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
    # --- SHIVAJI / MARATHA HERITAGE ---
    ("रायगड मेघडंबरी मॉडेल", "Raigad Meghdambari miniature", "an intricate miniature of the ornate domed canopy and royal throne of Raigad fort with carved pillars", "shivaji"),
    ("भवानी तलवार आणि ढाल स्टँड", "Bhavani sword and shield stand", "a miniature ceremonial Maratha sword resting on a sculpted shield with filigree engravings on a desk base", "shivaji"),
    ("राजगड बालेकिल्ला डायोरामा", "Rajgad Balekilla diorama", "a multi-tiered mountain citadel miniature with detailed fortified walls, bastions, and rock textures", "shivaji"),
    ("सिंधुदुर्ग जलदुर्ग मॉडेल", "Sindhudurg sea fort model", "a detailed coastal island fort miniature surrounded by sculpted ocean waves and curved defensive walls", "shivaji"),
    ("मावळा योद्धा शिल्प", "Maratha Mavala warrior bust", "a highly detailed bust of a Maratha warrior wearing a traditional pagadi turban and textured armor", "shivaji"),
    ("राजमुद्रा लिथोफेन दिवा", "Rajmudra lithophane lamp", "a curved backlit 3D lithophane cylinder glowing warmly to reveal the royal Maratha seal and forts", "shivaji"),
    ("प्रतापगड तोफ मॉडेल", "Pratapgad cannon miniature", "an articulated historical cannon replica mounted on a detailed spoked-wheel carriage", "shivaji"),
    ("वाघनखे डिस्प्ले मॉडेल", "Wagh Nakh display replica", "a museum-style miniature set of royal tiger claws mounted on an engraved ceremonial stand", "shivaji"),
    ("शिवकालीन नाणी संग्रह पेटी", "Maratha coin collector box", "a hinged ornamental treasure box with an embossed Shivrai coin motif and fitted interior slots", "shivaji"),
    ("राज्याभिषेक सिंहासन शिल्प", "Coronation throne miniature", "an ornate multi-stepped royal throne replica featuring sculpted lions and a carved canopy", "shivaji"),
    # --- GOD / SPIRITUAL ---
    ("अष्टविनायक मंदिर प्रतिकृती", "Ashtavinayak temple miniature", "a detailed traditional Hemadpanti-style temple miniature with a carved shikhara dome and stone steps", "god"),
    ("विठ्ठल-रखुमाई शिल्प", "Vitthal-Rakhumai sculpture", "intricate standing idols on a sculpted brick base framed by an ornate carved prabhaval arch", "god"),
    ("महादेव अभिषेक शिवलिंग स्टँड", "Shivalinga Abhishek stand", "a layered shivalinga with a coiled Sheshnag canopy and an overhead water-drip kalash holder", "god"),
    ("दत्तगुरू पादुका सिंहासन", "Datta Paduka pedestal", "sacred sculpted footprints resting on a blooming lotus throne with a decorative temple arch", "god"),
    ("अगरबत्ती धूर धबधबा स्टँड", "Backflow incense waterfall", "a multi-tiered rocky mountain sculpture with a meditating deity where incense smoke cascades downward", "god"),
    ("नटराज नृत्य शिल्प", "Nataraja cosmic dance statue", "a complex dancing Shiva figurine enclosed within a detailed circular ring of sculpted flames", "god"),
    ("मॉड्युलर आरती थाळी", "Modular Aarti thali", "an intricately patterned lotus-shaped pooja plate with snap-in holders for diya, kumkum, and incense", "god"),
    ("३डी श्री यंत्र पिरॅमिड", "3D Sri Yantra pyramid", "a multi-layered sacred geometric yantra rising in precise stepped interlocking triangles", "god"),
    ("हनुमान गदा डेस्क शिल्प", "Hanuman Gada desk piece", "a richly textured ceremonial mace with lotus relief carvings mounted on an octagonal display plinth", "god"),
    ("देवघर कळस आणि कमान सेट", "Home temple arch and dome set", "modular carved jali archways and ornate temple finial domes designed to decorate a home mandir", "god"),
    # --- DECOR ---
    ("तरंगता तणाव स्टँड (टेन्सेग्रिटी)", "Tensegrity floating stand", "an impossible-looking floating sculpture table suspended mid-air by precisely tensioned strings", "decor"),
    ("३डी चंद्राचा लिथोफेन दिवा", "3D Moon lithophane lamp", "a hollow spherical lamp with a hyper-realistic cratered lunar surface glowing softly from within", "decor"),
    ("हायड्रोपोनिक काचेची कुंडी स्टँड", "Hydroponic propagation stand", "a sweeping organic lattice frame holding three glass test tubes for water-grown indoor plants", "decor"),
    ("व्होरोनोई हत्ती शिल्प", "Voronoi elephant sculpture", "a modern artistic Indian elephant figurine featuring an intricate hollow cellular mesh pattern", "decor"),
    ("सेल्फ-वॉटरिंग स्पायरल कुंडी", "Self-watering spiral planter", "a double-walled twisted geometric planter with a hidden bottom water reservoir and level gauge", "decor"),
    ("झेन वाळू बगीचा ट्रे", "Mini Zen garden tray", "a sculpted wave-bordered desk tray complete with a miniature rake, pagoda, and stone lantern", "decor"),
    ("३डी पॅरामेट्रिक भिंतीचे घड्याळ", "Parametric 3D wall clock", "a layered sculptural sunburst wall clock with raised organic ripples and dramatic depth shadows", "decor"),
    ("पुस्तकातील मिनी गल्ली (बुक नूक)", "Miniature alley book nook", "an illuminated miniature fantasy alleyway diorama designed to slide vertically between books on a shelf", "decor"),
    ("मोबियस लूप कलाकृती", "Mobius strip sculpture", "a continuous twisted mathematical ribbon sculpture with delicate openwork geometric cutouts", "decor"),
    ("मल्टी-लेअर मंडला वॉल आर्ट", "Multi-layer Mandala wall art", "a five-layered stacked 3D mandala plaque with intricate floral symmetry and contrasting depth", "decor"),
    ("गिअर कोस्टर सेट आणि स्टँड", "Interlocking gear coaster set", "six mechanical gear-shaped drink coasters that stack neatly inside a matching gear-rack holder", "decor"),
    ("कासव आकाराची दागिन्यांची पेटी", "Turtle shell trinket box", "a detailed tortoise sculpture whose intricately patterned shell lifts off to reveal a secret compartment", "decor"),
    ("अ‍ॅरोमा डिफ्यूझर जाळीदार कव्हर", "Aroma diffuser lattice shell", "an ornate Moroccan-jali patterned domed outer shell designed to diffuse light and fragrance", "decor"),
    ("मॅग्नेटिक फ्लोटिंग पॉट कव्हर", "Levitation planter cradle", "a futuristic faceted dodecahedron planter shell engineered for magnetic levitation display bases", "decor"),
    # --- UTILITY ---
    ("फिरणारे डेस्क ऑर्गनायझर", "Rotating tiered desk carousel", "a bearing-mounted spinning desk organizer with modular drawers, stationery slots, and a small tray", "utility"),
    ("ऑटोमॅटिक पॉप-अप कार्ड वॉलेट", "Mechanical pop-up card wallet", "a slim spring-loaded cardholder with a sliding side lever that fans out cards smoothly", "utility"),
    ("अंडर-डेस्क स्लाइडिंग ड्रॉवर", "Under-desk modular drawer", "a rail-mounted hidden desk drawer with customizable interlocking divider grids inside", "utility"),
    ("३-इन-१ चार्जिंग डॉक स्टेशन", "3-in-1 charging dock station", "an ergonomic sculpted stand with hidden internal channels for smartphone, smartwatch, and earbud chargers", "utility"),
    ("फोल्डिंग लॅपटॉप कूलिंग स्टँड", "Collapsible laptop cooling stand", "an articulated scissor-mechanism folding laptop riser with a honeycomb ventilation lattice", "utility"),
    ("मॉड्युलर हनीकॉम्ब स्टोरेज वॉल", "Honeycomb modular storage wall", "an expandable hexagonal wall pegboard system with snap-in hooks, tool holders, and small bins", "utility"),
    ("यांत्रिक कायमचे कॅलेंडर", "Perpetual mechanical calendar", "a desk calendar with interlocking rotating planetary gear rings displaying day, date, and month", "utility"),
    ("ऑटोमॅटिक टूथपिक डिस्पेंसर", "Mechanical toothpick dispenser", "a push-down lever mechanism box that lifts and presents a single toothpick cleanly", "utility"),
    ("सायकल हँडलबार मल्टी-माउंट", "Bicycle handlebar dual mount", "a heavy-duty clamped handlebar bracket holding both a flashlight and an action camera simultaneously", "utility"),
    ("फिरणारे मसाले डबा रॅक", "Rotating spice jar carousel", "a two-tiered interlocking spinning kitchen organizer with custom-fitted cradles for spice jars", "utility"),
    ("फोल्डिंग इअरफोन केस", "Print-in-place hinged earbud case", "a rugged ribbed protective case with an integrated live hinge, snap latch, and carabiner loop", "utility"),
    ("योद्धा चष्मा होल्डर", "Sculpted knight glasses holder", "a detailed miniature medieval knight figurine with outstretched arms designed to hold eyeglasses", "utility"),
    # --- GIFT ---
    ("क्रिप्टेक्स सीक्रेट पझल बॉक्स", "Cryptex combination puzzle box", "a cylindrical vault with rotating letter rings that unlocks only when aligned to a custom secret word", "gift"),
    ("फोटो लिथोफेन म्युझिक बॉक्स", "Photo lithophane lamp cube", "a four-sided backlit photo box that glows to reveal custom engraved portraits on each face", "gift"),
    ("अ‍ॅर्टिक्युलेटेड क्रिस्टल ड्रॅगन", "Articulated crystal dragon", "a print-in-place flexible dragon with dozens of interlocking crystal-scaled segments that move smoothly", "gift"),
    ("३डी सह्याद्री टोपोग्राफी नकाशा", "3D topographic terrain map", "a framed raised-relief topographical map showing detailed mountain peaks and valleys of the Sahyadris", "gift"),
    ("यांत्रिक फुलपाखरू ऑटोमॅटन", "Mechanical flapping butterfly", "a hand-cranked kinetic desk sculpture whose delicate filigree butterfly wings flap realistically", "gift"),
    ("गिअर हार्ट पझल", "Interlocking gear heart", "a palm-sized mechanical sculpture made of interlocking planetary gears that twist into a heart shape", "gift"),
    ("महाराजा थीम चेस सेट", "Royal Indian chess set", "a complete intricately sculpted chess set featuring armored elephants, chariots, horses, and fort rooks", "gift"),
    ("कस्टम ३डी बबलहेड बाहुली", "Custom miniature bobblehead", "a spring-mounted stylized caricature figurine standing on a personalized engraved base", "gift"),
    # --- INDUSTRIAL ---
    ("प्लॅनेटरी गिअरबॉक्स मॉडेल", "Working planetary gearbox", "an open-frame epicyclic gear assembly demonstrating smooth multi-stage torque reduction", "industrial"),
    ("रोबोटिक ग्रिपर क्लॉ", "Articulated robotic gripper", "a multi-jointed mechanical claw driven by a central worm gear for robotics and automation prototypes", "industrial"),
    ("व्होर्टेक्स विंड टर्बाइन मॉडेल", "Vertical axis wind turbine", "twisted helical aerodynamic rotor blades mounted on a precision-fitted bearing housing", "industrial"),
    ("४-सिलेंडर इंजिन कटअवे मॉडेल", "4-cylinder engine cutaway", "a hand-cranked functional miniature engine showing moving pistons, crankshaft, and synchronized valves", "industrial"),
    ("कंप्लायंट मेकॅनिझम पकड", "Compliant mechanism pliers", "a single-piece flexure-based mechanical gripper engineered to flex without any hinges or pins", "industrial"),
    ("केबल ड्रॅग चेन (मॉड्युलर)", "Modular cable drag chain", "a snap-together flexible industrial carrier chain designed to route and protect CNC and 3D printer wires", "industrial"),
    # --- ASHTAVINAYAK MANDIRS (MAHARASHTRA) ---
    ("मयूरेश्वर मंदिर (मोरगाव)", "Mayureshwar Temple Morgaon", "a traditional Maratha-style walled temple miniature with four corner minarets and a carved Nandi pavilion", "god"),
    ("सिद्धिविनायक मंदिर (सिद्धटेक)", "Siddhivinayak Temple Siddhatek", "a hilltop stone temple replica featuring a stepped Nagara shikhara and a spacious pillared sabhamandap", "god"),
    ("बल्लाळेश्वर मंदिर (पाली)", "Ballaleshwar Temple Pali", "a fortress-like stone temple miniature with a grand entrance arch, tall bell tower, and tiered spire", "god"),
    ("वरदविनायक मंदिर (महड)", "Varadavinayak Temple Mahad", "a serene tiled-roof Maratha temple model with a golden dome finial and a sacred pond beside it", "god"),
    ("चिंतामणी मंदिर (थेऊर)", "Chintamani Temple Theur", "an ornate wooden-pillared Peshwa-era temple miniature with a stepped wooden hall and carved shikhara", "god"),
    ("गिरिजात्मज मंदिर (लेण्याद्री)", "Girijatmaj Temple Lenyadri", "a rock-cut mountain cave temple diorama featuring carved Buddhist-style pillars and steep stone steps", "god"),
    ("विघ्नेश्वर मंदिर (ओझर)", "Vighneshwar Temple Ozar", "a fortified temple miniature with twin carved stone deepmalas and a grand golden-domed spire", "god"),
    ("महागणपती मंदिर (रांजणगाव)", "Mahaganapati Temple Ranjangaon", "a symmetrical east-facing Peshwa temple replica with an arched entrance gate and layered shikhara", "god"),
    # --- FAMOUS MAHARASHTRA MANDIRS & SHAKTI PEETHAS ---
    ("विठ्ठल-रुक्मिणी मंदिर (पंढरपूर)", "Vitthal-Rukmini Temple Pandharpur", "a grand multi-gated temple complex miniature featuring the iconic Namdev Payari steps and towering shikhara", "god"),
    ("महालक्ष्मी मंदिर (कोल्हापूर)", "Mahalakshmi Temple Kolhapur", "an intricate Hemadpanti black-stone temple replica with five ornate spires and detailed sculptural carvings", "god"),
    ("तुळजाभवानी मंदिर (तुळजापूर)", "Tulja Bhavani Temple Tuljapur", "a hillside fortress temple model with grand stone entrance gateways, steps, and twin deepmalas", "god"),
    ("खंडोबा मंदिर (जेजुरी)", "Khandoba Temple Jejuri", "a dramatic hilltop fort-temple diorama with hundreds of carved steps, arched gates, and iconic stone deepmalas", "god"),
    ("सप्तशृंगी गड मंदिर (वणी)", "Saptashrungi Gad Temple Vani", "a cliffside cave-shrine diorama nestled against seven dramatic mountain peaks with winding stone staircases", "god"),
    ("रेणुकामाता मंदिर (माहूर)", "Renuka Mata Temple Mahur", "a hilltop stone temple miniature surrounded by forested ridges and a traditional stepped entrance", "god"),
    ("सिद्धिविनायक मंदिर (मुंबई)", "Siddhivinayak Temple Mumbai", "a modern multi-tiered temple miniature crowned by a distinct golden-plated central dome and smaller side domes", "god"),
    ("दगडूशेठ हलवाई गणपती मंदिर (पुणे)", "Dagdusheth Halwai Ganpati Temple Pune", "an intricately carved ornate temple facade with a towering tiered spire and decorative archway", "god"),
    ("कैलास मंदिर (वेरूळ)", "Kailasa Temple Ellora", "a breathtaking monolithic rock-cut temple diorama carved straight down into a cliff with elephant-base pillars", "god"),
    ("कोपेश्वर मंदिर (खिद्रापूर)", "Kopeshwar Temple Khidrapur", "an ancient Chalukyan stone temple replica featuring the famous open-sky circular Swarga Mandap", "god"),
    ("साईबाबा समाधी मंदिर (शिर्डी)", "Sai Baba Samadhi Mandir Shirdi", "a grand marble-style temple miniature with a prominent golden spire, domed hall, and arched corridors", "god"),
    ("संत ज्ञानेश्वर समाधी मंदिर (आळंदी)", "Sant Dnyaneshwar Mandir Alandi", "a peaceful riverfront temple miniature with a carved stone entrance arch, golden kalash, and ghat steps", "god"),
    ("संत तुकाराम गाथा मंदिर (देहू)", "Sant Tukaram Gatha Mandir Dehu", "a massive modern-traditional temple replica with a towering central spire and wide pillared portico", "god"),
    ("गजानन महाराज मंदिर (शेगाव)", "Gajanan Maharaj Mandir Shegaon", "a symmetrical marble-inspired temple complex miniature with sculpted domes and manicured courtyard arches", "god"),
    ("शनि शिंगणापूर चौथरा (अहिल्यानगर)", "Shani Shingnapur Open Shrine", "a minimalist open-air stone platform diorama featuring the sacred black rock slab and surrounding railings", "god"),
    # --- 12 JYOTIRLINGA MANDIRS ---
    ("त्र्यंबकेश्वर ज्योतिर्लिंग (नाशिक)", "Trimbakeshwar Jyotirlinga Nashik", "an intricate black-stone Nagara-style temple miniature with a curved shikhara and detailed floral reliefs", "god"),
    ("भीमाशंकर ज्योतिर्लिंग (पुणे)", "Bhimashankar Jyotirlinga Pune", "a classic Nagara-style Sahyadri forest temple replica with a carved shikhara and stone sabhamandap", "god"),
    ("घृष्णेश्वर ज्योतिर्लिंग (वेरूळ)", "Grishneshwar Jyotirlinga Ellora", "a striking red-stone temple miniature featuring a five-tiered sculpted shikhara and grand pillared hall", "god"),
    ("औंढा नागनाथ ज्योतिर्लिंग (हिंगोली)", "Aundha Nagnath Jyotirlinga", "a richly carved Hemadpanti temple base crowned by a tall multi-layered Peshwa-style spire", "god"),
    ("परळी वैजनाथ ज्योतिर्लिंग (बीड)", "Parli Vaijnath Jyotirlinga", "a fortified hilltop stone temple replica with grand ascending staircases and an ornate dome", "god"),
    ("केदारनाथ मंदिर (उत्तराखंड)", "Kedarnath Temple Uttarakhand", "an iconic Himalayan stone temple miniature with a stepped wooden-style roof and snow-capped mountain backdrop", "god"),
    ("काशी विश्वनाथ मंदिर (वाराणसी)", "Kashi Vishwanath Temple Varanasi", "a majestic temple replica featuring its famous twin golden spires and intricate Mughal-Nagara domes", "god"),
    ("सोमनाथ मंदिर (गुजरात)", "Somnath Temple Gujarat", "a grand Chalukya-style seaside temple miniature with a towering layered shikhara and ornate mandapa domes", "god"),
    ("महाकालेश्वर मंदिर (उज्जैन)", "Mahakaleshwar Temple Ujjain", "a five-story Maratha-Bhumija style temple replica with a massive curved spire and courtyard corridor", "god"),
    ("ओंकारेश्वर मंदिर (मध्य प्रदेश)", "Omkareshwar Temple MP", "a riverside island temple diorama with tiered Nagara spires perched above sculpted Narmada river steps", "god"),
    ("मल्लिकार्जुन मंदिर (श्रीशैलम)", "Mallikarjuna Temple Srisailam", "a Dravidian-style fortress temple miniature with towering sculpted gopurams and pillared courtyards", "god"),
    ("रामनाथस्वामी मंदिर (रामेश्वरम)", "Ramanathaswamy Temple Rameswaram", "a massive South Indian temple replica famed for its soaring pyramidal gopurams and long carved corridors", "god"),
    # --- ICONIC INDIAN MANDIRS & CHAR DHAM ---
    ("श्री राम जन्मभूमी मंदिर (अयोध्या)", "Shri Ram Mandir Ayodhya", "a monumental three-story Nagara-style temple miniature with five ornate domes and a soaring central shikhara", "god"),
    ("बद्रीनाथ मंदिर (उत्तराखंड)", "Badrinath Temple Uttarakhand", "a colorful Himalayan shrine miniature featuring a distinct conical golden roof and arched entrance facade", "god"),
    ("जगन्नाथ मंदिर (पुरी)", "Jagannath Temple Puri", "a towering Kalinga-style temple replica with a ribbed beehive shikhara topped by the sacred Nila Chakra", "god"),
    ("द्वारकाधीश मंदिर (द्वारका)", "Dwarkadhish Temple Dwarka", "a five-story limestone temple miniature supported by carved pillars with a soaring 78-meter spire replica", "god"),
    ("तिरुपती बालाजी मंदिर (आंध्र प्रदेश)", "Tirupati Balaji Temple", "an ornate Dravidian temple replica featuring the iconic golden Ananda Nilayam dome and grand gopuram", "god"),
    ("मीनाक्षी अम्मन मंदिर (मदुराई)", "Meenakshi Amman Temple Madurai", "a hyper-detailed temple complex miniature with towering multi-tiered gopurams covered in tiny relief sculptures", "god"),
    ("बृहदीश्वर मंदिर (तंजावर)", "Brihadeeswarar Temple Thanjavur", "a monumental Chola-era granite temple replica with a massive pyramidal vimana tower and giant Nandi pavilion", "god"),
    ("कोणार्क सूर्य मंदिर (ओडिशा)", "Konark Sun Temple Odisha", "a sculpted stone chariot temple miniature featuring twelve pairs of intricately carved giant spoked wheels", "god"),
    ("सुवर्ण मंदिर (अमृतसर)", "Golden Temple Amritsar", "a serene floating-style shrine diorama with a fluted golden dome, arched bridges, and surrounding sarovar pool", "god"),
    ("अक्षरधाम मंदिर (दिल्ली)", "Akshardham Temple Delhi", "a symmetrical pink-sandstone architectural masterpiece miniature with nine ornate domes and carved pavilions", "god"),
    ("पद्मनाभस्वामी मंदिर (केरळ)", "Padmanabhaswamy Temple Kerala", "a blend of Kerala and Dravidian architecture featuring a seven-tiered gopuram overlooking a sacred tank", "god"),
    ("विरूपाक्ष मंदिर (हंपी)", "Virupaksha Temple Hampi", "an ancient Vijayanagara-style temple miniature with a nine-tiered eastern gopuram and boulder-strewn base", "god"),
    ("कंदारिया महादेव मंदिर (खजुराहो)", "Kandariya Mahadev Khajuraho", "an ultra-complex Nagara temple miniature with clustered miniature spires rising smoothly like a mountain peak", "god"),
    ("प्रेम मंदिर (वृंदावन)", "Prem Mandir Vrindavan", "a grand two-story marble-style temple replica with intricate lattice domes, arched balconies, and courtyard fountains", "god"),
    ("कमळ मंदिर (दिल्ली)", "Lotus Temple Delhi", "a striking modern architectural miniature composed of 27 free-standing sculpted marble-like lotus petals", "god"),
    
    # --- MARATHA SWARAJYA & WARRIORS ---
    ("छत्रपती शिवाजी महाराज (अश्वारूढ)", "Chhatrapati Shivaji Maharaj on horseback", "a heroic sculpted statue of Shivaji Maharaj riding a rearing horse with raised sword on a rocky fort base", "shivaji"),
    ("छत्रपती संभाजी महाराज (सिंहासनारूढ)", "Chhatrapati Sambhaji Maharaj statue", "a commanding royal sculpture of Sambhaji Maharaj seated on an ornate throne with traditional Maratha armor and sword", "shivaji"),
    ("राजमाता जिजाऊ आणि बाल शिवबा", "Rajmata Jijau with young Shivaji", "an emotional detailed sculpture of Rajmata Jijau guiding young Shivaji with a sword on a carved plinth", "shivaji"),
    ("राजर्षी छत्रपती शाहू महाराज", "Rajarshi Shahu Maharaj bust", "a dignified royal bust of Shahu Maharaj wearing his iconic Kolhapuri pheta and ceremonial royal attire", "shivaji"),
    ("झाशीची राणी लक्ष्मीबाई", "Rani Laxmibai of Jhansi", "a dynamic sculpted statue of Rani Laxmibai on horseback holding a sword with her child tied to her back", "legend"),
    ("पुण्यश्लोक अहिल्याबाई होळकर", "Ahilyabai Holkar statue", "a serene detailed sculpture of Ahilyabai Holkar holding a sacred Shivalinga in her hands on a lotus base", "shivaji"),
    ("महाराणी ताराबाई", "Maharani Tarabai statue", "a fierce royal warrior queen sculpture in traditional Maratha saree and armor holding a gleaming sword", "shivaji"),
    ("श्रीमंत बाजीराव पेशवे", "Peshwa Bajirao I statue", "an energetic horseback sculpture of Bajirao Peshwa wearing a traditional pagadi and wielding a long spear", "shivaji"),
    ("सुभेदार तानाजी मालुसरे", "Tanaji Malusare statue", "a detailed warrior miniature of Tanaji Malusare scaling a rocky cliff with sword and shield", "shivaji"),
    ("बाजीप्रभू देशपांडे", "Baji Prabhu Deshpande statue", "a powerful action sculpture of Baji Prabhu wielding twin dandpatta swords defending a narrow mountain pass", "shivaji"),
    ("महाराणा प्रताप (चेतकसह)", "Maharana Pratap on Chetak", "a majestic sculpted statue of Maharana Pratap in full Rajput armor riding his armored horse Chetak with a bhala spear", "legend"),
    ("सेनापती हंबीरराव मोहिते", "Hambirrao Mohite bust", "a detailed Maratha commander bust featuring traditional armor, mustache, and royal turban", "shivaji"),
    ("तात्या टोपे", "Tatya Tope bust", "a realistic sculpted bust of revolutionary leader Tatya Tope wearing a traditional tied turban and shawl", "legend"),
    ("राणी चेन्नम्मा (कित्तूर)", "Kittur Rani Chennamma statue", "a proud sculpted statue of Rani Chennamma seated on horseback with a raised sword on a pedestal", "legend"),

    # --- SOCIAL REFORMERS & VISIONARIES ---
    ("डॉ. बाबासाहेब आंबेडकर", "Dr. B. R. Ambedkar statue", "a detailed standing sculpture of Dr. Ambedkar in a formal suit holding the Constitution book with one hand raised", "legend"),
    ("महात्मा जोतीराव फुले", "Mahatma Jyotirao Phule bust", "a classic sculpted bust of Mahatma Phule wearing his signature traditional Marathi pheta and shawl", "legend"),
    ("क्रांतीज्योती सावित्रीबाई फुले", "Savitribai Phule statue", "a graceful detailed sculpture of Savitribai Phule holding a book and slate representing women's education", "legend"),
    ("कर्मवीर भाऊराव पाटील", "Karmaveer Bhaurao Patil bust", "a warm realistic bust of Karmaveer Bhaurao Patil with his distinct long beard and simple traditional attire", "legend"),
    ("महर्षी धोंडो केशव कर्वे", "Maharshi Dhondo Keshav Karve bust", "a refined sculpted bust of Maharshi Karve wearing round spectacles and a traditional cap", "legend"),
    ("स्वामी विवेकानंद", "Swami Vivekananda statue", "an iconic standing sculpture of Swami Vivekananda with folded arms, flowing robes, and his signature turban", "legend"),
    ("संत गाडगे महाराज", "Sant Gadge Baba statue", "a humble detailed sculpture of Gadge Maharaj holding a broom and earthen pot on a rustic base", "legend"),
    ("राष्ट्रसंत तुकडोजी महाराज", "Rashtrasant Tukadoji Maharaj statue", "a serene sculpted figure of Tukadoji Maharaj playing his iconic khanjiri tambourine", "legend"),
    ("राजा राममोहन रॉय", "Raja Ram Mohan Roy bust", "a classical sculpted bust of the social reformer wearing his traditional Bengali turban and shawl", "legend"),

    # --- FREEDOM FIGHTERS & REVOLUTIONARIES ---
    ("शहीद भगतसिंग", "Shaheed Bhagat Singh bust", "a sharp detailed bust of Bhagat Singh wearing his iconic tilted fedora hat and determined expression", "legend"),
    ("नेताजी सुभाषचंद्र बोस", "Netaji Subhas Chandra Bose statue", "a commanding military-uniform sculpture of Netaji saluting with his signature INA cap and round glasses", "legend"),
    ("चंद्रशेखर आझाद", "Chandrashekhar Azad statue", "a bold sculpted statue of Chandrashekhar Azad twirling his mustache on a rugged stone plinth", "legend"),
    ("लोकमान्य बाळ गंगाधर टिळक", "Lokmanya Tilak bust", "a distinguished sculpted bust of Lokmanya Tilak wearing his famous Puneri pagadi and shawl", "legend"),
    ("स्वातंत्र्यवीर वि. दा. सावरकर", "Veer Savarkar bust", "a realistic detailed bust of Veer Savarkar wearing his signature black cap and round spectacles", "legend"),
    ("महात्मा गांधी", "Mahatma Gandhi statue", "a serene walking sculpture of Mahatma Gandhi holding his wooden staff with round glasses and flowing dhoti", "legend"),
    ("सरदार वल्लभभाई पटेल", "Sardar Vallabhbhai Patel statue", "a monumental standing replica inspired by the Statue of Unity with draped shawl and resolute posture", "legend"),
    ("क्रांतीवीर राजगुरू", "Shivaram Rajguru bust", "a crisp sculpted bust of revolutionary martyr Rajguru on an engraved commemorative base", "legend"),
    ("क्रांतीवीर सुखदेव", "Sukhdev Thapar bust", "a finely sculpted portrait bust of freedom fighter Sukhdev on a classic pedestal", "legend"),
    ("वासुदेव बळवंत फडके", "Vasudev Balwant Phadke statue", "a dramatic sculpted figure of the early revolutionary wearing a traditional turban and holding a sword", "legend"),
    ("मंगल पांडे", "Mangal Pandey statue", "a historical sculpted statue of Mangal Pandey in 1857 sepoy uniform holding a vintage musket", "legend"),
    ("भगवान बिरसा मुंडा", "Birsa Munda statue", "a powerful tribal hero sculpture of Birsa Munda holding a traditional bow and arrow on a rocky hill base", "legend"),
    ("अल्लुरी सीताराम राजू", "Alluri Sitarama Raju statue", "a dynamic sculpted statue of the revolutionary leader wearing a headband and drawing a bow", "legend"),

    # --- SAINTS & SPIRITUAL LEGENDS ---
    ("संत ज्ञानेश्वर महाराज", "Sant Dnyaneshwar statue", "a peaceful seated sculpture of young Sant Dnyaneshwar writing the Dnyaneshwari with a peacock feather quill", "god"),
    ("संत तुकाराम महाराज", "Sant Tukaram Maharaj statue", "a devotional seated sculpture of Sant Tukaram playing a veena and chiplya with an abhanga manuscript beside him", "god"),
    ("संत नामदेव महाराज", "Sant Namdev statue", "a serene standing sculpture of Sant Namdev holding traditional kartal cymbals in devotion", "god"),
    ("संत एकनाथ महाराज", "Sant Eknath statue", "a detailed devotional sculpture of Sant Eknath seated with sacred scriptures on a carved platform", "god"),
    ("समर्थ रामदास स्वामी", "Samarth Ramdas Swami statue", "a dignified standing sculpture of Samarth Ramdas holding a wooden staff and kamandalu pot", "god"),
    ("गौतम बुद्ध (ध्यानस्थ)", "Gautama Buddha meditating statue", "a finely detailed meditating Buddha seated on a blooming double-lotus throne with serene facial features", "god"),
    ("भगवान महावीर", "Bhagwan Mahavir statue", "a calm symmetrical sculpture of Bhagwan Mahavir in Padmasana meditation posture with intricate halo", "god"),
    ("गुरू नानक देवजी", "Guru Nanak Dev Ji sculpture", "a peaceful seated sculpture of Guru Nanak with one hand raised in blessing on a carved base", "god"),

    # --- MODERN ICONS, SCHOLARS & SCIENTISTS ---
    ("डॉ. ए. पी. जे. अब्दुल कलाम", "Dr. A. P. J. Abdul Kalam bust", "a warm detailed bust of the Missile Man of India with his signature hairstyle and a miniature rocket emblem on the base", "legend"),
    ("आचार्य चाणक्य", "Acharya Chanakya statue", "an intense scholarly sculpture of Chanakya seated with palm-leaf scrolls and a traditional shikha tuft", "legend"),
    ("डॉ. होमी भाभा", "Dr. Homi Bhabha bust", "a refined sculpted bust of India's nuclear pioneer mounted on a modern geometric atomic-ring pedestal", "legend"),
    ("डॉ. विक्रम साराभाई", "Dr. Vikram Sarabhai bust", "a realistic sculpted bust of the father of the Indian space program with a small satellite motif on the base", "legend"),
    ("आर्यभट्ट", "Aryabhata scholar statue", "an ancient Indian astronomer sculpture holding an armillary sphere and carved astronomical tablets", "legend"),
    ("छत्रपती संभाजी महाराज (सिंहाचा जबडा)", "Sambhaji Maharaj lion sculpture", "a dramatic high-detail action diorama of young Sambhaji Maharaj fearlessly holding open a lion's jaws", "shivaji"),
    
    # --- ICONIC SUPERCARS & SPORTS CARS ---
    ("लॅम्बोर्गिनी अ‍ॅव्हेंटाडोर मॉडेल", "Lamborghini Aventador scale model", "a sleek sharp-edged 3D printed supercar sculpture with aggressive vents and scissor-door lines on an angled display plinth", "car"),
    ("फेरारी एफ४० क्लासिक मॉडेल", "Ferrari F40 miniature model", "a detailed vintage supercar scale model featuring its iconic wide rear wing, louvered engine cover, and aerodynamic curves", "car"),
    ("पोर्श ९११ जीटी३ आरएस वॉल आर्ट", "Porsche 911 GT3 RS wall silhouette", "a layered 3D wireframe wall silhouette of the Porsche 911 GT3 RS with sculpted spoiler and precision wheel cutouts", "car"),
    ("बुगाटी शिरॉन शिल्प", "Bugatti Chiron desk sculpture", "a smooth aerodynamic hypercar miniature highlighting its signature C-line side curve and horseshoe front grille", "car"),
    ("मॅकलॅरेन पी१ स्केल मॉडेल", "McLaren P1 miniature", "a futuristic low-slung hypercar 3D sculpture with dramatic sculpted air channels and raised active rear wing", "car"),
    ("निसान जीटी-आर (आर३४) मॉडेल", "Nissan Skyline GT-R R34 model", "a detailed JDM legend scale model with boxy widebody fenders, rear diffuser, and twin-ring taillight reliefs", "car"),
    ("टोयोटा सुप्रा (एमके४) मॉडेल", "Toyota Supra MK4 miniature", "a sculpted iconic street-racing coupe featuring its famous curved rear spoiler and deep vented hood", "car"),
    ("फोर्ड मस्टँग जीटी (१९६९)", "1969 Ford Mustang Fastback", "a muscular classic American pony car miniature with aggressive fastback lines, hood scoop, and recessed headlights", "car"),
    ("डॉज चॅलेंजर एसआरटी मॉडेल", "Dodge Challenger SRT Hellcat", "a bold widebody muscle car sculpture featuring quad round headlights and a prominent raised hood intake", "car"),
    ("शेवरलेट कॉर्व्हेट स्टिंग्रे", "Chevrolet Corvette C8 Stingray", "a sharp mid-engine sports car model with sculpted side intakes and angular faceted bodywork", "car"),
    ("अ‍ॅस्टन मार्टिन डीबी५ क्लासिक", "Aston Martin DB5 miniature", "a timeless British grand tourer scale model with smooth vintage curves, spoked wheels, and classic slatted grille", "car"),
    ("ऑडी आर८ व्ही१० मॉडेल", "Audi R8 V10 scale model", "a clean modern supercar sculpture showcasing its signature sideblade panels and honeycomb rear vents", "car"),
    ("बीएमडब्ल्यू एम४ कॉम्पिटिशन", "BMW M4 Competition model", "an aggressive German sports coupe miniature featuring the bold vertical kidney grille and sculpted hood creases", "car"),
    ("फॉर्म्युला १ रेसिंग कार मॉडेल", "Formula 1 race car miniature", "an ultra-detailed open-wheel F1 car replica with multi-element front wing, halo cockpit, and sculpted aero bargeboards", "car"),
    ("पगानी झोंडा आर मॉडेल", "Pagani Zonda R scale model", "an exotic track hypercar sculpture featuring a roof snorkel, giant rear wing, and quad central exhaust details", "car"),

    # --- POPULAR INDIAN SUVS & OFF-ROAD LEGENDS ---
    ("महिंद्रा थार (४x४ ऑफ-रोड)", "Mahindra Thar 4x4 miniature", "a rugged detailed off-road SUV scale model with chunky tread tires, slatted front grille, exposed hinges, and rear spare wheel", "car"),
    ("महिंद्रा स्कॉर्पिओ-एन मॉडेल", "Mahindra Scorpio-N scale model", "a bold muscular Indian SUV miniature featuring its signature tall stance, sculpted wheel arches, and vertical chrome-style grille bars", "car"),
    ("टोयोटा फॉर्च्युनर लेजेंडर", "Toyota Fortuner Legender model", "a commanding full-size SUV miniature with sharp front bumper lines, sculpted bonnet, and chunky alloy wheel details", "car"),
    ("मर्सिडीज-बेंझ जी-वॅगन (जी६३)", "Mercedes-Benz G-Wagon G63", "an iconic boxy luxury off-roader scale model with spare tire cover, side-exit exhausts, and rugged fender flares", "car"),
    ("लँड रोव्हर डिफेंडर ११०", "Land Rover Defender 110 model", "a detailed expedition SUV miniature equipped with a miniature roof rack, side ladder, and chunky off-road tires", "car"),
    ("टाटा हॅरियर / सफारी मॉडेल", "Tata Safari SUV miniature", "a modern bold Indian SUV sculpture with stepped roof design, wide grille texture, and clean aerodynamic body lines", "car"),
    ("मारुती सुझुकी जिप्सी (क्लासिक)", "Maruti Suzuki Gypsy off-roader", "a nostalgic compact 4x4 off-road jeep miniature with open roll-cage frame and classic boxy bonnet", "car"),
    ("जीप रँग्लर रूबिकॉन मॉडेल", "Jeep Wrangler Rubicon scale model", "a trail-ready 4x4 miniature featuring the iconic seven-slot grille, removable-style roof panels, and heavy-duty bumper", "car"),
    ("रोल्स-रॉईस फँटम मॉडेल", "Rolls-Royce Phantom miniature", "an ultra-luxury sedan sculpture featuring the grand Pantheon front grille, long sweeping hood, and stately proportions", "car"),
    ("हिंदुस्तान अ‍ॅम्बेसेडर (व्हिंटेज)", "Hindustan Ambassador vintage car", "a nostalgic classic Indian sedan miniature with rounded fenders, domed hood, and iconic vintage chrome bumper details", "car"),
    ("प्रीमियर पद्मिनी (फियाट)", "Premier Padmini classic car", "a charming retro Indian boxy sedan miniature capturing the classic Mumbai taxi and vintage family car silhouette", "car"),
    ("टेस्ला सायबरट्रक मॉडेल", "Tesla Cybertruck scale model", "a sharp low-poly futuristic electric pickup truck miniature with flat angular stainless-style faceted body panels", "car"),

    # --- 3D CAR BRAND LOGOS & EMBLEM STANDS ---
    ("मर्सिडीज-बेंझ ३डी स्टार लोगो", "Mercedes-Benz 3D star emblem", "a precision-beveled three-pointed star enclosed in a sculpted ring mounted on a sleek desk stand", "car_logo"),
    ("बीएमडब्ल्यू ३डी राऊंडेल लोगो", "BMW 3D multi-layer logo", "a layered circular emblem featuring raised quadrant segments, bold outer lettering, and crisp chamfered edges", "car_logo"),
    ("ऑडी ४-रिंग्स वॉल आर्ट", "Audi four rings 3D wall emblem", "four precision interlocking beveled metallic-style rings designed as a floating wall mount or desk centerpiece", "car_logo"),
    ("फेरारी प्रान्सिंग हॉर्स शिल्ड", "Ferrari Prancing Horse shield", "a high-relief sculpted crest featuring a rearing stallion standing out cleanly from a curved racing shield plaque", "car_logo"),
    ("लॅम्बोर्गिनी बुल ३डी क्रेस्ट", "Lamborghini charging bull crest", "a dramatic multi-layer shield plaque featuring a muscular sculpted charging bull in bold 3D relief", "car_logo"),
    ("पोर्श क्रेस्ट ३डी वॉल प्लाक", "Porsche coat of arms plaque", "an ultra-detailed 3D embossed shield featuring antlers, racing stripes, and a central prancing horse relief", "car_logo"),
    ("रोल्स-रॉईस स्पिरिट ऑफ एक्स्टसी", "Rolls-Royce Spirit of Ecstasy", "an intricate sculpted figurine of the leaning winged hood ornament mounted on an octagonal display pedestal", "car_logo"),
    ("फोर्ड मस्टँग रनिंग पोनी लोगो", "Ford Mustang galloping horse emblem", "a dynamic sculpted galloping wild horse emblem designed for wall mounting or backlit desk display", "car_logo"),
    ("महिंद्रा ट्विन पीक्स ३डी लोगो", "Mahindra Twin Peaks 3D logo", "a bold geometric twin-peak M emblem with sharp angular bevels on a custom desktop display base", "car_logo"),
    ("टाटा मोटर्स ३डी एम्ब्लेम", "Tata Motors 3D oval emblem", "a smooth sculpted oval plaque featuring the flowing curved T emblem raised in clean high relief", "car_logo"),
    ("टोयोटा ३डी ओव्हल लोगो", "Toyota 3D overlapping ovals logo", "three precision interlocking elliptical rings sculpted with smooth rounded contours on a minimalist base", "car_logo"),
    ("फॉक्सवॅगन (VW) ३डी लोगो", "Volkswagen VW 3D emblem", "a crisp circular layered plaque with clean raised V and W monograms and a beveled outer border", "car_logo"),
    ("टेस्ला टी-शील्ड ३डी लोगो", "Tesla T emblem desk sign", "a futuristic sharp-edged stylized T emblem mounted on a sleek angled pedestal for desk decor", "car_logo"),
    ("जॅग्वार लीपिंग कॅट शिल्प", "Jaguar leaping cat hood sculpture", "a sleek mid-air leaping jaguar figurine with taut muscular contours mounted on a streamlined base", "car_logo"),
    ("बेंटले विंग्ड बी एम्ब्लेम", "Bentley Winged B 3D wall art", "a symmetrical luxury emblem featuring finely sculpted feathered wings flanking a central embossed B oval", "car_logo"),
    ("अ‍ॅस्टन मार्टिन विंग्स लोगो", "Aston Martin sculpted wings logo", "an elongated aerodynamic winged emblem with finely etched feather lines and a clean central nameplate", "car_logo"),
    ("मासेराती त्रिशूळ ३डी लोगो", "Maserati Trident 3D emblem", "an ornate royal trident sculpture framed inside a beveled oval crest on a weighted desk stand", "car_logo"),
    ("डॉज हेलकॅट ३डी लोगो", "Dodge Hellcat sculpted head", "an aggressive angular wildcat head emblem with sharp faceted edges designed as wall art or a badge", "car_logo"),
    ("जीप ७-स्लॉट ग्रिल लोगो", "Jeep seven-slot grille plaque", "a rugged wall-mounted plaque shaped like the iconic round headlights and seven vertical grille slots", "car_logo"),
    ("शेवरलेट बो-टाय ३डी लोगो", "Chevrolet Bowtie 3D emblem", "a bold faceted bowtie badge with crisp chamfered borders designed as a garage wall sign", "car_logo"),
    ("होंडा / निसान जीटी-आर बॅज", "GT-R 3D desk emblem", "a chunky multi-layered red-and-silver style GT-R performance badge standing upright on a carbon-textured base", "car_logo"),

    # --- AUTOMOTIVE FUNCTIONAL & LOGO ART ---
    ("ब्रेक डिस्क आणि कॅलिपर कोस्टर सेट", "Brake rotor coaster set", "ventilated drilled sports-car brake disc coasters stacked neatly inside a sculpted red-style brake caliper holder", "car"),
    ("टर्बोचार्जर पेन होल्डर", "Turbocharger desk pen holder", "a detailed automotive snail-shell turbo housing with a spinning turbine wheel functioning as a desk organizer", "car"),
    ("व्ही८ इंजिन ब्लॉक पेन स्टँड", "V8 engine block desk organizer", "a miniature V8 cylinder block with angled piston bores designed to hold pens, markers, and business cards", "car"),
    ("अ‍ॅलॉय व्हील रिम भिंतीचे घड्याळ", "Sports alloy wheel wall clock", "a multi-spoke racing wheel rim featuring a miniature brake caliper behind it, engineered to hold a clock mechanism", "car"),
    ("कार लोगो बॅकलिट एलईडी लाईटबॉक्स", "Backlit car brand logo lightbox", "a hollow layered 3D emblem housing designed for internal LED strips to glow cleanly on a wall or desk", "car_logo"),
    ("मॅन्युअल गिअरबॉक्स की-होल्डर", "Manual gear-shifter key holder", "a wall-mounted H-pattern gear-shift gate with a sliding miniature shifter lever and lower hooks for car keys", "car"),
    ("कार लोगो सेट कीचेन कलेक्शन", "Multi-brand car logo keychains", "a compact collection of thick chamfered 3D-printed luxury and sports car emblem keychains with reinforced loops", "car_logo"),
    
    # --- MARVEL CHARACTERS ---
    ("आयर्न मॅन (मार्क ८५)", "Iron Man Mark 85 statue", "a dynamic sculpted figure of Iron Man in mid-flight with articulated armor plating, repulsor blasts, and a smoky thruster base", "marvel"),
    ("स्पायडर-मॅन (इमारतीवर)", "Spider-Man perched diorama", "an agile Spider-Man crouching on a weathered brick gargoyle ledge with textured web-lines and a dynamic shooting-web hand", "marvel"),
    ("थॉर (स्टॉर्मब्रेकरसह)", "Thor with Stormbreaker", "a powerful action statue of Thor summoning sculpted lightning bolts around his axe and flowing cape on a cracked rock base", "marvel"),
    ("कॅप्टन अमेरिका (ढाल आणि हातोडा)", "Captain America battle pose", "a battle-worn Captain America holding his cracked Vibranium shield and Mjolnir on a rubble-strewn base", "marvel"),
    ("हल्क (स्मॅश पोझ)", "Incredible Hulk smash statue", "a massive hyper-muscular Hulk slamming both fists into a shattered concrete base with flying debris details", "marvel"),
    ("डॉक्टर स्ट्रेंज (मॅजिक पोर्टल)", "Doctor Strange portal diorama", "a levitating Doctor Strange framed by a detailed circular swirling mystic rune ring and flowing Cloak of Levitation", "marvel"),
    ("थॅनोस (इन्फिनिटी गॉन्टलेट)", "Thanos with Infinity Gauntlet", "an imposing armored Thanos raising the detailed Infinity Gauntlet with sculpted stone sockets on a ruined throne base", "marvel"),
    ("व्हेनम (सिम्बियोट शिल्प)", "Venom symbiote bust", "a ferocious detailed bust of Venom with jagged teeth, long curled tongue, and organic tendrils wrapping around the base", "marvel"),
    ("डेडपूल (कटाना पोझ)", "Deadpool action figurine", "a playful dynamic Deadpool leaping over a comic-style explosion cloud while drawing twin katana swords", "marvel"),
    ("वॉल्व्हरिन (क्लॉज पोझ)", "Wolverine berserker statue", "a fierce crouching Wolverine with extended adamantium claws, torn suit textures, and a forest rock base", "marvel"),

    # --- DC CHARACTERS ---
    ("बॅटमॅन (गार्गॉइल स्टँड)", "Batman on Gothic gargoyle", "a brooding Dark Knight standing atop a sculpted Gothic stone gargoyle with a dramatic sweeping scalloped cape", "dc"),
    ("जोकर (पत्त्यांसह शिल्प)", "The Joker playing cards bust", "a hauntingly detailed bust of the Joker with wild hair, stitched smile, and swirling sculpted playing cards around the plinth", "dc"),
    ("सुपरमॅन (उडणारी पोझ)", "Superman mid-flight statue", "a heroic sculpted Superman soaring upward with a billowing cape and sculpted cloud trail supporting the base", "dc"),
    ("वंडर वुमन (ढाल आणि तलवार)", "Wonder Woman warrior statue", "an armored Wonder Woman leaping forward with her engraved Amazonian shield, sword, and coiled Lasso of Truth", "dc"),
    ("द फ्लॅश (वीज वेगात)", "The Flash speedforce diorama", "a sprinting Flash figure leaning sharply forward surrounded by jagged sculpted lightning bolts wrapping around a street base", "dc"),
    ("अ‍ॅक्वामॅन (त्रिशूळासह)", "Aquaman on ocean wave", "a detailed armored Aquaman holding his golden-style trident atop a crashing sculpted ocean wave", "dc"),
    ("हार्ले क्विन (बॅटसह)", "Harley Quinn action statue", "a stylized dynamic Harley Quinn resting a baseball bat over her shoulder atop a jester-themed base", "dc"),
    ("डार्कसाईड (सिंहासन)", "Darkseid armored bust", "a massive rocky-skinned tyrant bust featuring heavy angular Apokolips armor and a stern commanding expression", "dc"),

    # --- ANIME CHARACTERS ---
    ("गोकू (सुपर सैयान)", "Son Goku Super Saiyan statue", "a dynamic Dragon Ball Z statue of Goku charging a Kamehameha wave with spiky sculpted hair and jagged energy aura", "anime"),
    ("नारुतो उझुमाकी (रासेंगन)", "Naruto Uzumaki Rasengan pose", "an energetic leaping Naruto holding a swirling chakra sphere with flowing headband tails on a rocky base", "anime"),
    ("मंकी डी. लफी (गिअर ५)", "Monkey D. Luffy Gear 5", "a joyful dynamic One Piece statue of Luffy surrounded by billowing sculpted clouds and lightning effects", "anime"),
    ("रोरोनोआ झोरो (तीन तलवारी)", "Roronoa Zoro three-sword style", "a fierce swordsman statue in mid-slash holding three katanas with sculpted wind-slash waves circling the base", "anime"),
    ("गोजो साटोरू (होळो पर्पल)", "Gojo Satoru Hollow Purple", "a sleek Jujutsu Kaisen figure with blindfold and spiky hair extending his fingers toward a swirling energy sphere", "anime"),
    ("तांजिरो कामादो (वॉटर ब्रीदिंग)", "Tanjiro Kamado Water Dragon", "a detailed Demon Slayer statue swinging his nichirin blade accompanied by a coiled sculpted Japanese water dragon", "anime"),
    ("लेव्ही अ‍ॅकरमन (ओडीएम गिअर)", "Levi Ackerman ODM gear statue", "an airborne Attack on Titan soldier twisting mid-air with twin blades, detailed harness straps, and trailing cables", "anime"),
    ("चॅरिझार्ड (अग्नी शिल्प)", "Charizard fire-breathing statue", "a fierce winged dragon-like Pokemon perched on a volcanic rock with sculpted flames bursting from its mouth and tail", "anime"),
    ("व्हेजिटा (गॅलिक गन)", "Vegeta armored battle statue", "a proud Saiyan prince in textured battle armor surrounded by rising cracked rocks and crackling energy spikes", "anime"),
    ("सायतामा (वन पंच)", "Saitama One Punch statue", "a minimalist yet powerful statue of Saitama throwing a devastating punch with a billowing cape and shattered ground", "anime"),

    # --- INDIAN MOVIE CHARACTERS ---
    ("बाहुबली (शिवलिंग उचलताना)", "Baahubali lifting Shivalinga", "an iconic muscular statue of Mahendra Baahubali carrying a massive stone Shivalinga on his shoulder atop waterfall rocks", "indian_movie"),
    ("पुष्पा राज (झुकेगा नही)", "Pushpa Raj signature pose", "a stylized detailed figurine of Pushpa Raj doing his iconic hand-under-chin gesture with rugged shirt and sandalwood log base", "indian_movie"),
    ("रॉकी भाई (केजीएफ)", "Rocky Bhai KGF statue", "a commanding bearded gangster statue in a pinstripe suit holding a heavy vintage machine gun on a gold-mine rubble base", "indian_movie"),
    ("राम आणि भीम (आरआरआर)", "RRR Ram and Bheem diorama", "an action-packed dual-character sculpture featuring Alluri holding a bow and Bheem wielding a spear with fire-and-water motifs", "indian_movie"),
    ("गब्बर सिंग (शोले)", "Gabbar Singh vintage bust", "a classic sculpted bust of the iconic dacoit wearing an ammunition belt across his chest on a rocky Ramgarh base", "indian_movie"),
    ("क्रिश (सुपरहिरो पोझ)", "Krrish Indian superhero statue", "a sleek masked superhero in a flowing long black trench coat crouched dramatically atop a skyscraper ledge", "indian_movie"),
    ("अश्वत्थामा (कल्की २८९८)", "Ashwatthama Kalki statue", "a towering ancient warrior in weathered futuristic robes holding a glowing-style mystic staff with a forehead gem", "indian_movie"),
    ("सिंघम (पोलीस अ‍ॅक्शन पोझ)", "Singham action figurine", "a bold police officer figurine in crisp uniform with sunglasses doing his signature roaring hand gesture", "indian_movie"),
    ("मोगॅम्बो (क्लासिक व्हिलन)", "Mogambo royal throne bust", "a theatrical retro villain bust in an ornate military-style cape collar holding a sculpted staff", "indian_movie"),
    ("विक्रम (मास्क आणि कुऱ्हाड)", "Vikram action bust", "a gritty realistic bearded action-hero bust flanked by a textured tactical mask on an industrial base", "indian_movie"),

    # --- JURASSIC WORLD, KING KONG & MONSTERS ---
    ("टी-रेक्स (ज्युरासिक पार्क गेट)", "T-Rex breaking Jurassic gate", "a roaring Tyrannosaurus Rex bursting through a detailed miniature Jurassic Park archway with jungle foliage base", "monster"),
    ("व्हेलोसिरॅप्टर ब्लू (शिकार पोझ)", "Velociraptor Blue diorama", "a sleek feathered-texture raptor mid-sprint with raised sickle claws atop a fallen jungle log", "monster"),
    ("इंडोमिनस रेक्स (हायब्रीड डायनासोर)", "Indominus Rex sculpted statue", "a terrifying spiked hybrid dinosaur with long clawed arms roaring over a shattered containment fence", "monster"),
    ("ट्रायसेराटॉप्स (जीवाश्म कवटी)", "Triceratops skull display", "a museum-grade hyper-detailed fossilized Triceratops skull with three massive horns mounted on a sleek black stand", "monster"),
    ("किंग काँग (एम्पायर स्टेट बिल्डिंग)", "King Kong on skyscraper", "a colossal roaring gorilla clinging to the spire of a miniature Art Deco skyscraper while swatting vintage biplanes", "monster"),
    ("गॉडझिला (अ‍ॅटॉमिक ब्रेथ)", "Godzilla atomic breath statue", "a heavily textured kaiju monster with jagged dorsal plates roaring skyward over ruined miniature city buildings", "monster"),
    ("मेकागॉडझिला (रोबोटिक मॉन्स्टर)", "Mechagodzilla mechanical statue", "an ultra-complex armored robotic kaiju packed with pistons, hydraulic joints, and angular steel-style plating", "monster"),
    ("किंग गिडोरा (तीन तोंडी ड्रॅगन)", "King Ghidorah three-headed dragon", "a massive winged three-headed golden-style dragon rising from storm clouds with intertwined serpentine necks", "monster"),
    ("झेनोमॉर्फ (एलियन क्वीन)", "Xenomorph Alien statue", "a biomechanical sci-fi monster with an elongated ribbed skull, segmented tail, and industrial grating base", "monster"),
    ("प्रीडेटर (जंगल हंटर)", "Predator hunter bust", "a richly detailed sci-fi hunter bust featuring dreadlocks, mandibles, shoulder plasma cannon, and tribal armor", "monster"),

    # --- FAMOUS HOLLYWOOD MOVIE CHARACTERS ---
    ("डार्थ वेडर (स्टार वॉर्स)", "Darth Vader lightsaber statue", "an iconic Sith Lord standing on a Death Star grate holding his lightsaber with a billowing sculpted cape", "movie"),
    ("बेबी योडा / ग्रोगू (पॉडमध्ये)", "Grogu in hovering pod", "an adorable detailed alien child with big ears peeking out of a floating spherical cradle with control-knob details", "movie"),
    ("ऑप्टिमस प्राईम (ट्रान्सफॉर्मर्स)", "Optimus Prime Autobot statue", "a hyper-detailed mechanical robot leader holding an energon axe and ion blaster with layered truck-part armor", "movie"),
    ("कॅप्टन जॅक स्पॅरो (पायरेट्स)", "Captain Jack Sparrow statue", "a charismatic pirate captain balancing on a weathered wooden ship mast with braided hair, compass, and tricorn hat", "movie"),
    ("हॅरी पॉटर (झाडू आणि घुबड)", "Harry Potter flying diorama", "a young wizard leaning forward on a carved racing broomstick accompanied by a sculpted snowy owl in mid-flight", "movie"),
    ("टर्मिनेटर (टी-८०० एंडोस्केलेटन)", "Terminator T-800 skull bust", "a sinister chrome-style cybernetic endoskeleton skull packed with hydraulic jaw pistons and exposed wiring", "movie"),
    ("जॉन विक (सूट आणि कुत्रा)", "John Wick tactical statue", "a sharp-suited action hero in a dynamic stance beside his loyal pitbull on a rain-slicked urban sidewalk base", "movie"),
    ("गँडाल्फ (लॉर्ड ऑफ द रिंग्ज)", "Gandalf the Grey statue", "a wise bearded wizard in a pointed hat slamming his gnarled staff onto a stone bridge with flowing robes", "movie"),
    ("वॉल-ई (रोबोट मॉडेल)", "WALL-E articulated robot", "a charming weathered compact trash-compactor robot with expressive binocular eyes, treads, and a tiny potted plant", "movie"),
    ("जॅक स्केलिंग्टन (नाईटमेअर)", "Jack Skellington spiral hill", "a tall slender pinstripe-suited skeleton standing dramatically atop a curling Gothic hilltop", "movie"),
    ("मराठी नाव", "English name", "object cha short English description", "decor"),
]




TAGS = {"decor": ["#homedecor", "#decor", "#interiordesign", "#deskdecor"], "gift": ["#customgifts", "#giftideas", "#personalizedgifts", "#birthdaygift"],
        "god": ["#murti", "#devghar", "#devotionalart", "#homedecor"], "utility": ["#utilitydesign", "#smarthome", "#customdesign", "#madeinindia"],
        "industrial": ["#prototyping", "#cad", "#industrialdesign", "#manufacturing"], "shivaji": ["#shivrajya", "#jaishivray", "#maratha", "#fortsofmaharashtra"],
        "legend": ["#history", "#indianhistory", "#statue", "#heroesofindia"], "car": ["#carlovers", "#cars", "#carmodel", "#supercar"], "car_logo": ["#carlovers", "#cars", "#carmodel", "#cardecor"],
        "marvel": ["#superhero", "#actionfigure", "#3dprintedfigure", "#collectibles"], "dc": ["#superhero", "#actionfigure", "#3dprintedfigure", "#collectibles"],
        "anime": ["#anime", "#animefigure", "#3dprintedfigure", "#collectibles"], "indian_movie": ["#movielovers", "#bollywood", "#3dprintedfigure", "#collectibles"],
        "movie": ["#movielovers", "#cinema", "#3dprintedfigure", "#collectibles"], "monster": ["#monster", "#creaturefigure", "#3dprintedfigure", "#collectibles"]}
# character / brand ideas: the picture may be "inspired by", but NO character, film, car-brand or logo NAME is ever spoken, written on screen, in the caption or in hashtags
GENERIC = {"marvel": ("सुपरहिरो मॉडेल", "Superhero model"), "dc": ("सुपरहिरो मॉडेल", "Superhero model"), "anime": ("Anime कॅरेक्टर मॉडेल", "Anime character model"),
           "indian_movie": ("Movie कॅरेक्टर मॉडेल", "Movie character model"), "movie": ("Movie कॅरेक्टर मॉडेल", "Movie character model"), "monster": ("Monster मॉडेल", "Monster model"),
           "car": ("कार मॉडेल", "Car model"), "car_logo": ("कार मॉडेल", "Car model")}


# Trademark-safe: for character / film / car-brand ideas the picture is an ORIGINAL design of the same kind (never the real character, film, car brand or logo).
ORIGINAL = {
    "hero": ["an original armored superhero in a powerful heroic pose with a flowing cape and glowing chest plate", "an original muscular superhero smashing the ground, torn cloth, rocky base",
             "an original winged guardian hero standing on a rooftop", "an original agile hero with a plain mask and sleek suit crouching on a city-skyline base, no spider or web motif",
             "an original hero in high-tech armor with energy gauntlets raised", "an original futuristic knight hero with a glowing shield and short cape",
             "an original hero in a sleek night-patrol suit crouching on a stone ledge, no bat or animal emblem", "an original cosmic hero floating above a small planet base"],
    "anime": ["an original anime-style warrior with swept-back hair in a powerful stance, aura around him", "an original anime shinobi-style fighter with a hooded cloak holding a glowing orb",
              "an original anime swordsman with a long coat and a big sword", "an original anime fire-breathing mascot-like dragon creature, not resembling any existing character"],
    "movie": ["an original action hero silhouette striking a dramatic movie-poster pose on a small rock base", "an original young sorcerer casting a spell on a tiny tower base, no round glasses, no scar",
              "an original giant stone golem standing beside a small city diorama", "an original space-opera knight with a glowing sword on a desert base"],
    "monster": ["an original fierce fire-breathing dragon coiled on a rock", "an original giant sea monster rising from waves", "an original many-eyed fantasy beast with spikes", "an original dinosaur-like creature roaring"],
    "car": ["an original sleek sports car concept, low and wide, with no badges", "an original muscle car concept with a bold hood scoop and no badges", "an original futuristic hypercar concept, no badges or logos", "an original classic roadster concept, no badges or logos"],
}
ORIGINAL["car_logo"] = ORIGINAL["car"]
ORIGINAL.update({"marvel": ORIGINAL["hero"], "dc": ORIGINAL["hero"], "indian_movie": ORIGINAL["movie"]})
SAFE_NOTE = " It must be an original design that does not copy any existing character, film, car brand or logo; no logos, emblems, badges or text."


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
    """-> dict like a catalog product (key, mr, en, cat='idea', group, prompt).
    Your own list (BUILTIN) is used FIRST, in random order, no repeat until every idea is used. Gemini invents new ones only after that (or when ASTRA_GEMINI_IDEAS=1)."""
    rg = random.Random(seed)
    usedl = {u.lower() for u in used}
    left = [b for b in BUILTIN if b[1].lower() not in usedl]
    idea, src_en = None, None
    if left and os.getenv("ASTRA_GEMINI_IDEAS") != "1":
        idea = rg.choice(left)
        src_en = idea[1]
    else:
        t = _gen_text("Invent ONE new, practical or decorative product that a 3D printing studio in Kolhapur, India could print (home decor, desk items, gifts, devotional items, "
                      "festival items, utility, small industrial parts). NOT a brand, NOT a movie/cartoon/game character, no logos. Avoid these already used: " + ", ".join(list(used)[-25:]) +
                      '. Reply JSON: {"mr":"short Marathi name (Devanagari, English words allowed)","en":"English name","prompt":"one sentence describing the object visually, for an image model","group":"decor|gift|god|utility|industrial|shivaji"}')
        if t:
            try:
                j = json.loads(re.sub(r"^```\w*|```$", "", t.strip()))
                if isinstance(j, list):
                    j = j[0]
                if j.get("mr") and j.get("en") and j.get("prompt") and j["en"].lower() not in usedl:
                    idea = (j["mr"], j["en"], j["prompt"], j.get("group") if j.get("group") in TAGS else "decor")
                    src_en = j["en"]
            except Exception:
                pass
        if not idea:
            idea = rg.choice(left or BUILTIN)
            src_en = idea[1]
    mr, en, pr, grp = idea
    shown_mr, shown_en = GENERIC.get(grp, (mr, en))
    if grp in ORIGINAL:
        pr = rg.choice(ORIGINAL[grp]) + SAFE_NOTE
        en = f"{shown_en} {abs(hash(pr)) % 10000}"
    return {"key": "idea " + en.lower(), "mr": shown_mr, "en": shown_en, "src_en": src_en, "cat": "idea", "group": grp, "prompt": pr, "path": None, "excluded": False}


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
