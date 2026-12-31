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
           "outro": "क्या आप भी यही मानते थे?"},
    caption="Two gym myths, sorted. Sweat is how your body cools down, not a fat meter.\n\nBuilding visible muscle takes months of steady training, so these fitness tips come down to patience. Which myth did you believe longest? Comment MYTH.\n\n#gymmyths #fitnesstips #gymtips #halfscoop",
    keywords=["gym myths", "fitness tips"])

add(id="tips_pushup", template="tips", spec={
    "title": "3 PUSH-UP TIPS", "subtitle": "FIX YOUR REPS.",
    "items": ["Hands under your shoulders", "Body in one straight line", "Lower with control"],
    "end_title": "SAVE THIS.", "end_sub": "TRY IT TODAY."},
    voice={"timed": [[0.9, "हाथ कंधों के नीचे रखिए।"], [2.6, "शरीर एक सीधी लाइन में।"], [4.3, "नीचे आते समय कंट्रोल रखिए।"]],
           "outro": "आपका पुश-अप फ़ॉर्म कैसा है?"},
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
    voice={"points": ["ग्लूट्स टाइट रखिए।", "शरीर एक सीधी लाइन में।", "साँस लेते रहिए।"], "outro": "आप कितनी देर टिक पाते हैं?"},
    caption="A plank hold countdown. Squeeze your glutes, keep your body in one line and keep breathing.\n\nTime your next plank and save this.\n\n#plank #corestrength #gymtips #halfscoop",
    keywords=["plank hold", "core workout"])

add(id="form_squat_heels", template="form", spec={
    "title": "SQUAT HEEL CHECK", "subtitle": "WRONG VS RIGHT.",
    "wrong": ["Heels lift off", "Chest folds forward"], "right": ["Feet stay flat", "Chest stays tall"], "reps": 3,
    "end_title": "FILM YOUR SETS.", "end_sub": "CHECK YOUR FEET."},
    voice={"timed": [[0.6, "स्क्वाट फ़ॉर्म चेक। गलत बनाम सही।"], [7.0, "पैर ज़मीन पर, सीना ऊपर।"]],
           "outro": "आपकी एड़ियाँ ज़मीन पर रहती हैं?"},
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
           "outro": "आप हफ़्ते में कितने दिन ट्रेन करते हैं?"},
    caption="An upper lower split is a simple 7 day week: upper Monday, lower Tuesday, rest Wednesday, then upper Thursday and lower Friday, with rest on the weekend.\n\nSave this week for your next program.\n\n#upperlower #workoutsplit #gymtips #halfscoop",
    keywords=["upper lower split", "workout split"])

add(id="growth_pushups", template="growth", spec={
    "title": "ADD 1 REP A WEEK", "subtitle": "EXAMPLE PROGRESS.", "unit": "PUSH-UPS IN ONE SET (EXAMPLE)",
    "bars": [{"label": "WK 1", "value": 8}, {"label": "WK 2", "value": 10}, {"label": "WK 3", "value": 11},
             {"label": "WK 4", "value": 13}],
    "end_title": "LOG EVERY SET.", "end_sub": "BEAT LAST WEEK."},
    voice={"items": ["पहला हफ़्ता। आठ।", "दूसरा हफ़्ता। दस।", "तीसरा हफ़्ता। ग्यारह।", "चौथा हफ़्ता। तेरह।"],
           "outro": "यह सिर्फ़ उदाहरण है। आप कितने रेप्स जोड़ेंगे?"},
    caption="An example of how small weekly wins add up: 8 push-ups in week 1 and 13 by week 4. These numbers are an example, not a promise.\n\nLog your own reps and try to beat last week. Save this.\n\n#pushups #progressiveoverload #gymtips #halfscoop",
    keywords=["push-ups", "progressive overload"])

add(id="dodont_squat", template="dodont", spec={
    "title": "SQUAT DOS AND DONTS", "subtitle": "CHECK YOURSELF.",
    "items": [{"text": "Brace your core first", "ok": True}, {"text": "Let your heels lift", "ok": False},
              {"text": "Control the way down", "ok": True}, {"text": "Rush out of the bottom", "ok": False}],
    "end_title": "BE STRICT.", "end_sub": "SQUAT SAFER."},
    voice={"items": ["करें। पहले कोर टाइट कीजिए।", "न करें। एड़ियाँ उठाना।", "करें। नीचे आते समय कंट्रोल।", "न करें। नीचे से जल्दबाज़ी।"],
           "outro": "आपका स्क्वाट कितना सख़्त है?"},
    caption="Squat dos and don'ts: brace your core, control the way down, keep your heels planted and do not rush out of the bottom.\n\nSave this for your next leg day.\n\n#squat #squattips #gymtips #halfscoop",
    keywords=["squat tips", "squat form"])

