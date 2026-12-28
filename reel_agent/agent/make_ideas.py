# One-off helper that wrote ideas.json (kept so the bank is easy to extend). Run: python agent/make_ideas.py
import json
I = []
def add(**k): I.append(k)

add(id="myth_sweat", template="myth", spec={
    "title": "TWO GYM MYTHS", "subtitle": "SORTED IN SECONDS.",
    "items": [{"myth": "Sweat means you burned fat", "fact": "Sweat only cools your body"},
              {"myth": "Lifting makes you bulky fast", "fact": "Real muscle takes months"}],
    "end_title": "KNOW THE FACTS.", "end_sub": "LIFT SMART."},
    voice={"pairs": [["पसीना आया मतलब चर्बी जली।", "पसीना सिर्फ़ शरीर को ठंडा करता है।"],
                     ["वज़न उठाने से जल्दी भारी हो जाते हैं।", "मसल बनने में महीनों लगते हैं।"]],
           "outro": "सच जानिए।"},
    caption="Two gym myths, sorted. Sweat is how your body cools down, not a fat meter.\n\nBuilding visible muscle takes months of steady training, so these fitness tips come down to patience. Which myth did you believe longest? Comment MYTH.\n\n#gymmyths #fitnesstips #gymtips #halfscoop",
    keywords=["gym myths", "fitness tips"])

add(id="tips_pushup", template="tips", spec={
    "title": "3 PUSH-UP TIPS", "subtitle": "FIX YOUR REPS.",
    "items": ["Hands under your shoulders", "Body in one straight line", "Lower with control"],
    "end_title": "SAVE THIS.", "end_sub": "TRY IT TODAY."},
    voice={"timed": [[0.9, "हाथ कंधों के नीचे रखिए।"], [2.6, "शरीर एक सीधी लाइन में।"], [4.3, "नीचे आते समय कंट्रोल रखिए।"]],
           "outro": "सेव कर लीजिए।"},
    caption="3 push-up tips: hands under your shoulders, body in one straight line, and lower with control.\n\nFilm a set from the side and check your line. Save this for your next push-up day.\n\n#pushups #pushuptips #gymtips #halfscoop",
    keywords=["push-up tips", "push-up form"])

add(id="versus_log", template="versus", spec={
    "title": "LOG YOUR SETS?", "subtitle": "WHO PROGRESSES?",
    "left": {"label": "NO LOG", "color": "white", "reps": ["done", "done", "fail", "skip", "skip"]},
    "right": {"label": "LOGGED", "color": "accent", "reps": ["done", "done", "done", "done", "done"], "pace": 0.8},
    "end_title": "LOG EVERY SET.", "end_sub": "BEAT LAST WEEK."},
    voice={"timed": [[0.6, "सेट लिखते हैं या नहीं? देखिए।"], [7.0, "जो लिखता है, उसे अगला टारगेट पता होता है।"]],
           "outro": "हर सेट लिखिए।"},
    caption="Do you log your sets? When you write down last week's weight and reps, you know exactly what to beat today.\n\nSave this and log your next set.\n\n#workoutlog #progressiveoverload #gymtips #halfscoop",
    keywords=["workout log", "progressive overload"])

add(id="timer_plank", template="timer", spec={
    "title": "PLANK HOLD TIMER", "subtitle": "COUNT IT DOWN.", "label": "PLANK HOLD", "from": 30, "unit": "HOLD",
    "points": ["Squeeze your glutes", "Body in one line", "Keep breathing"],
    "end_title": "HOLD IT STRONG.", "end_sub": "TIME YOUR SET."},
    voice={"points": ["ग्लूट्स टाइट रखिए।", "शरीर एक सीधी लाइन में।", "साँस लेते रहिए।"], "outro": "टाइमर लगाइए।"},
    caption="A plank hold countdown. Squeeze your glutes, keep your body in one line and keep breathing.\n\nTime your next plank and save this.\n\n#plank #corestrength #gymtips #halfscoop",
    keywords=["plank hold", "core workout"])