add(id="ladder_pushup", template="ladder", spec={
    "title": "PUSH-UP LADDER", "subtitle": "CLIMB ONE STEP.",
    "items": [{"name": "Wall push-up", "text": "Start here"}, {"name": "Incline push-up", "text": "Hands on a bench"},
              {"name": "Knee push-up", "text": "Full range"}, {"name": "Full push-up", "text": "Straight body"},
              {"name": "Slow push-up", "text": "Control every rep"}],
    "end_title": "SAVE THIS.", "end_sub": "FIND YOUR STEP."},
    voice={"items": ["पहली सीढ़ी, दीवार पर पुश-अप।", "दूसरी, बेंच पर हाथ रखकर।", "तीसरी, घुटनों पर।", "चौथी, पूरा पुश-अप।", "पाँचवीं, धीमा पुश-अप।"],
           "outro": "आप किस सीढ़ी पर हैं?"},
    caption="A push-up ladder: wall, incline, knee, full and slow push-ups. Find your step and climb one rung at a time.\n\nSave this and tell me which step you are on.\n\n#pushupprogression #pushups #gymtips #halfscoop",
    keywords=["push-up progression", "push-ups"])

add(id="barbell_60", template="barbell", spec={
    "title": "LOAD 60 KG", "subtitle": "BAR PLUS PLATES.", "bar": 20, "plates": [15, 5],
    "end_title": "DO THE MATH.", "end_sub": "BAR PLUS TWO SIDES."},
    voice={"items": ["पंद्रह किलो हर तरफ़।", "पाँच किलो हर तरफ़।"], "outro": "कुल साठ किलो। आप कितना लोड करते हैं?"},
    caption="How to load 60 kg: a 20 kg bar plus 15 kg and 5 kg plates on each side. Bar plus both sides adds up to 60 kg.\n\nSave this for plate math on a busy day.\n\n#plates #barbell #gymtips #halfscoop",
    keywords=["plate math", "barbell"])

add(id="checklist_prelift", template="checklist", spec={
    "title": "PRE-LIFT CHECK", "subtitle": "BEFORE YOUR FIRST SET.",
    "items": ["Light warm-up sets", "Safety pins set", "Water nearby", "Training log open", "Phone on silent"],
    "end_title": "READY TO LIFT.", "end_sub": "GO TRAIN."},
    voice={"items": ["हल्के वार्म-अप सेट।", "सेफ़्टी पिन सेट।", "पानी पास में।", "लॉग खुला रखिए।", "फ़ोन साइलेंट।"],
           "outro": "आपकी लिस्ट में और क्या है?"},
    caption="A pre-lift checklist: light warm-up sets, safety pins set, water nearby, your training log open and your phone on silent.\n\nSave this before your next session.\n\n#gymchecklist #gymroutine #gymtips #halfscoop",
    keywords=["gym checklist", "warm-up sets"])

add(id="poll_squat_dead", template="poll", spec={
    "title": "SQUAT OR DEADLIFT?", "subtitle": "PICK ONE.", "left": {"name": "SQUAT", "pct": None},
    "right": {"name": "DEADLIFT", "pct": None}, "end_title": "COMMENT YOURS.", "end_sub": "NO FENCE SITTING."},
    voice={"timed": [[0.6, "स्क्वाट या डेडलिफ़्ट?"], [3.2, "पूरे साल सिर्फ़ एक लिफ़्ट। कौन सी चुनेंगे?"]], "outro": "कमेंट कीजिए।"},
    caption="Squat or deadlift: you get 1 lift for the next 12 months.\n\nStrength, size, back pain, time in the gym, all of it counts when you pick. Comment SQUAT or DEADLIFT below.\n\n#squat #deadlift #gymtips #halfscoop",
    keywords=["squat or deadlift"])

add(id="quiz_legs", template="quiz", spec={
    "title": "GYM QUIZ", "subtitle": "3 SECONDS TO ANSWER.",
    "question": "Which move trains the most leg muscles at once?",
    "options": ["Leg extension", "Barbell squat", "Calf raise"], "answer": 1,
    "why": "Squats work many muscles at once.",
    "end_title": "SAVE THIS.", "end_sub": "QUIZ YOUR GYM FRIEND."},
    voice={"timed": [[0.8, "कौन सी एक्सरसाइज़ एक साथ सबसे ज़्यादा पैर की मसल्स चलाती है? तीन सेकंड।"],
                     [3.4, "लेग एक्सटेंशन, बारबेल स्क्वाट, या काफ़ रेज़?"],
                     [7.2, "जवाब, बारबेल स्क्वाट। स्क्वाट एक साथ कई मसल्स चलाता है।"]],
           "outro": "आपने क्या चुना?"},
    caption="x", keywords=["leg day"])

add(id="clock_gymday", template="clock", spec={
    "title": "MY GYM DAY CLOCK", "subtitle": "AN EXAMPLE DAY.",
    "blocks": [{"from": 6, "to": 7, "label": "WAKE + WATER"}, {"from": 8, "to": 9, "label": "BREAKFAST"},
               {"from": 13, "to": 14, "label": "LUNCH"}, {"from": 18, "to": 19.5, "label": "TRAIN"},
               {"from": 22, "to": 24, "label": "SLEEP"}],
    "end_title": "BUILD YOUR DAY.", "end_sub": "SAVE THIS."},
    voice={"timed": [[0.8, "मेरा जिम वाला दिन, पाँच हिस्सों में।"], [3.2, "सुबह छह बजे, पानी।"], [4.5, "आठ बजे, नाश्ता।"],
                     [6.0, "एक बजे, लंच।"], [7.9, "शाम छह बजे, ट्रेनिंग।"], [9.4, "रात दस बजे, नींद।"]],
           "outro": "आपकी ट्रेनिंग किस घंटे होती है?"},
    caption="x", keywords=["gym day"])

add(id="calendar_30", template="calendar", spec={
    "title": "30 DAYS", "subtitle": "SHOW UP EVERY DAY.", "days": 30, "cols": 6, "unit": "DAY",
    "goal": "ONE WORKOUT A DAY", "end_title": "SAVE. SHARE.", "end_sub": "COMMENT DAY 1."},
    voice={"timed": [[0.8, "तीस दिन, दस सेकंड में।"], [5.6, "पंद्रहवाँ दिन।"], [9.8, "तीसवाँ दिन। हो गया।"]],
           "outro": "दिन एक, कब से?"},
    caption="x", keywords=["30 day challenge"])

add(id="quiz_rpe", template="quiz", spec={
    "title": "GYM QUIZ", "subtitle": "3 SECONDS TO ANSWER.",
    "question": "What does RPE stand for?",
    "options": ["Rate of Perceived Exertion", "Reps Per Exercise", "Rest Period Extension"], "answer": 0,
    "why": "It rates how hard a set felt.",
    "end_title": "COMMENT + SAVE", "end_sub": "YOUR ANSWER BELOW."},
    voice={"timed": [[0.8, "क्या आप जानते हैं, आरपीई का मतलब क्या है? तीन सेकंड।"],
                     [3.4, "रेट ऑफ़ परसीव्ड एक्ज़र्शन, रेप्स पर एक्सरसाइज़, या रेस्ट पीरियड एक्सटेंशन?"],
                     [7.2, "जवाब, रेट ऑफ़ परसीव्ड एक्ज़र्शन। यानी सेट कितना भारी लगा।"]],
           "outro": "आपका पिछला सेट कितने का था?"},
    caption="x", keywords=["rpe"])

add(id="ladder_pullup", template="ladder", spec={
    "title": "PULL-UP LADDER", "subtitle": "5 STEPS TO ONE.",
    "items": [{"name": "Dead hang", "text": "Grip and shoulders"}, {"name": "Scapular pulls", "text": "Shoulders down"},
              {"name": "Band-assisted", "text": "Light band"}, {"name": "Negative pull-up", "text": "Lower slowly"},
              {"name": "Full pull-up", "text": "Chin over bar"}],
    "end_title": "SAVE THIS.", "end_sub": "FIND YOUR STEP."},
    voice={"items": ["पहली सीढ़ी, डेड हैंग।", "दूसरी, कंधे नीचे खींचना।", "तीसरी, बैंड की मदद से।", "चौथी, धीरे उतरना।", "पाँचवीं, पूरा पुल-अप।"],
           "outro": "आप किस सीढ़ी पर हैं?"},
    caption="x", keywords=["pull-up progression"])