add(id="form_squat_heels", template="form", spec={
    "title": "SQUAT HEEL CHECK", "subtitle": "WRONG VS RIGHT.",
    "wrong": ["Heels lift off", "Chest folds forward"], "right": ["Feet stay flat", "Chest stays tall"], "reps": 3,
    "end_title": "FILM YOUR SETS.", "end_sub": "CHECK YOUR FEET."},
    voice={"timed": [[0.6, "स्क्वाट फ़ॉर्म चेक। गलत बनाम सही।"], [7.0, "पैर ज़मीन पर, सीना ऊपर।"]],
           "outro": "अपना सेट रिकॉर्ड कीजिए।"},
    caption="Squat form check: heels lifting and chest folding forward, versus feet flat and chest tall.\n\nFilm your next squat set from the side. Comment SQUAT if you want a bracing breakdown.\n\n#squat #squatform #gymtips #halfscoop",
    keywords=["squat form", "squat tips"])

add(id="tier_habits", template="tier", spec={
    "title": "GYM HABITS TIER LIST", "subtitle": "MY HONEST RANKING.",
    "items": [{"name": "LOG WORKOUTS", "tier": "S"}, {"name": "SLEEP ENOUGH", "tier": "S"},
              {"name": "WARM-UP SETS", "tier": "A"}, {"name": "CARDIO FINISHER", "tier": "B"},
              {"name": "MAX OUT DAILY", "tier": "C"}],
    "end_title": "AGREE?", "end_sub": "COMMENT YOUR S TIER."},
    voice={"items": ["वर्कआउट लिखना। एस।", "भरपूर नींद। एस।", "वार्म-अप सेट। ए।", "कार्डियो फ़िनिशर। बी।", "रोज़ मैक्स लगाना। सी।"],
           "outro": "आप क्या मानते हैं?"},
    caption="My gym habits tier list. Logging workouts and sleeping enough are S tier for me, warm-up sets are A, a cardio finisher is B and maxing out every day is C.\n\nThis is my opinion, so comment your S tier habit.\n\n#gymhabits #gymtierlist #gymtips #halfscoop",
    keywords=["gym habits", "gym tier list"])

add(id="week_upperlower", template="week", spec={
    "title": "UPPER LOWER SPLIT", "subtitle": "A SIMPLE WEEK.",
    "days": [{"day": "MON", "what": "UPPER"}, {"day": "TUE", "what": "LOWER"}, {"day": "WED", "what": "REST"},
             {"day": "THU", "what": "UPPER"}, {"day": "FRI", "what": "LOWER"}, {"day": "SAT", "what": "REST"},
             {"day": "SUN", "what": "REST"}],
    "end_title": "SAVE THIS WEEK.", "end_sub": "RUN IT FOR A MONTH."},
    voice={"items": ["सोमवार, ऊपरी शरीर।", "मंगलवार, निचला शरीर।", "बुधवार, आराम।", "गुरुवार, ऊपरी शरीर।",
                     "शुक्रवार, निचला शरीर।", "शनिवार, आराम।", "रविवार, आराम।"],
           "outro": "चार दिन ट्रेनिंग।"},
    caption="An upper lower split is a simple 7 day week: upper Monday, lower Tuesday, rest Wednesday, then upper Thursday and lower Friday, with rest on the weekend.\n\nSave this week for your next program.\n\n#upperlower #workoutsplit #gymtips #halfscoop",
    keywords=["upper lower split", "workout split"])

add(id="growth_pushups", template="growth", spec={
    "title": "ADD 1 REP A WEEK", "subtitle": "EXAMPLE PROGRESS.", "unit": "PUSH-UPS IN ONE SET (EXAMPLE)",
    "bars": [{"label": "WK 1", "value": 8}, {"label": "WK 2", "value": 10}, {"label": "WK 3", "value": 11},
             {"label": "WK 4", "value": 13}],
    "end_title": "LOG EVERY SET.", "end_sub": "BEAT LAST WEEK."},
    voice={"items": ["पहला हफ़्ता। आठ।", "दूसरा हफ़्ता। दस।", "तीसरा हफ़्ता। ग्यारह।", "चौथा हफ़्ता। तेरह।"],
           "outro": "यह उदाहरण है।"},
    caption="An example of how small weekly wins add up: 8 push-ups in week 1 and 13 by week 4. These numbers are an example, not a promise.\n\nLog your own reps and try to beat last week. Save this.\n\n#pushups #progressiveoverload #gymtips #halfscoop",
    keywords=["push-ups", "progressive overload"])