add(id="quiz_muscle", template="quiz", spec={
    "title": "GYM QUIZ", "subtitle": "3 SECONDS TO ANSWER.",
    "question": "Which is the biggest muscle in the body?",
    "options": ["Biceps", "Gluteus maximus", "Pecs"], "answer": 1,
    "why": "The gluteus maximus is the biggest.",
    "end_title": "SAVE. SHARE.", "end_sub": "COMMENT YOUR GUESS."},
    voice={"timed": [[0.8, "Body का sabse bada muscle कौन सा? Three seconds।"],
                     [3.0, "Biceps, gluteus maximus, या pecs?"],
                     [7.0, "Answer, glutes। Gluteus maximus सबसे बड़ा muscle है।"]],
           "outro": "तुम्हारा muscle guess क्या था? Comment करो, save करो, share करो।"},
    caption="x", keywords=["biggest muscle"])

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
 "quiz_legs": ("Quiz: which move trains the most leg muscles at once? Leg extension, barbell squat or calf raise.\n\nSettle it before your next leg day. Comment your answer below.\n\n#legday #squat #gymquiz #halfscoop", ["leg day", "barbell squat"]),
 "quiz_muscle": ("Quiz: which is the biggest muscle in the body? Biceps, gluteus maximus or pecs.\n\nThe answer is in the reel. Comment your guess for the biggest muscle.\n\n#gymquiz #glutes #musclefacts #halfscoop", ["biggest muscle", "gluteus maximus"]),
 "quiz_rpe": ("Quiz: what does RPE stand for? Rate of Perceived Exertion, Reps Per Exercise or Rest Period Extension.\n\nRPE rates how hard a set felt, so it helps you pick your next weight for strength training. Comment your answer below.\n\n#rpe #gymquiz #strengthtraining #halfscoop", ["rpe", "strength training"]),
 "ladder_pullup": ("A pull-up progression in 5 steps: dead hang, scapular pulls, band-assisted, negatives and a full pull-up.\n\nPull-ups get easier one step at a time, so find your step in this pull-up progression. Save this.\n\n#pullups #pullupprogression #gymtips #halfscoop", ["pull-up progression", "pull-ups"]),
 "clock_gymday": ("An example gym day in 5 blocks: water at 6, breakfast at 8, lunch at 1, training at 6 pm and sleep at 10.\n\nBuild your own daily routine around your schedule. Save this.\n\n#gymroutine #dailyroutine #gymtips #halfscoop", ["gym day", "daily routine"]),
 "calendar_30": ("A 30 day challenge in one reel: 30 workouts, one square at a time, until the grid is full.\n\nThis workout challenge needs one workout a day. Comment DAY1 below if you start today.\n\n#30daychallenge #workoutchallenge #gymtips #halfscoop", ["30 day challenge", "workout challenge"]),
 "checklist_prelift": ("A pre-lift gym checklist: warm-up sets, safety pins set, water nearby, log open, phone silent.\n\nRun this checklist before your first set. Save this for your next session.\n\n#gymchecklist #gymroutine #gymtips #halfscoop", ["gym checklist", "warm-up sets"]),
}
for i in I:
    if i["id"] in CAP:
        i["caption"], i["keywords"] = CAP[i["id"]]