add(id="dodont_squat", template="dodont", spec={
    "title": "SQUAT DOS AND DONTS", "subtitle": "CHECK YOURSELF.",
    "items": [{"text": "Brace your core first", "ok": True}, {"text": "Let your heels lift", "ok": False},
              {"text": "Control the way down", "ok": True}, {"text": "Rush out of the bottom", "ok": False}],
    "end_title": "BE STRICT.", "end_sub": "SQUAT SAFER."},
    voice={"items": ["करें। पहले कोर टाइट कीजिए।", "न करें। एड़ियाँ उठाना।", "करें। नीचे आते समय कंट्रोल।", "न करें। नीचे से जल्दबाज़ी।"],
           "outro": "सख़्त फ़ॉर्म।"},
    caption="Squat dos and don'ts: brace your core, control the way down, keep your heels planted and do not rush out of the bottom.\n\nSave this for your next leg day.\n\n#squat #squattips #gymtips #halfscoop",
    keywords=["squat tips", "squat form"])

add(id="ladder_pushup", template="ladder", spec={
    "title": "PUSH-UP LADDER", "subtitle": "CLIMB ONE STEP.",
    "items": [{"name": "Wall push-up", "text": "Start here"}, {"name": "Incline push-up", "text": "Hands on a bench"},
              {"name": "Knee push-up", "text": "Full range"}, {"name": "Full push-up", "text": "Straight body"},
              {"name": "Slow push-up", "text": "Control every rep"}],
    "end_title": "SAVE THIS.", "end_sub": "FIND YOUR STEP."},
    voice={"items": ["पहली सीढ़ी, दीवार पर पुश-अप।", "दूसरी, बेंच पर हाथ रखकर।", "तीसरी, घुटनों पर।", "चौथी, पूरा पुश-अप।", "पाँचवीं, धीमा पुश-अप।"],
           "outro": "अपनी सीढ़ी चुनिए।"},
    caption="A push-up ladder: wall, incline, knee, full and slow push-ups. Find your step and climb one rung at a time.\n\nSave this and tell me which step you are on.\n\n#pushupprogression #pushups #gymtips #halfscoop",
    keywords=["push-up progression", "push-ups"])

add(id="barbell_60", template="barbell", spec={
    "title": "LOAD 60 KG", "subtitle": "BAR PLUS PLATES.", "bar": 20, "plates": [15, 5],
    "end_title": "DO THE MATH.", "end_sub": "BAR PLUS TWO SIDES."},
    voice={"items": ["पंद्रह किलो हर तरफ़।", "पाँच किलो हर तरफ़।"], "outro": "कुल साठ किलो।"},
    caption="How to load 60 kg: a 20 kg bar plus 15 kg and 5 kg plates on each side. Bar plus both sides adds up to 60 kg.\n\nSave this for plate math on a busy day.\n\n#plates #barbell #gymtips #halfscoop",
    keywords=["plate math", "barbell"])

add(id="checklist_prelift", template="checklist", spec={
    "title": "PRE-LIFT CHECK", "subtitle": "BEFORE YOUR FIRST SET.",
    "items": ["Light warm-up sets", "Safety pins set", "Water nearby", "Training log open", "Phone on silent"],
    "end_title": "READY TO LIFT.", "end_sub": "GO TRAIN."},
    voice={"items": ["हल्के वार्म-अप सेट।", "सेफ़्टी पिन सेट।", "पानी पास में।", "लॉग खुला रखिए।", "फ़ोन साइलेंट।"],
           "outro": "अब शुरू कीजिए।"},
    caption="A pre-lift checklist: light warm-up sets, safety pins set, water nearby, your training log open and your phone on silent.\n\nSave this before your next session.\n\n#gymchecklist #gymroutine #gymtips #halfscoop",
    keywords=["gym checklist", "warm-up sets"])

add(id="poll_squat_dead", template="poll", needs_real_data=True, spec={
    "title": "SQUAT OR DEADLIFT?", "subtitle": "PICK ONE.", "left": {"name": "SQUAT", "pct": 0},
    "right": {"name": "DEADLIFT", "pct": 0}, "end_title": "COMMENT YOURS.", "end_sub": "NO FENCE SITTING."},
    voice={"timed": [[0.6, "स्क्वाट या डेडलिफ़्ट?"], [4.6, "नतीजे देखिए।"]], "outro": "आप क्या चुनेंगे?"},
    caption="Squat or deadlift? Here are the results of my Story poll.\n\nComment your pick.\n\n#squat #deadlift #gymtips #halfscoop",
    keywords=["squat or deadlift"])

CAP = {
 "tips_pushup": ("3 push-up tips: hands under your shoulders, a straight body line, and a slow lower.\n\nFilm a set from the side to check your push-up form. Save this for your next push-up day.\n\n#pushups #pushuptips #gymtips #halfscoop", ["push-up tips", "push-up form"]),
 "versus_log": ("Do you log your sets? Writing down last week's reps shows you what to beat today.\n\nA simple workout log keeps progressive overload honest. Save this and log your next set.\n\n#workoutlog #progressiveoverload #gymtips #halfscoop", ["workout log", "progressive overload"]),
 "timer_plank": ("A plank hold countdown: squeeze your glutes, keep one line and keep breathing.\n\nThis core workout is simple, so time your next plank. Save this.\n\n#plank #corestrength #gymtips #halfscoop", ["plank hold", "core workout"]),
 "form_squat_heels": ("Squat form check: heels lifting and chest folding, versus feet flat and chest tall.\n\nFilm your next set from the side for better squat tips. Comment SQUAT if you want a bracing breakdown.\n\n#squat #squatform #gymtips #halfscoop", ["squat form", "squat tips"]),
 "tier_habits": ("My gym habits tier list: logging and sleep are S, warm-up sets A, cardio finisher B, daily maxing C.\n\nThis gym tier list is my opinion. Comment your S tier habit.\n\n#gymhabits #gymtierlist #gymtips #halfscoop", ["gym habits", "gym tier list"]),
 "week_upperlower": ("An upper lower split week: upper Monday, lower Tuesday, rest Wednesday, repeat Thursday and Friday.\n\nThis workout split keeps weekends free for rest. Save this week for your next program.\n\n#upperlower #workoutsplit #gymtips #halfscoop", ["upper lower split", "workout split"]),
 "growth_pushups": ("An example of weekly wins adding up: 8 push-ups in week 1 and 13 by week 4. Example only, not a promise.\n\nProgressive overload can be this small. Log your reps and save this.\n\n#pushups #progressiveoverload #gymtips #halfscoop", ["push-ups", "progressive overload"]),
 "dodont_squat": ("Squat dos and don'ts: brace, control the way down, keep your heels planted, do not rush the bottom.\n\nGood squat form and squat tips start with a strict set. Save this for leg day.\n\n#squat #squattips #gymtips #halfscoop", ["squat tips", "squat form"]),
 "ladder_pushup": ("A push-up progression: wall, incline, knee, full and slow push-ups.\n\nFind your step in this push-up progression and climb one rung at a time. Save this.\n\n#pushupprogression #pushups #gymtips #halfscoop", ["push-up progression", "push-ups"]),
 "checklist_prelift": ("A pre-lift gym checklist: warm-up sets, safety pins set, water nearby, log open, phone silent.\n\nRun this checklist before your first set. Save this for your next session.\n\n#gymchecklist #gymroutine #gymtips #halfscoop", ["gym checklist", "warm-up sets"]),
}
for i in I:
    if i["id"] in CAP:
        i["caption"], i["keywords"] = CAP[i["id"]]
json.dump({"ideas": I}, open("ideas.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(I), "ideas written")