# Natural Hinglish narration (owner rule 8): easy spoken Hindi mixed with plain English gym words.
V = {
 "myth_sweat": {"pairs": [["पसीना आया मतलब fat जला?", "नहीं, पसीना बस body को cool करता है।"], ["Weights से जल्दी bulky हो जाते हैं?", "Muscle बनने में months लगते हैं।"]], "outro": "आप भी यही मानते थे ना?"},
 "tips_pushup": {"timed": [[0.9, "Hands कंधों के नीचे रखिए।"], [2.6, "Body एक straight line में।"], [4.3, "नीचे slow जाइए, control में।"]], "outro": "आपका push-up form कैसा है?"},
 "versus_log": {"timed": [[0.6, "Sets log करते हैं? देखिए।"], [7.0, "जो log करता है, उसे next target पता होता है।"]], "outro": "आप हर set log करते हैं?"},
 "timer_plank": {"points": ["Glutes tight रखिए।", "Body एक straight line में।", "Breathing मत रोकिए।"], "outro": "आप कितनी देर hold कर पाते हैं?"},
 "form_squat_heels": {"timed": [[0.6, "Squat form check। Wrong बनाम right।"], [7.0, "Feet flat, chest ऊपर।"]], "outro": "आपकी heels ground पर रहती हैं?"},
 "tier_habits": {"items": ["Workout log करना। S।", "पूरी नींद। S।", "Warm-up sets। A।", "Cardio finisher। B।", "रोज़ max लगाना। C।"], "outro": "आपकी S tier habit कौन सी है?"},
 "week_upperlower": {"items": ["Monday, upper body।", "Tuesday, lower body।", "Wednesday, rest।", "Thursday, upper body।", "Friday, lower body।", "Saturday, rest।", "Sunday, rest।"], "outro": "आप हफ़्ते में कितने दिन train करते हैं?"},
 "growth_pushups": {"items": ["Week one, eight।", "Week two, ten।", "Week three, eleven।", "Week four, thirteen।"], "outro": "ये बस एक example है। आप कितने reps add करेंगे?"},
 "dodont_squat": {"items": ["Do। पहले core tight कीजिए।", "Don't। Heels उठाना।", "Do। नीचे जाते time control।", "Don't। Bottom पर जल्दी करना।"], "outro": "आपका squat कितना strict है?"},
 "ladder_pushup": {"items": ["Step one, wall push-up।", "Step two, bench पर hands रखकर।", "Step three, knee push-up।", "Step four, full push-up।", "Step five, slow push-up।"], "outro": "आप किस step पर हैं?"},
 "barbell_60": {"items": ["Fifteen kilo हर side।", "Five kilo हर side।"], "outro": "Total sixty kilo। आप कितना load करते हैं?"},
 "checklist_prelift": {"items": ["Light warm-up sets।", "Safety pins set।", "Water पास में।", "Log खुला रखिए।", "Phone silent।"], "outro": "आपकी list में और क्या है?"},
 "poll_squat_dead": {"timed": [[0.6, "Squat या deadlift?"], [3.2, "पूरे साल सिर्फ़ एक lift। कौन सा चुनेंगे?"]], "outro": "Comment में बताइए।"},
 "quiz_legs": {"timed": [[0.8, "कौन सा move एक साथ सबसे ज़्यादा leg muscles चलाता है? Three seconds।"], [3.4, "Leg extension, barbell squat, या calf raise?"], [7.2, "Answer, barbell squat। Squat एक साथ कई muscles चलाता है।"]], "outro": "आपने क्या चुना?"},
 "clock_gymday": {"timed": [[0.8, "मेरा gym day, five blocks में।"], [3.2, "सुबह six बजे, water।"], [4.5, "Eight बजे, breakfast।"], [6.0, "One बजे, lunch।"], [7.9, "शाम six बजे, training।"], [9.4, "रात ten बजे, sleep।"]], "outro": "आपकी training किस time होती है?"},
 "calendar_30": {"timed": [[0.8, "तुम्हारे पास thirty दिन हैं। क्या करोगे?"], [3.0, "Day one से start। रोज़ एक workout, बस इतना।"], [5.6, "Day fifteen। आधा रास्ता पूरा।"], [9.8, "Day thirty। Done! एक महीने की consistency।"]], "outro": "तुम्हारे thirty दिन कब start? Comment में day one लिखो, save करो, share करो।"},
 "quiz_rpe": {"timed": [[0.8, "RPE का मतलब पता है? Three seconds।"], [3.4, "Rate of Perceived Exertion, Reps Per Exercise, या Rest Period Extension?"], [7.2, "Answer, Rate of Perceived Exertion। मतलब set कितना heavy लगा।"]], "outro": "आपका last set कितने RPE का था? Comment करो और save कर लो।"},
 "ladder_pullup": {"items": ["Step one, dead hang।", "Step two, scapular pulls।", "Step three, band की help से।", "Step four, slowly नीचे आना।", "Step five, full pull-up।"], "outro": "आप किस step पर हैं?"},
}
for i in I:
    if i["id"] in V:
        i["voice"] = V[i["id"]]

json.dump({"ideas": I}, open("ideas.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(I), "ideas written")
