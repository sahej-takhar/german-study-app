"""
DEUTSCH 1 FINAL TRAINER  -  a Streamlit study game
---------------------------------------------------
Run it:
    pip install streamlit   (version 1.37 or newer)
    streamlit run app.py

Progress and multiplayer data are saved in deutsch_multiplayer.db next to this file.
MULTIPLAYER: everyone has to open the SAME running app (see notes in the chat).

WHERE TO CUSTOMIZE (all the "data" lives in the sections marked DATA):
  - VERBS, NOUNS, VOCAB_RAW, MATCH_PAIRS, COMP_MC, STORIES, INTERVIEWS, SCENES
  - EXAM_BLUEPRINT (how many points each part of the mock exam is worth)
Add your teacher's actual vocab / verbs / nouns there and the whole app updates.
"""
import copy
import datetime as dt
import json
import os
import random
import re
import sqlite3
import time

import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Deutsch 1 Final Trainer", page_icon="🇩🇪", layout="centered")

try:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))
except NameError:
    APP_DIR = os.getcwd()
DB_PATH = os.path.join(APP_DIR, "deutsch_multiplayer.db")
FINAL_DATE = dt.date(2026, 12, 16)
SECTIONS = ["Viewing", "Listening", "Reading", "Comprehension", "Conjugation", "Gender/Plural"]

# How the 60 mock-exam points are split. Must add up to 60. Edit to match your teacher's test.
EXAM_BLUEPRINT = {
    "Viewing": 6,
    "Listening": 10,
    "Reading": 12,
    "Comprehension": 12,
    "Conjugation": 10,
    "Gender/Plural": 10,
}
EXAM_TOTAL = sum(EXAM_BLUEPRINT.values())  # 60
PRUEFUNG_WEIGHT = 0.25  # Prüfung category = 25% of the grade

# =====================================================================
# DATA: VERBS  (ich, du, er/sie/es, wir, ihr, sie/Sie)
# =====================================================================
VERBS = {
    "sein (to be)": ["bin", "bist", "ist", "sind", "seid", "sind"],
    "haben (to have)": ["habe", "hast", "hat", "haben", "habt", "haben"],
    "werden (to become)": ["werde", "wirst", "wird", "werden", "werdet", "werden"],
    "wissen (to know a fact)": ["weiß", "weißt", "weiß", "wissen", "wisst", "wissen"],
    "machen (to make/do)": ["mache", "machst", "macht", "machen", "macht", "machen"],
    "spielen (to play)": ["spiele", "spielst", "spielt", "spielen", "spielt", "spielen"],
    "wohnen (to live)": ["wohne", "wohnst", "wohnt", "wohnen", "wohnt", "wohnen"],
    "lernen (to learn)": ["lerne", "lernst", "lernt", "lernen", "lernt", "lernen"],
    "kommen (to come)": ["komme", "kommst", "kommt", "kommen", "kommt", "kommen"],
    "trinken (to drink)": ["trinke", "trinkst", "trinkt", "trinken", "trinkt", "trinken"],
    "hören (to hear)": ["höre", "hörst", "hört", "hören", "hört", "hören"],
    "kaufen (to buy)": ["kaufe", "kaufst", "kauft", "kaufen", "kauft", "kaufen"],
    "heißen (to be called)": ["heiße", "heißt", "heißt", "heißen", "heißt", "heißen"],
    "tanzen (to dance)": ["tanze", "tanzt", "tanzt", "tanzen", "tanzt", "tanzen"],
    "arbeiten (to work)": ["arbeite", "arbeitest", "arbeitet", "arbeiten", "arbeitet", "arbeiten"],
    "fahren (to drive/go)": ["fahre", "fährst", "fährt", "fahren", "fahrt", "fahren"],
    "schlafen (to sleep)": ["schlafe", "schläfst", "schläft", "schlafen", "schlaft", "schlafen"],
    "laufen (to run/walk)": ["laufe", "läufst", "läuft", "laufen", "lauft", "laufen"],
    "essen (to eat)": ["esse", "isst", "isst", "essen", "esst", "essen"],
    "sprechen (to speak)": ["spreche", "sprichst", "spricht", "sprechen", "sprecht", "sprechen"],
    "geben (to give)": ["gebe", "gibst", "gibt", "geben", "gebt", "geben"],
    "nehmen (to take)": ["nehme", "nimmst", "nimmt", "nehmen", "nehmt", "nehmen"],
    "lesen (to read)": ["lese", "liest", "liest", "lesen", "lest", "lesen"],
    "sehen (to see)": ["sehe", "siehst", "sieht", "sehen", "seht", "sehen"],
    "können (can)": ["kann", "kannst", "kann", "können", "könnt", "können"],
    "müssen (must)": ["muss", "musst", "muss", "müssen", "müsst", "müssen"],
    "wollen (to want)": ["will", "willst", "will", "wollen", "wollt", "wollen"],
    "möchten (would like)": ["möchte", "möchtest", "möchte", "möchten", "möchtet", "möchten"],
}
# (label shown in the question, index into the forms list above)
SUBJECTS = [
    ("Ich", 0), ("Du", 1), ("Er", 2), ("Sie (she)", 2), ("Es", 2), ("Wir", 3), ("Ihr", 4),
    ("Sie (they)", 5), ("Sie (formal 'you')", 5), ("Mein Bruder", 2), ("Meine Freundin", 2),
    ("Die Kinder", 5), ("Du und ich", 3), ("Anna und Tom", 5), ("Der Lehrer", 2), ("Meine Eltern", 5),
]

# =====================================================================
# DATA: NOUNS  (article, singular, plural)
# =====================================================================
NOUNS = [
    # der
    ("der", "Tisch", "Tische"), ("der", "Stuhl", "Stühle"), ("der", "Bleistift", "Bleistifte"),
    ("der", "Kuli", "Kulis"), ("der", "Rucksack", "Rucksäcke"), ("der", "Lehrer", "Lehrer"),
    ("der", "Schüler", "Schüler"), ("der", "Freund", "Freunde"), ("der", "Bruder", "Brüder"),
    ("der", "Vater", "Väter"), ("der", "Hund", "Hunde"), ("der", "Apfel", "Äpfel"),
    ("der", "Kuchen", "Kuchen"), ("der", "Saft", "Säfte"), ("der", "Computer", "Computer"),
    ("der", "Film", "Filme"), ("der", "Tag", "Tage"), ("der", "Mann", "Männer"),
    ("der", "Junge", "Jungen"), ("der", "Name", "Namen"),
    # die
    ("die", "Tür", "Türen"), ("die", "Lampe", "Lampen"), ("die", "Schule", "Schulen"),
    ("die", "Mutter", "Mütter"), ("die", "Schwester", "Schwestern"), ("die", "Freundin", "Freundinnen"),
    ("die", "Lehrerin", "Lehrerinnen"), ("die", "Katze", "Katzen"), ("die", "Tasche", "Taschen"),
    ("die", "Uhr", "Uhren"), ("die", "Stadt", "Städte"), ("die", "Frau", "Frauen"),
    ("die", "Familie", "Familien"), ("die", "Zeitung", "Zeitungen"), ("die", "Banane", "Bananen"),
    ("die", "Woche", "Wochen"), ("die", "Klasse", "Klassen"), ("die", "Hausaufgabe", "Hausaufgaben"),
    ("die", "Tomate", "Tomaten"),
    # das
    ("das", "Buch", "Bücher"), ("das", "Heft", "Hefte"), ("das", "Haus", "Häuser"),
    ("das", "Kind", "Kinder"), ("das", "Auto", "Autos"), ("das", "Fenster", "Fenster"),
    ("das", "Zimmer", "Zimmer"), ("das", "Mädchen", "Mädchen"), ("das", "Brot", "Brote"),
    ("das", "Ei", "Eier"), ("das", "Handy", "Handys"), ("das", "Land", "Länder"),
    ("das", "Jahr", "Jahre"), ("das", "Fahrrad", "Fahrräder"), ("das", "Geschenk", "Geschenke"),
    ("das", "Lied", "Lieder"), ("das", "Bild", "Bilder"), ("das", "Baby", "Babys"),
]
GENDER_LABEL = {"der": "M (der)", "die": "F (die)", "das": "N (das)"}
GENDER_OPTIONS = ["M (der)", "F (die)", "N (das)", "Plural"]

# =====================================================================
# DATA: VOCAB  ("German|English" per line)
# =====================================================================
VOCAB_RAW = {
    "👋 Greetings & basics": """Hallo|hello
Guten Morgen|good morning
Guten Tag|good day / hello
Guten Abend|good evening
Gute Nacht|good night
Tschüss|bye
Auf Wiedersehen|goodbye
Bis bald|see you soon
Danke|thank you
Bitte|please / you're welcome
Entschuldigung|excuse me / sorry
Wie geht's?|How are you?
Es geht mir gut|I'm doing well
Wie heißt du?|What's your name?
Woher kommst du?|Where are you from?
Wie alt bist du?|How old are you?""",
    "🔢 Numbers": """null|zero (0)
eins|one (1)
zwei|two (2)
drei|three (3)
vier|four (4)
fünf|five (5)
sechs|six (6)
sieben|seven (7)
acht|eight (8)
neun|nine (9)
zehn|ten (10)
elf|eleven (11)
zwölf|twelve (12)
dreizehn|thirteen (13)
vierzehn|fourteen (14)
fünfzehn|fifteen (15)
sechzehn|sixteen (16)
siebzehn|seventeen (17)
achtzehn|eighteen (18)
neunzehn|nineteen (19)
zwanzig|twenty (20)
dreißig|thirty (30)
vierzig|forty (40)
fünfzig|fifty (50)
hundert|one hundred (100)""",
    "📅 Days, months, time": """Montag|Monday
Dienstag|Tuesday
Mittwoch|Wednesday
Donnerstag|Thursday
Freitag|Friday
Samstag|Saturday
Sonntag|Sunday
das Wochenende|weekend
Januar|January
Februar|February
März|March
Mai|May
Juni|June
Juli|July
Oktober|October
Dezember|December
heute|today
morgen|tomorrow
gestern|yesterday
jetzt|now
die Uhr|clock / o'clock
Wie spät ist es?|What time is it?
halb|half (halb vier = 3:30)
Viertel nach|quarter past
Viertel vor|quarter to""",
    "🎨 Colors": """rot|red
blau|blue
grün|green
gelb|yellow
schwarz|black
weiß|white
braun|brown
grau|gray
lila|purple
rosa|pink""",
    "👨‍👩‍👧 Family": """die Mutter|mother
der Vater|father
die Eltern|parents
der Bruder|brother
die Schwester|sister
die Geschwister|siblings
die Großmutter|grandmother
der Großvater|grandfather
die Tante|aunt
der Onkel|uncle
der Sohn|son
die Tochter|daughter
das Kind|child
der Freund|friend (male)
die Freundin|friend (female) / girlfriend""",
    "🏫 School": """die Schule|school
der Lehrer|teacher (male)
die Lehrerin|teacher (female)
der Schüler|student (male)
das Klassenzimmer|classroom
das Fach|school subject
das Lieblingsfach|favorite subject
die Hausaufgabe|homework
das Heft|notebook
der Bleistift|pencil
der Kuli|pen
der Rucksack|backpack
das Buch|book
die Tafel|chalkboard
Mathe|math
Geschichte|history
Kunst|art
Sport|P.E. / sports
Erdkunde|geography""",
    "🍎 Food & drink": """das Brot|bread
der Käse|cheese
der Apfel|apple
die Banane|banana
das Ei|egg
das Fleisch|meat
der Fisch|fish
die Nudeln|noodles / pasta
der Kuchen|cake
das Wasser|water
der Saft|juice
die Milch|milk
der Kaffee|coffee
der Tee|tea
das Frühstück|breakfast
das Mittagessen|lunch
das Abendessen|dinner
Hunger haben|to be hungry
Durst haben|to be thirsty
lecker|delicious""",
    "🏃 Verbs & activities": """spielen|to play
lernen|to learn / study
machen|to do / make
gehen|to go
kommen|to come
wohnen|to live (reside)
heißen|to be called
sprechen|to speak
lesen|to read
schreiben|to write
hören|to hear / listen
sehen|to see
essen|to eat
trinken|to drink
schwimmen|to swim
tanzen|to dance
singen|to sing
kochen|to cook
fahren|to drive / ride
kaufen|to buy
arbeiten|to work
brauchen|to need""",
    "❓ Question words & small words": """wer|who
was|what
wo|where
woher|where from
wohin|where to
wann|when
warum|why
wie|how
wie viele|how many
welche|which
gern|gladly / like to
aber|but
und|and
oder|or
auch|also
sehr|very
nicht|not
kein|no / not a
oft|often
manchmal|sometimes
immer|always
nie|never""",
    "⛅ Weather": """das Wetter|weather
sonnig|sunny
Es regnet|It's raining
Es schneit|It's snowing
kalt|cold
warm|warm
heiß|hot
windig|windy""",
}
VOCAB = {t: [tuple(line.split("|", 1)) for line in raw.strip().splitlines()] for t, raw in VOCAB_RAW.items()}

# =====================================================================
# DATA: MATCHING (question, answer)
# =====================================================================
MATCH_PAIRS = [
    ("Wie heißt du?", "Ich heiße Max."),
    ("Wie alt bist du?", "Ich bin vierzehn."),
    ("Woher kommst du?", "Ich komme aus Deutschland."),
    ("Wo wohnst du?", "Ich wohne in Berlin."),
    ("Was machst du gern?", "Ich spiele gern Fußball."),
    ("Wie geht's?", "Gut, danke!"),
    ("Wann hast du Geburtstag?", "Im Mai."),
    ("Hast du Geschwister?", "Ja, ich habe eine Schwester."),
    ("Wie spät ist es?", "Es ist drei Uhr."),
    ("Was trinkst du?", "Ich trinke Wasser."),
    ("Was ist dein Lieblingsfach?", "Mein Lieblingsfach ist Kunst."),
    ("Wie ist das Wetter?", "Es ist sonnig."),
    ("Was kostet das?", "Das kostet fünf Euro."),
    ("Wer ist das?", "Das ist mein Bruder."),
    ("Was möchtest du essen?", "Ich möchte eine Pizza."),
    ("Sprichst du Englisch?", "Ja, ein bisschen."),
    ("Hast du ein Haustier?", "Ja, ich habe einen Hund."),
    ("Wie ist deine Telefonnummer?", "Meine Nummer ist null-eins-sieben-neun."),
]

# =====================================================================
# DATA: COMPREHENSION multiple choice (prompt, correct, [wrong x3], explanation)
# =====================================================================
COMP_MC = [
    ("You want to ask where someone is from. You say:", "Woher kommst du?",
     ["Wohin gehst du?", "Wo wohnst du?", "Wie heißt du?"], "**woher** = where from. wo = where, wohin = where to."),
    ("Which question asks 'How old are you?'", "Wie alt bist du?",
     ["Wie spät ist es?", "Wie geht's?", "Wann hast du Geburtstag?"], "alt = old."),
    ("Someone asks 'Wie geht's?' Best response:", "Gut, danke!",
     ["Ich heiße Tim.", "Ich bin vierzehn.", "Ich wohne in Köln."], "Wie geht's? = How are you?"),
    ("'Ich habe keine Geschwister' means:", "I have no siblings.",
     ["I have no friends.", "I have no pets.", "I have two sisters."], "Geschwister = siblings; keine = none/not any."),
    ("Which sentence has the correct word order?", "Ich spiele gern Fußball.",
     ["Ich gern spiele Fußball.", "Fußball ich spiele gern.", "Spiele ich gern Fußball ich."],
     "In a statement, the conjugated verb is always in position 2."),
    ("Heute ist Montag. Morgen ist ___.", "Dienstag", ["Sonntag", "Mittwoch", "Freitag"], "Montag → Dienstag."),
    ("Which means 'It is 3:30'?", "Es ist halb vier.",
     ["Es ist halb drei.", "Es ist Viertel vor vier.", "Es ist Viertel nach drei."],
     "'halb vier' = half TO four = 3:30. Germans count toward the next hour."),
    ("Which sentence is the FORMAL way to ask 'What is your name?'", "Wie heißen Sie?",
     ["Wie heißt du?", "Wie heißt er?", "Wie heißen wir?"], "Sie (capital S) = formal 'you'."),
    ("Complete: ___ wohnst du? — Ich wohne in Wien.", "Wo", ["Wer", "Wann", "Woher"], "wo = where (location)."),
    ("Complete: Ich habe ___ Geschwister. (I have no siblings)", "keine", ["kein", "nicht", "keinen"],
     "Plural noun → keine."),
    ("'Hast du Hunger?' means:", "Are you hungry?", ["Are you thirsty?", "Do you have a dog?", "Do you like food?"],
     "Hunger haben = to be hungry."),
    ("'Es regnet' means:", "It's raining.", ["It's snowing.", "It's sunny.", "It's windy."], "regnen = to rain."),
    ("Which of these is a weekend day?", "Samstag", ["Montag", "Freitag", "Mittwoch"], "Samstag & Sonntag."),
    ("'Wie viele Geschwister hast du?' asks about:", "the number of siblings",
     ["your age", "your favorite subject", "the time"], "wie viele = how many."),
    ("Which phrase says 'I like to dance'?", "Ich tanze gern.",
     ["Ich tanze nicht.", "Ich habe Tanz.", "Ich bin tanzen."], "verb + gern = like to do it."),
    ("Which question word asks for a reason ('why')?", "Warum", ["Wann", "Wer", "Welche"], "warum = why."),
    ("Which sentence is a yes/no question?", "Spielst du Gitarre?",
     ["Was spielst du?", "Wo spielst du?", "Wann spielst du?"], "Yes/no questions start with the verb."),
    ("What does 'Mein Lieblingsfach ist Kunst' tell you?", "My favorite subject is art.",
     ["I have art class today.", "I like my teacher.", "I am an artist."], "Lieblings- = favorite."),
]

# =====================================================================
# DATA: READING  (two students, true/false)
# =====================================================================
STORIES = [
    dict(
        title="Anna aus Hamburg",
        text=(
            "Hallo! Ich heiße Anna Schmidt und ich bin fünfzehn Jahre alt. Ich komme aus Hamburg, aber jetzt "
            "wohne ich in München. Ich habe einen Bruder und eine Schwester. Mein Bruder heißt Jonas und er ist "
            "zwölf. Meine Schwester heißt Lisa, sie ist achtzehn. Ich gehe in die neunte Klasse. Meine "
            "Lieblingsfächer sind Kunst und Englisch. Mathe finde ich langweilig. Nach der Schule spiele ich "
            "Fußball mit meinen Freundinnen. Am Wochenende esse ich gern Pizza und sehe Filme. Ich habe auch "
            "einen Hund. Er heißt Max."
        ),
        en=(
            "Hi! My name is Anna Schmidt and I am fifteen years old. I come from Hamburg, but now I live in "
            "Munich. I have a brother and a sister. My brother is called Jonas and he is twelve. My sister is "
            "called Lisa, she is eighteen. I am in ninth grade. My favorite subjects are art and English. I find "
            "math boring. After school I play soccer with my girlfriends. On the weekend I like to eat pizza and "
            "watch movies. I also have a dog. His name is Max."
        ),
        statements=[
            ("Anna ist fünfzehn Jahre alt.", True, "'ich bin fünfzehn Jahre alt' → she is 15."),
            ("Anna wohnt jetzt in Hamburg.", False, "She comes FROM Hamburg but NOW lives in München."),
            ("Anna hat zwei Geschwister.", True, "A brother (Jonas) and a sister (Lisa) = two siblings."),
            ("Jonas ist achtzehn Jahre alt.", False, "Jonas is twelve. Lisa is eighteen."),
            ("Annas Lieblingsfach ist Mathe.", False, "Her favorites are Kunst and Englisch; she finds Mathe boring."),
            ("Anna spielt nach der Schule Fußball.", True, "'Nach der Schule spiele ich Fußball.'"),
        ],
    ),
    dict(
        title="Mehmet aus Wien",
        text=(
            "Servus! Ich bin Mehmet Yilmaz. Ich bin sechzehn und ich wohne in Wien. Meine Familie kommt aus der "
            "Türkei, aber ich bin in Österreich geboren. Ich spreche Deutsch, Türkisch und ein bisschen Englisch. "
            "Ich habe keine Geschwister. Mein Vater ist Lehrer und meine Mutter ist Ärztin. In der Schule habe ich "
            "Biologie, Sport und Musik. Ich spiele Gitarre in einer Band. Wir üben jeden Freitag. Ich trinke gern "
            "Tee, aber ich trinke keinen Kaffee. Im Sommer fahre ich mit meiner Familie nach Istanbul."
        ),
        en=(
            "Hi (Austrian greeting)! I am Mehmet Yilmaz. I am sixteen and I live in Vienna. My family comes from "
            "Turkey, but I was born in Austria. I speak German, Turkish and a little English. I have no siblings. "
            "My father is a teacher and my mother is a doctor. At school I have biology, P.E. and music. I play "
            "guitar in a band. We practice every Friday. I like to drink tea, but I don't drink coffee. In the "
            "summer I travel with my family to Istanbul."
        ),
        statements=[
            ("Mehmet wohnt in Wien.", True, "'ich wohne in Wien.'"),
            ("Mehmet hat einen Bruder.", False, "'Ich habe keine Geschwister' = no siblings."),
            ("Mehmets Vater ist Arzt.", False, "His father is a Lehrer (teacher); his mother is Ärztin (doctor)."),
            ("Mehmet spielt Gitarre in einer Band.", True, "'Ich spiele Gitarre in einer Band.'"),
            ("Die Band übt jeden Montag.", False, "They practice every Friday (jeden Freitag)."),
            ("Im Sommer fährt Mehmet mit seiner Familie nach Istanbul.", True,
             "'Im Sommer fahre ich ... nach Istanbul.' (ich fahre → er fährt)"),
        ],
    ),
]

# =====================================================================
# DATA: LISTENING interviews (speaker, text, voice 0/1)
# =====================================================================
INTERVIEWS = [
    dict(
        title="Interview 1: Lukas",
        lines=[
            ("Reporterin", "Hallo Lukas! Wie alt bist du?", 0),
            ("Lukas", "Ich bin vierzehn Jahre alt.", 1),
            ("Reporterin", "Wo wohnst du?", 0),
            ("Lukas", "Ich wohne in Köln, mit meiner Mutter und meinem Hund.", 1),
            ("Reporterin", "Was machst du gern in deiner Freizeit?", 0),
            ("Lukas", "Ich spiele gern Basketball und ich höre Musik. Am Samstag gehe ich mit meinen Freunden ins Kino.", 1),
            ("Reporterin", "Was isst du gern?", 0),
            ("Lukas", "Ich esse gern Nudeln, aber ich esse kein Fleisch. Ich bin Vegetarier.", 1),
            ("Reporterin", "Und wann hast du Geburtstag?", 0),
            ("Lukas", "Mein Geburtstag ist am zwanzigsten März.", 1),
        ],
        en=(
            "Reporter: Hi Lukas! How old are you? — Lukas: I'm fourteen years old. — Where do you live? — I live "
            "in Cologne with my mother and my dog. — What do you like to do in your free time? — I like to play "
            "basketball and I listen to music. On Saturday I go to the movies with my friends. — What do you like "
            "to eat? — I like pasta, but I don't eat meat. I'm a vegetarian. — And when is your birthday? — My "
            "birthday is on March 20th."
        ),
        questions=[
            ("How old is Lukas?", "14", ["13", "15", "16"], "vierzehn = 14 (vier-zehn: 4+10)."),
            ("Where does Lukas live?", "Köln", ["Berlin", "Hamburg", "Wien"], "'Ich wohne in Köln.'"),
            ("Who does Lukas live with?", "His mother and his dog",
             ["His father and his cat", "His brother and his dog", "His grandparents"], "'mit meiner Mutter und meinem Hund'"),
            ("What does Lukas like to do in his free time?", "Play basketball and listen to music",
             ["Swim and read", "Play soccer and cook", "Dance and sing"], "'Basketball spielen' + 'Musik hören'"),
            ("What does he do on Saturday?", "Goes to the movies with friends",
             ["Plays basketball", "Does homework", "Visits his grandmother"], "'Am Samstag gehe ich ... ins Kino.'"),
            ("What does Lukas NOT eat?", "Meat", ["Pasta", "Cheese", "Bread"], "'kein Fleisch' – he is a vegetarian."),
            ("When is Lukas's birthday?", "March 20", ["March 2", "May 20", "June 12"], "'am zwanzigsten März'"),
        ],
    ),
    dict(
        title="Interview 2: Sophie",
        lines=[
            ("Reporter", "Guten Tag, Sophie! Welche Fächer hast du?", 0),
            ("Sophie", "Ich habe Mathe, Deutsch, Englisch und Sport. Mein Lieblingsfach ist Sport.", 1),
            ("Reporter", "Wie kommst du zur Schule?", 0),
            ("Sophie", "Ich fahre mit dem Fahrrad. Die Schule beginnt um acht Uhr.", 1),
            ("Reporter", "Was machst du nach der Schule?", 0),
            ("Sophie", "Ich mache Hausaufgaben, und dann treffe ich meine Freundin.", 1),
            ("Reporter", "Hast du Haustiere?", 0),
            ("Sophie", "Ja, ich habe zwei Katzen. Sie heißen Mimi und Luna.", 1),
        ],
        en=(
            "Reporter: Hello Sophie! Which subjects do you have? — Sophie: I have math, German, English and P.E. "
            "My favorite subject is P.E. — How do you get to school? — I ride my bike. School starts at eight "
            "o'clock. — What do you do after school? — I do homework and then I meet my friend. — Do you have "
            "pets? — Yes, I have two cats. They are called Mimi and Luna."
        ),
        questions=[
            ("What is Sophie's favorite subject?", "P.E. (Sport)", ["Math", "English", "German"], "'Mein Lieblingsfach ist Sport.'"),
            ("How does Sophie get to school?", "By bike", ["By bus", "On foot", "By car"], "'mit dem Fahrrad'"),
            ("What time does school start?", "8:00", ["7:00", "9:00", "10:00"], "'um acht Uhr'"),
            ("What does she do after school?", "Homework, then meets a friend",
             ["Plays soccer", "Goes shopping", "Watches TV"], "'Hausaufgaben' + 'treffe meine Freundin'"),
            ("What pets does Sophie have?", "Two cats", ["One dog", "Two dogs", "A cat and a dog"], "'zwei Katzen' – Mimi and Luna."),
        ],
    ),
]

# =====================================================================
# DATA: VIEWING scenes (text version of a short video, subtitled)
# =====================================================================
SCENES = [
    dict(
        title="Szene 1: Im Café",
        text=(
            "*🎬 A café. A waiter walks up to a table where a woman and a boy are sitting.*\n\n"
            "**Kellner:** Guten Tag! Was möchten Sie trinken?\n\n"
            "**Frau:** Ich möchte Tee, bitte.\n\n"
            "**Kellner:** Und du?\n\n"
            "**Junge:** Ich nehme Wasser und Apfelkuchen.\n\n"
            "**Kellner:** Gern. ... Das macht acht Euro fünfzig.\n\n"
            "**Junge:** Hier, bitte. Danke und tschüss!"
        ),
        en=(
            "Waiter: Hello! What would you like to drink? — Woman: I'd like tea, please. — Waiter: And you? — "
            "Boy: I'll have water and apple cake. — Waiter: Gladly. ... That's 8 euros 50. — Boy: Here you go. "
            "Thanks and bye!"
        ),
        questions=[
            ("Where does the scene take place?", "In a café", ["At school", "At a train station", "At home"], "Kellner + Tee + Kuchen = café."),
            ("What does the woman order?", "Tea", ["Coffee", "Water", "Juice"], "'Ich möchte Tee.'"),
            ("What does the boy order?", "Water and apple cake", ["Tea and bread", "Juice and cake", "Water and pizza"], "'Wasser und Apfelkuchen'"),
            ("How much do they pay?", "€8.50", ["€5.80", "€8.15", "€15.80"], "acht Euro fünfzig = 8.50"),
        ],
    ),
    dict(
        title="Szene 2: Die neue Schülerin",
        text=(
            "*🎬 A classroom. The teacher stands at the front with a girl.*\n\n"
            "**Lehrer:** Guten Morgen, Klasse! Das ist Emma. Sie ist neu.\n\n"
            "**Emma:** Hallo! Ich bin Emma. Ich bin dreizehn und ich komme aus Salzburg. Ich spreche Deutsch "
            "und Spanisch.\n\n"
            "**Lehrer:** Willkommen, Emma! Wir haben jetzt Mathe.\n\n"
            "**Schüler:** Du kannst neben mir sitzen. Ich heiße Ben."
        ),
        en=(
            "Teacher: Good morning, class! This is Emma. She is new. — Emma: Hi! I'm Emma. I'm thirteen and I'm "
            "from Salzburg. I speak German and Spanish. — Teacher: Welcome, Emma! We have math now. — Student: "
            "You can sit next to me. My name is Ben."
        ),
        questions=[
            ("Who is new in the class?", "Emma", ["Ben", "The teacher", "Lena"], "'Das ist Emma. Sie ist neu.'"),
            ("How old is Emma?", "13", ["12", "14", "30"], "dreizehn = 13"),
            ("Where is Emma from?", "Salzburg", ["Berlin", "Vienna", "Zürich"], "'Ich komme aus Salzburg.'"),
            ("Which languages does Emma speak?", "German and Spanish", ["German and English", "Spanish and French", "English and Turkish"], "'Deutsch und Spanisch'"),
            ("What class do they have now?", "Math", ["Art", "P.E.", "Music"], "'Wir haben jetzt Mathe.'"),
        ],
    ),
]

# =====================================================================
# QUESTION BUILDERS  (logic)
# =====================================================================
TF = ["Richtig (True)", "Falsch (False)"]


def story_ctx(s):
    return {"type": "story", "title": s["title"], "text": s["text"], "en": s["en"]}


def audio_ctx(iv):
    return {
        "type": "audio",
        "title": iv["title"],
        "lines": [{"text": t, "v": v} for _, t, v in iv["lines"]],
        "transcript": "\n\n".join(f"**{who}:** {t}" for who, t, _ in iv["lines"]),
        "en": iv["en"],
    }


def reading_pool(idx=None):
    out = []
    for i, s in enumerate(STORIES):
        if idx is not None and i != idx:
            continue
        ctx = story_ctx(s)
        for stmt, truth, why in s["statements"]:
            out.append(dict(section="Reading", prompt=f"Richtig oder falsch?  **{stmt}**", options=TF,
                            answer=TF[0] if truth else TF[1], explain=why, ctx=ctx, fixed=True))
    return out


def mc_pool(section, items, ctx):
    out = []
    for prompt, correct, wrong, why in items:
        opts = wrong + [correct]
        random.shuffle(opts)
        out.append(dict(section=section, prompt=prompt, options=opts, answer=correct, explain=why, ctx=ctx))
    return out


def listening_pool(idx=None):
    out = []
    for i, iv in enumerate(INTERVIEWS):
        if idx is not None and i != idx:
            continue
        out += mc_pool("Listening", iv["questions"], audio_ctx(iv))
    return out


def viewing_pool(idx=None):
    out = []
    for i, sc in enumerate(SCENES):
        if idx is not None and i != idx:
            continue
        out += mc_pool("Viewing", sc["questions"], story_ctx(sc))
    return out


def umlaut(w):
    m = {"a": "ä", "o": "ö", "u": "ü", "A": "Ä", "O": "Ö", "U": "Ü"}
    i = w.rfind("au")
    if i != -1:
        return w[:i] + "äu" + w[i + 2:]
    for j in range(len(w) - 1, -1, -1):
        if w[j] in m:
            return w[:j] + m[w[j]] + w[j + 1:]
    return w


def gender_hint(sg):
    s = sg.lower()
    for suf, art in [("ung", "die"), ("heit", "die"), ("keit", "die"), ("schaft", "die"), ("ion", "die"),
                     ("in", "die"), ("chen", "das"), ("lein", "das")]:
        if s.endswith(suf):
            return f" (Clue: nouns ending in **-{suf}** are almost always *{art}*.)"
    return ""


def gen_conjugation(n):
    qs, verbs = [], list(VERBS)
    for _ in range(n):
        v = random.choice(verbs)
        forms = VERBS[v]
        label, idx = random.choice(SUBJECTS)
        correct = forms[idx]
        pool = [f for f in dict.fromkeys(forms) if f != correct]
        random.shuffle(pool)
        opts = pool[:3]
        while len(opts) < 3:
            f = random.choice(VERBS[random.choice(verbs)])
            if f != correct and f not in opts:
                opts.append(f)
        opts.append(correct)
        random.shuffle(opts)
        table = f"ich {forms[0]} · du {forms[1]} · er/sie/es {forms[2]} · wir {forms[3]} · ihr {forms[4]} · sie/Sie {forms[5]}"
        qs.append(dict(section="Conjugation", prompt=f"**{label}** ___ ({v.split(' (')[0]})",
                       options=opts, answer=correct, explain=f"{v}:  {table}"))
    return qs


def gen_gender(n, include_formation=False):
    qs = []
    for _ in range(n):
        art, sg, pl = random.choice(NOUNS)
        r = random.random()
        if include_formation and r < 0.25:
            correct = pl
            cands = {sg + "e", sg + "en", sg + "n", sg + "s", sg + "er", umlaut(sg) + "e", umlaut(sg) + "er", umlaut(sg), sg}
            cands.discard(correct)
            opts = random.sample(sorted(cands), 3) + [correct]
            random.shuffle(opts)
            qs.append(dict(section="Gender/Plural", prompt=f"What is the plural of **{art} {sg}**?", options=opts,
                           answer=correct, explain=f"{art} {sg} → die {pl}"))
        elif pl != sg and r < 0.65:
            qs.append(dict(section="Gender/Plural", prompt=f"Identify the noun: **{pl}**", options=GENDER_OPTIONS,
                           answer="Plural", explain=f"**{pl}** is the plural of {art} {sg}. Every plural uses *die*.",
                           fixed=True))
        else:
            qs.append(dict(section="Gender/Plural", prompt=f"Identify the noun: **{sg}**", options=GENDER_OPTIONS,
                           answer=GENDER_LABEL[art],
                           explain=f"**{art} {sg}** (plural: die {pl}).{gender_hint(sg)}", fixed=True))
    return qs


def gen_vocab_mc(n):
    qs = []
    themes = list(VOCAB)
    for _ in range(n):
        theme = random.choice(themes)
        de, en = random.choice(VOCAB[theme])
        to_en = random.random() < 0.6
        if to_en:
            pool = [e for _, e in VOCAB[theme] if e != en]
            if len(pool) < 3:
                pool = [e for t in VOCAB.values() for _, e in t if e != en]
            opts = random.sample(pool, 3) + [en]
            prompt, ans = f"What does **{de}** mean?", en
        else:
            pool = [d for d, _ in VOCAB[theme] if d != de]
            if len(pool) < 3:
                pool = [d for t in VOCAB.values() for d, _ in t if d != de]
            opts = random.sample(pool, 3) + [de]
            prompt, ans = f"How do you say **{en}** in German?", de
        random.shuffle(opts)
        qs.append(dict(section="Comprehension", prompt=prompt, options=opts, answer=ans, explain=f"**{de}** = {en}"))
    return qs


def gen_matching_mc(n):
    qs = []
    for qq, aa in random.sample(MATCH_PAIRS, n):
        others = [a for _, a in MATCH_PAIRS if a != aa]
        opts = random.sample(others, 3) + [aa]
        random.shuffle(opts)
        qs.append(dict(section="Comprehension", prompt=f"Which answer matches the question **{qq}**",
                       options=opts, answer=aa, explain=f"{qq}  →  {aa}"))
    return qs


def gen_comp_mc(n):
    stat = mc_pool("Comprehension", random.sample(COMP_MC, min(len(COMP_MC), (n + 1) // 2)), None)
    qs = stat[: (n + 1) // 2] + gen_vocab_mc(n - len(stat[: (n + 1) // 2]))
    random.shuffle(qs)
    return qs[:n]


def build_exam():
    qs = []
    vp = viewing_pool()
    qs += [vp[i] for i in sorted(random.sample(range(len(vp)), EXAM_BLUEPRINT["Viewing"]))]
    lp = listening_pool()
    qs += [lp[i] for i in sorted(random.sample(range(len(lp)), EXAM_BLUEPRINT["Listening"]))]
    rp = reading_pool()
    qs += [rp[i] for i in sorted(random.sample(range(len(rp)), min(len(rp), EXAM_BLUEPRINT["Reading"])))]
    half = EXAM_BLUEPRINT["Comprehension"] // 2
    qs += gen_matching_mc(half) + gen_comp_mc(EXAM_BLUEPRINT["Comprehension"] - half)
    qs += gen_conjugation(EXAM_BLUEPRINT["Conjugation"])
    qs += gen_gender(EXAM_BLUEPRINT["Gender/Plural"])
    return copy.deepcopy(qs)


# =====================================================================
# PROGRESS / GAMIFICATION
# =====================================================================
DEFAULT_PROG = {"xp": 0, "stats": {}, "badges": [], "best_combo": 0, "exams": [], "missed": [], "days": [],
                "perfect_round": False, "races": 0, "race_wins": 0}
LEVEL_TITLES = ["Anfänger", "Lehrling", "Wortschmied", "Sprachprofi", "Grammatik-Ninja", "Deutsch-Meister",
                "Sprachgenie", "Legende"]
XP_PER_LEVEL = 150


def db_exec(sql, params=(), fetch=None):
    con = sqlite3.connect(DB_PATH, timeout=15)
    try:
        con.row_factory = sqlite3.Row
        cur = con.execute(sql, params)
        out = cur.fetchall() if fetch == "all" else cur.fetchone() if fetch == "one" else None
        con.commit()
        return out
    finally:
        con.close()


@st.cache_resource
def init_db():
    con = sqlite3.connect(DB_PATH, timeout=15)
    try:
        try:
            con.execute("PRAGMA journal_mode=WAL")
        except Exception:
            pass
        con.executescript("""
        CREATE TABLE IF NOT EXISTS progress(name TEXT PRIMARY KEY COLLATE NOCASE, data TEXT);
        CREATE TABLE IF NOT EXISTS players(name TEXT PRIMARY KEY COLLATE NOCASE, xp INTEGER, correct INTEGER,
            total INTEGER, best_exam INTEGER, best_combo INTEGER, race_wins INTEGER, updated REAL);
        CREATE TABLE IF NOT EXISTS rooms(code TEXT PRIMARY KEY, host TEXT, title TEXT, qs TEXT, status TEXT, created REAL);
        CREATE TABLE IF NOT EXISTS room_players(code TEXT, name TEXT COLLATE NOCASE, score INTEGER DEFAULT 0,
            progress INTEGER DEFAULT 0, correct INTEGER DEFAULT 0, finished_at REAL, PRIMARY KEY(code, name));
        """)
        old = time.time() - 6 * 3600
        con.execute("DELETE FROM room_players WHERE code IN (SELECT code FROM rooms WHERE created < ?)", (old,))
        con.execute("DELETE FROM rooms WHERE created < ?", (old,))
        con.commit()
    finally:
        con.close()
    return True


def clean_name(s):
    return re.sub(r"[^\w \-.]", "", s or "").strip()[:16]


def load_progress(name):
    try:
        row = db_exec("SELECT data FROM progress WHERE name=?", (name,), "one")
        if row:
            d = json.loads(row["data"])
            for k, v in DEFAULT_PROG.items():
                d.setdefault(k, copy.deepcopy(v))
            return d
    except Exception:
        pass
    return copy.deepcopy(DEFAULT_PROG)


def save_progress():
    ss = st.session_state
    try:
        p, name = ss.prog, ss.name
        db_exec("INSERT INTO progress(name, data) VALUES(?,?) ON CONFLICT(name) DO UPDATE SET data=excluded.data",
                (name, json.dumps(p, ensure_ascii=False)))
        correct = sum(v["correct"] for v in p["stats"].values())
        total = sum(v["total"] for v in p["stats"].values())
        best_exam = max((e["score"] for e in p["exams"]), default=0)
        db_exec(
            "INSERT INTO players(name, xp, correct, total, best_exam, best_combo, race_wins, updated) "
            "VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(name) DO UPDATE SET xp=excluded.xp, correct=excluded.correct, "
            "total=excluded.total, best_exam=excluded.best_exam, best_combo=excluded.best_combo, "
            "race_wins=excluded.race_wins, updated=excluded.updated",
            (name, p["xp"], correct, total, best_exam, p["best_combo"], p["race_wins"], time.time()))
    except Exception:
        pass


def sc(p, sec):
    return p["stats"].get(sec, {}).get("correct", 0)


BADGES = [
    ("first", "🎯 Erster Treffer", "Get your first answer right", lambda p: sum(s["correct"] for s in p["stats"].values()) >= 1),
    ("c5", "🔥 Feuer!", "5 correct in a row", lambda p: p["best_combo"] >= 5),
    ("c10", "⚡ Blitz", "10 correct in a row", lambda p: p["best_combo"] >= 10),
    ("c20", "🌋 Unaufhaltsam", "20 correct in a row", lambda p: p["best_combo"] >= 20),
    ("conj", "🧠 Konjugations-König", "30 correct conjugations", lambda p: sc(p, "Conjugation") >= 30),
    ("gen", "🏷️ Artikel-Ass", "30 correct gender/plural", lambda p: sc(p, "Gender/Plural") >= 30),
    ("read", "📖 Leseratte", "12 correct reading answers", lambda p: sc(p, "Reading") >= 12),
    ("listen", "🎧 Ohrenspitzer", "12 correct listening answers", lambda p: sc(p, "Listening") >= 12),
    ("view", "🎬 Adleraugen", "8 correct viewing answers", lambda p: sc(p, "Viewing") >= 8),
    ("comp", "🧩 Verstehensprofi", "25 correct comprehension answers", lambda p: sc(p, "Comprehension") >= 25),
    ("perfect", "💯 Perfekte Runde", "Perfect score in a round of 5+", lambda p: p.get("perfect_round", False)),
    ("pass", "✅ Bestanden", "70%+ on a mock exam", lambda p: any(e["score"] >= 0.7 * EXAM_TOTAL for e in p["exams"])),
    ("race1", "🏁 Rennfahrer", "Finish a multiplayer race", lambda p: p.get("races", 0) >= 1),
    ("race3", "🤝 Teamgeist", "Finish 3 multiplayer races", lambda p: p.get("races", 0) >= 3),
    ("racewin", "🥇 Rennsieger", "Win a race against another player", lambda p: p.get("race_wins", 0) >= 1),
    ("boss", "👑 Prüfungsboss", "90%+ on a mock exam", lambda p: any(e["score"] >= 0.9 * EXAM_TOTAL for e in p["exams"])),
]


def check_badges():
    p = st.session_state.prog
    for bid, name, _, test in BADGES:
        if bid not in p["badges"] and test(p):
            p["badges"].append(bid)
            st.toast(f"New badge: {name}", icon="🏅")


def level_info():
    xp = st.session_state.prog["xp"]
    lvl = xp // XP_PER_LEVEL
    title = LEVEL_TITLES[min(lvl, len(LEVEL_TITLES) - 1)]
    return lvl + 1, title, (xp % XP_PER_LEVEL) / XP_PER_LEVEL


def streak_days():
    days = set(st.session_state.prog["days"])
    d, n = dt.date.today(), 0
    while d.isoformat() in days:
        n += 1
        d -= dt.timedelta(days=1)
    return n


def record(q, correct, gamify=True):
    ss = st.session_state
    p = ss.prog
    s = p["stats"].setdefault(q["section"], {"correct": 0, "total": 0})
    s["total"] += 1
    key = q["section"] + "::" + q["prompt"]
    if correct:
        s["correct"] += 1
        p["missed"] = [m for m in p["missed"] if m["key"] != key]
    elif not any(m["key"] == key for m in p["missed"]):
        mq = copy.deepcopy(q)
        mq["key"] = key
        p["missed"].append(mq)
        p["missed"] = p["missed"][-80:]
    gain = 0
    if gamify:
        if correct:
            ss.combo += 1
            p["best_combo"] = max(p["best_combo"], ss.combo)
            gain = 10 + min(ss.combo, 10)
            p["xp"] += gain
        else:
            ss.combo = 0
    check_badges()
    save_progress()
    return gain


# =====================================================================
# AUDIO (browser text-to-speech, no install needed)
# =====================================================================
def audio_player(lines, height=95):
    payload = json.dumps(lines, ensure_ascii=False).replace("</", "<\\/")
    html = f"""
    <div style="font-family:sans-serif">
      <button onclick="play(1.0)" style="padding:6px 12px;border-radius:8px;border:1px solid #888;cursor:pointer">▶ Play</button>
      <button onclick="play(0.7)" style="padding:6px 12px;border-radius:8px;border:1px solid #888;cursor:pointer">🐢 Slow</button>
      <button onclick="stopIt()" style="padding:6px 12px;border-radius:8px;border:1px solid #888;cursor:pointer">⏹ Stop</button>
      <div id="msg" style="font-size:12px;color:#888;margin-top:6px"></div>
    </div>
    <script>
      const lines = {payload};
      const synth = window.speechSynthesis;
      function play(rate) {{
        const msg = document.getElementById('msg');
        if (!synth) {{ msg.innerText = 'Speech is not supported in this browser (try Chrome, Edge or Safari).'; return; }}
        synth.cancel();
        const voices = synth.getVoices().filter(v => v.lang && v.lang.toLowerCase().startsWith('de'));
        msg.innerText = voices.length ? '' : 'No German voice found on this device - using the default voice.';
        lines.forEach(l => {{
          const u = new SpeechSynthesisUtterance(l.text);
          u.lang = 'de-DE'; u.rate = rate; u.pitch = (l.v === 0) ? 0.9 : 1.3;
          if (voices.length) {{ u.voice = voices[l.v % voices.length]; }}
          synth.speak(u);
        }});
      }}
      function stopIt() {{ if (synth) synth.cancel(); }}
    </script>
    """
    if hasattr(st, "iframe"):  # newer Streamlit
        st.iframe(html, height=height)
    else:  # older Streamlit
        components.html(html, height=height)


def render_ctx(ctx):
    if not ctx:
        return
    if ctx["type"] == "story":
        with st.container(border=True):
            st.markdown(f"#### {ctx['title']}")
            st.markdown(ctx["text"])
        with st.expander("🇬🇧 English translation (try without it first!)"):
            st.markdown(ctx["en"])
    elif ctx["type"] == "audio":
        st.markdown(f"#### 🎧 {ctx['title']}")
        st.caption("Read the question first, then play. Play it 2-3 times — on the real test you'll hear it more than once.")
        audio_player(ctx["lines"])


# =====================================================================
# ROUND ENGINE
# =====================================================================
def start_round(title, make_qs, page, mode="practice", shuffle_opts=False):
    qs = copy.deepcopy(make_qs())
    if shuffle_opts:
        for q in qs:
            if not q.get("fixed"):
                random.shuffle(q["options"])
    st.session_state.round = dict(
        id=random.randint(0, 10**9), title=title, qs=qs, i=0, correct=0, checked=False, last=None, done=False,
        mode=mode, page=page, log=[], wrong=[], again=lambda: start_round(title, make_qs, page, mode, shuffle_opts),
    )
    st.session_state.combo = 0


def round_here(page):
    r = st.session_state.get("round")
    return bool(r) and r["page"] == page


def advance(r):
    r["i"] += 1
    r["checked"] = False
    if r["i"] >= len(r["qs"]):
        finish_round(r)
    st.rerun()


def finish_round(r):
    p = st.session_state.prog
    r["done"] = True
    if r["mode"] == "practice":
        n = len(r["qs"])
        if n >= 5 and r["correct"] == n:
            p["perfect_round"] = True
            p["xp"] += 25
            r["bonus"] = 25
    else:
        sec = {s: [0, 0] for s in SECTIONS}
        for s, ok in r["log"]:
            sec[s][1] += 1
            sec[s][0] += int(ok)
        r["sections"] = sec
        r["score"] = sum(v[0] for v in sec.values())
        p["exams"].append({"date": dt.date.today().isoformat(), "score": r["score"], "total": len(r["qs"])})
        p["xp"] += r["score"] * 5
    check_badges()
    save_progress()


def render_round():
    ss = st.session_state
    r = ss.round
    if r["done"]:
        render_results(r)
        return
    qs, i = r["qs"], r["i"]
    q = qs[i]
    exam = r["mode"] == "exam"
    st.progress(i / len(qs), text=f"{r['title']}  ·  {i + 1}/{len(qs)}" + (f"  ·  {q['section']}" if exam else ""))
    render_ctx(q.get("ctx"))
    st.markdown(f"### {q['prompt']}")
    if not exam and ss.combo >= 2:
        st.caption(f"🔥 Combo x{ss.combo}")
    choice = st.radio("Choose one:", q["options"], index=None, key=f"ans_{r['id']}_{i}", disabled=r["checked"])

    if exam:
        label = "Submit & next ➜" if i < len(qs) - 1 else "Submit & finish 🏁"
        if st.button(label, disabled=choice is None, type="primary"):
            ok = choice == q["answer"]
            record(q, ok, gamify=False)
            r["log"].append((q["section"], ok))
            r["correct"] += int(ok)
            advance(r)
    else:
        if not r["checked"]:
            if st.button("Check ✔", disabled=choice is None, type="primary"):
                ok = choice == q["answer"]
                gain = record(q, ok)
                r["checked"], r["last"] = True, (ok, gain)
                r["correct"] += int(ok)
                r["log"].append((q["section"], ok))
                if not ok:
                    r["wrong"].append(q)
                st.rerun()
        else:
            ok, gain = r["last"]
            if ok:
                st.success(f"Richtig! ✅  +{gain} XP")
            else:
                st.error(f"Not quite ❌  Correct answer: **{q['answer']}**")
            st.info(q["explain"])
            if st.button("Next ➜" if i < len(qs) - 1 else "Finish 🏁", type="primary"):
                advance(r)
    if st.button("✖ Quit this round"):
        ss.round = None
        st.rerun()


def grade_letter(pct):
    return "A" if pct >= 90 else "B" if pct >= 80 else "C" if pct >= 70 else "D" if pct >= 60 else "F"


def render_results(r):
    ss = st.session_state
    n, c = len(r["qs"]), r["correct"]
    if r["mode"] == "exam":
        pct = 100 * r["score"] / EXAM_TOTAL
        st.header("👹 Final Boss — Result")
        c1, c2, c3 = st.columns(3)
        c1.metric("Score", f"{r['score']}/{EXAM_TOTAL}")
        c2.metric("Percent", f"{pct:.0f}%")
        c3.metric("Grade", grade_letter(pct))
        st.table([{"Section": s, "Score": f"{v[0]}/{v[1]}"} for s, v in r["sections"].items()])
        per_pt = 100 * PRUEFUNG_WEIGHT / EXAM_TOTAL
        st.markdown(
            f"**What it means for your grade:** each point on the real test is worth about **{per_pt:.2f}%** of your "
            f"overall course grade (60 pts, Prüfung = {int(PRUEFUNG_WEIGHT * 100)}%). If this were your only Prüfung "
            f"score, it would add **{pct * PRUEFUNG_WEIGHT:.1f} of 25** possible points to your course grade."
        )
        weak = min(r["sections"], key=lambda s: r["sections"][s][0] / max(r["sections"][s][1], 1))
        st.warning(f"Weakest section this run: **{weak}**. Drill it first.")
        if pct >= 90:
            st.balloons()
        st.caption(f"+{r['score'] * 5} XP earned")
    else:
        st.header("Runde geschafft! 🎉")
        c1, c2 = st.columns(2)
        c1.metric("Score", f"{c}/{n}")
        c2.metric("Accuracy", f"{100 * c / n:.0f}%")
        if r.get("bonus"):
            st.success(f"💯 Perfect round bonus: +{r['bonus']} XP")
            st.balloons()
    if r["wrong"]:
        st.subheader("Review what you missed")
        for q in r["wrong"]:
            with st.expander(q["prompt"].replace("**", "")):
                st.markdown(f"Correct answer: **{q['answer']}**")
                st.info(q["explain"])
    elif r["mode"] == "exam":
        st.caption("Missed questions are saved to the 🔁 Review Mistakes page.")
    seen = set()
    for q in r["qs"]:
        ctx = q.get("ctx")
        if ctx and ctx["type"] == "audio" and ctx["title"] not in seen:
            seen.add(ctx["title"])
            with st.expander(f"📜 Transcript: {ctx['title']}"):
                st.markdown(ctx["transcript"])
                st.caption("English: " + ctx["en"])
    b1, b2 = st.columns(2)
    if b1.button("🔁 Another round", type="primary"):
        r["again"]()
        st.rerun()
    if b2.button("⬅ Done"):
        ss.round = None
        st.rerun()


def go(page):
    st.session_state.page = page


# =====================================================================
# PAGES
# =====================================================================
P_HOME = "🏠 Home"
P_LEARN = "📚 Learn"
P_FLASH = "🃏 Flashcards"
P_VIEW = "🎬 Viewing"
P_LISTEN = "🎧 Listening"
P_READ = "📖 Reading"
P_COMP = "🧩 Comprehension"
P_CONJ = "✍️ Conjugation"
P_GEN = "🏷️ Gender & Plural"
P_REVIEW = "🔁 Review Mistakes"
P_BOSS = "👹 Final Boss (Mock Exam)"
P_PROG = "🏆 Progress"
P_MULTI = "🏁 Multiplayer"
PAGE_ORDER = [P_HOME, P_LEARN, P_FLASH, P_VIEW, P_LISTEN, P_READ, P_COMP, P_CONJ, P_GEN, P_REVIEW, P_BOSS, P_MULTI, P_PROG]


def page_home():
    if round_here(P_HOME):
        render_round()
        return
    st.title("🇩🇪 Deutsch 1 Final Trainer")
    days = (FINAL_DATE - dt.date.today()).days
    if days > 0:
        st.subheader(f"⏳ {days} day{'s' if days != 1 else ''} until the final (Wed, Dec 16)")
    elif days == 0:
        st.subheader("🔥 The final is TODAY. Do one warm-up round, then go crush it.")
    st.markdown(
        f"**The test:** {EXAM_TOTAL} points · Viewing · Listening · Reading (T/F) · Comprehension (matching + MC) · "
        "Conjugation · Gender/Plural. It's worth **25% of your grade** (Prüfung category), so every point ≈ 0.42% of your course grade."
    )
    p = st.session_state.prog
    done = {s: p["stats"].get(s, {"correct": 0, "total": 0}) for s in SECTIONS}
    tried = {s: v for s, v in done.items() if v["total"] >= 5}
    if tried:
        weakest = min(tried, key=lambda s: tried[s]["correct"] / tried[s]["total"])
        st.info(f"🎯 Your weakest section so far: **{weakest}** "
                f"({100 * tried[weakest]['correct'] // tried[weakest]['total']}% accuracy). Hit it first.")
    else:
        st.info("🎯 Start with the **Final Boss** once, cold. It shows you exactly where your points are leaking.")
    c1, c2 = st.columns(2)
    if c1.button("⚡ Quick mixed round (10 Qs)", type="primary", use_container_width=True):
        start_round("Quick mix", lambda: gen_conjugation(3) + gen_gender(3) + gen_comp_mc(4), P_HOME, shuffle_opts=False)
        st.rerun()
    c2.button("👹 Take the mock exam", use_container_width=True, on_click=go, args=(P_BOSS,))
    st.button("🏁 Race your classmates (multiplayer)", use_container_width=True, on_click=go, args=(P_MULTI,))
    st.markdown("### 🗓️ Suggested plan")
    if days >= 3:
        st.markdown(
            """
**Today** · Final Boss once (find weak spots) → read the *Learn* tab for your 2 weakest sections → drill them (3-4 rounds each).

**Next day** · Drill weakest again · Listening + Viewing rounds · *Review Mistakes* · Final Boss #2.

**Day before** · *Review Mistakes* until empty · Final Boss #3 (aim 50+/60) · flashcards 15 min · **sleep**.

**Test day** · One 10-minute quick round. Don't cram new stuff.
            """)
    elif days >= 1:
        st.markdown(
            """
**Tonight (final is tomorrow)**
1. Final Boss once, now. Note your two weakest sections.
2. Drill those two (3 rounds each) + *Review Mistakes* until it's short.
3. A 🏁 race with classmates is great for locking in the fast stuff (conjugation, gender/plural, vocab).
4. Final Boss #2 for confidence, flashcards for 10-15 min, then **stop and sleep**.

**Tomorrow morning:** one 10-minute quick round. No new material.
            """)
    else:
        st.markdown("One 10-minute quick round, a glance at the *Learn* tab cheat sheets, then go. You've got this.")
    st.markdown("*Biggest point pools: Reading + Comprehension (24 pts) and Conjugation + Gender/Plural (20 pts). "
                "Those are also the most drillable, so lock them in first.*")
    st.caption("This app can't contain your teacher's actual video/audio. Practice scenes here use the same skills. "
               "Re-watch/re-listen to your class materials too, and add your class vocab in the DATA sections of app.py.")


def page_learn():
    st.title("📚 Learn")
    t1, t2, t3, t4, t5 = st.tabs(["Verbs", "Nouns", "Questions & word order", "Numbers · time · dates", "Test strategy"])
    with t1:
        st.markdown(
            """
### Present tense: take the stem, add the ending
Stem = infinitive minus **-en** (*spielen → spiel-*).

| Person | Ending | spielen | wohnen |
|---|---|---|---|
| ich | **-e** | spiele | wohne |
| du | **-st** | spielst | wohnst |
| er / sie / es | **-t** | spielt | wohnt |
| wir | **-en** | spielen | wohnen |
| ihr | **-t** | spielt | wohnt |
| sie (they) / Sie (formal) | **-en** | spielen | wohnen |

**Spelling tweaks**
- Stem ends in **-t / -d**: add an extra **e** (*arbeiten → du arbeit**e**st, er arbeit**e**t, ihr arbeit**e**t*).
- Stem ends in **-s, -ß, -z, -x**: du-form takes just **-t** (*heißen → du heißt, tanzen → du tanzt*).

### Stem-changing verbs (only **du** and **er/sie/es** change!)
| Pattern | Verb | du | er/sie/es |
|---|---|---|---|
| e → i | sprechen | sprichst | spricht |
| e → i | essen | isst | isst |
| e → i | geben | gibst | gibt |
| e → i | nehmen | nimmst | nimmt |
| e → ie | lesen | liest | liest |
| e → ie | sehen | siehst | sieht |
| a → ä | fahren | fährst | fährt |
| a → ä | schlafen | schläfst | schläft |
| au → äu | laufen | läufst | läuft |

*ich, wir, ihr, sie/Sie are always regular.*

### The irregular big three (memorize cold)
| | sein | haben | werden |
|---|---|---|---|
| ich | bin | habe | werde |
| du | bist | hast | wirst |
| er/sie/es | ist | hat | wird |
| wir | sind | haben | werden |
| ihr | seid | habt | werdet |
| sie/Sie | sind | haben | werden |

### Modal verbs: ich and er/sie/es are the SAME, no ending
| | können | müssen | wollen | möchten |
|---|---|---|---|---|
| ich | kann | muss | will | möchte |
| du | kannst | musst | willst | möchtest |
| er/sie/es | kann | muss | will | möchte |
| wir | können | müssen | wollen | möchten |
| ihr | könnt | müsst | wollt | möchtet |
| sie/Sie | können | müssen | wollen | möchten |

The second verb goes to the **end** in the infinitive: *Ich kann gut **schwimmen**.*

**wissen:** weiß, weißt, weiß, wissen, wisst, wissen.

**Which "you"?** du = one friend/family · ihr = several friends · Sie = formal (always capital S).
            """
        )
    with t2:
        st.markdown(
            """
### Three genders → ONE plural
| | Singular | Plural |
|---|---|---|
| M | **der** Tisch | **die** Tische |
| F | **die** Lampe | **die** Lampen |
| N | **das** Buch | **die** Bücher |

**Plural = always *die*.** On the test, if you see no article, decide: is it M, F, N, or Plural?

### Gender clues
- **die (F):** -ung, -heit, -keit, -schaft, -ion, -in (*die Lehrerin*), most nouns ending in **-e** (*die Schule*, *die Katze*)
- **das (N):** -chen, -lein (*das Mädchen*), most baby animals, many nouns ending in -um, -ment
- **der (M):** days, months, seasons (*der Montag, der Mai, der Winter*), male people (*der Vater*), many ending in -er (*der Computer*)
- Exceptions to memorize: *der Junge, der Name* (end in -e but masculine), *die Mutter*, *der Rucksack*.

### Ways to make a plural (learn the plural WITH each noun!)
| Pattern | Examples |
|---|---|
| **-e** | der Tag → Tage · das Heft → Hefte · das Brot → Brote |
| **¨-e** (umlaut + e) | der Stuhl → Stühle · die Stadt → Städte · der Saft → Säfte |
| **-er / ¨-er** | das Kind → Kinder · das Buch → Bücher · das Haus → Häuser · das Land → Länder |
| **-n / -en** (most feminine nouns!) | die Lampe → Lampen · die Tür → Türen · die Frau → Frauen |
| **-nen** (-in words) | die Lehrerin → Lehrerinnen |
| **-s** (foreign words) | das Auto → Autos · das Handy → Handys · der Kuli → Kulis |
| **no change** (-er, -el, -en, -chen) | der Lehrer · das Fenster · der Kuchen · das Mädchen |
| **¨ only** | der Bruder → Brüder · die Mutter → Mütter · der Apfel → Äpfel |

**Shortcuts:** feminine nouns almost always take **-n/-en**. Words ending in **-er/-el/-en/-chen** often don't change. Foreign words take **-s**.

### Articles
| | M | F | N | Plural |
|---|---|---|---|---|
| the | der | die | das | die |
| a | ein | eine | ein | — |
| no / not a | kein | keine | kein | keine |
| my | mein | meine | mein | meine |

*Heads up:* after *haben / möchten / brauchen* you'll see masculine **ein → einen** (*Ich habe einen Bruder*). You mainly need to recognize it.
            """
        )
    with t3:
        st.markdown(
            """
### Question words
| wer | who | wann | when |
|---|---|---|---|
| was | what | warum | why |
| wo | where (location) | wie | how |
| woher | where from | wie viele | how many |
| wohin | where to | welche | which |

### Word order
- **Statements: verb in position 2.** *Ich spiele gern Fußball.* / *Heute spiele ich Fußball.* (If something else goes first, the subject moves AFTER the verb.)
- **W-questions: question word, then verb.** *Wo wohnst du?*  *Was machst du gern?*
- **Yes/no questions: verb FIRST.** *Spielst du Gitarre?*  *Hast du Geschwister?*

### Handy answers
- Wie heißt du? → Ich heiße ...
- Wie alt bist du? → Ich bin ... (Jahre alt).
- Woher kommst du? → Ich komme aus ...
- Wo wohnst du? → Ich wohne in ...
- Wie geht's? → Gut, danke! / Es geht. / Nicht so gut.
- *gern* = like doing it: *Ich tanze gern.*  ·  *nicht gern* = don't like.

### Negation
- **kein-/keine** negates a noun: *Ich habe keine Geschwister.*  *Ich habe kein Handy.*
- **nicht** negates verbs/adjectives: *Ich spiele nicht.*  *Das ist nicht gut.*
            """
        )
    with t4:
        st.markdown(
            """
### Numbers
0 null · 1 eins · 2 zwei · 3 drei · 4 vier · 5 fünf · 6 sechs · 7 sieben · 8 acht · 9 neun · 10 zehn
11 elf · 12 zwölf · 13 dreizehn · 14 vierzehn · 15 fünfzehn · 16 **sech**zehn · 17 **sieb**zehn · 18 achtzehn · 19 neunzehn · 20 zwanzig
30 **dreißig** · 40 vierzig · 50 fünfzig · 60 **sech**zig · 70 **sieb**zig · 80 achtzig · 90 neunzig · 100 hundert

**21+ is backwards:** 21 = *ein**und**zwanzig* (one-and-twenty), 34 = *vierunddreißig*.

### Days (all **der**) and months
Montag, Dienstag, Mittwoch, Donnerstag, Freitag, Samstag, Sonntag
Januar, Februar, **März**, April, Mai, Juni, Juli, August, September, Oktober, November, Dezember

*am Montag* = on Monday · *im Mai* = in May · *Mein Geburtstag ist am zwanzigsten März.* (dates: -ten up to 19th, -sten from 20th)

### Telling time
- 3:00 → *Es ist drei Uhr.*
- 3:15 → *Viertel nach drei*
- 3:30 → ***halb vier*** (half TO four! Germans count toward the next hour)
- 3:45 → *Viertel vor vier*
- *Um wie viel Uhr?* = At what time?  ·  *um acht Uhr* = at 8:00
            """
        )
    with t5:
        st.markdown(
            """
### Viewing (video + MC)
1. **Read the questions first.** Know what to listen/watch for before it plays.
2. Jot quick notes: **who, where, numbers, food/items, times.**
3. Pictures matter. Setting, gestures, and objects can answer questions the words don't.
4. Don't freeze on unknown words. Catch cognates and numbers.

### Listening (interview + MC)
1. Skim every question and its options during the pause. Underline question words (*Wie alt? Wo? Wann?*).
2. Numbers and names are the usual traps (*dreizehn vs. dreißig*, *Montag vs. Mittwoch*).
3. The first pass: get the gist. Second pass: confirm details.
4. Watch for **kein / nicht**: "he does NOT eat meat" is a classic.

### Reading (2 students, T/F)
1. Read the statement, then find the matching sentence. Never answer from memory.
2. False statements change **one detail**: a number, a city, a person, a day. Hunt for it.
3. Mind the pronouns: *er* (he), *sie* (she/they), *mein Bruder*, *meine Schwester*.

### Comprehension (matching + MC)
1. Match the **question word** to the answer type (*Wie alt* → number · *Woher* → "aus" · *Wann* → time/date).
2. Do the ones you're sure of first, then use elimination.

### Conjugation
1. Find the subject → the ending. ich -e · du -st · er -t · wir -en · ihr -t · sie -en.
2. Is the verb **stem-changing** (e→i, e→ie, a→ä)? Only du + er/sie/es change.
3. **sein / haben / modals**: pure memorization. Use the tables.

### Gender / Plural
1. Check endings (-ung, -heit, -keit → die; -chen → das).
2. If it looks like a plural (-n, -en, -e, -er, umlaut) and you know the singular → Plural.
3. When unsure between 2 options, go with the ending rules, not a gut feeling.
            """
        )


def page_flash():
    if round_here(P_FLASH):
        render_round()
        return
    ss = st.session_state
    st.title("🃏 Flashcards")
    theme = st.selectbox("Deck", ["All decks"] + list(VOCAB))
    direction = st.radio("Direction", ["German → English", "English → German"], horizontal=True)
    sig = (theme, direction)
    if ss.get("fc_sig") != sig:
        cards = [c for t in VOCAB.values() for c in t] if theme == "All decks" else list(VOCAB[theme])
        random.shuffle(cards)
        ss.fc_deck, ss.fc_flip, ss.fc_sig, ss.fc_total = cards, False, sig, len(cards)
    deck = ss.fc_deck
    if not deck:
        st.success("🎉 Deck cleared!")
        if st.button("Restart deck"):
            ss.fc_sig = None
            st.rerun()
        return
    de, en = deck[0]
    front, back = (de, en) if direction.startswith("German") else (en, de)
    st.progress((ss.fc_total - len(deck)) / ss.fc_total, text=f"{ss.fc_total - len(deck)}/{ss.fc_total} mastered")
    with st.container(border=True):
        st.markdown(f"<h2 style='text-align:center'>{front}</h2>", unsafe_allow_html=True)
        if ss.fc_flip:
            st.markdown(f"<h3 style='text-align:center;color:#2E86DE'>{back}</h3>", unsafe_allow_html=True)
    if direction.startswith("German") or ss.fc_flip:
        audio_player([{"text": de, "v": 0}], height=60)
    if not ss.fc_flip:
        if st.button("Flip 🔄", type="primary"):
            ss.fc_flip = True
            st.rerun()
    else:
        c1, c2 = st.columns(2)
        if c1.button("✅ Got it (+3 XP)", type="primary", use_container_width=True):
            ss.prog["xp"] += 3
            save_progress()
            deck.pop(0)
            ss.fc_flip = False
            st.rerun()
        if c2.button("🔁 Again", use_container_width=True):
            deck.append(deck.pop(0))
            ss.fc_flip = False
            st.rerun()


def page_view():
    if round_here(P_VIEW):
        render_round()
        return
    st.title("🎬 Viewing")
    st.markdown("On the test you **watch a video, then answer multiple choice**. Practice clips below are scripted scenes with "
                "subtitles. They train the same skills: catching who/where/what/numbers fast.")
    with st.expander("Have your class video link? Watch it here and take notes"):
        url = st.text_input("Video URL (YouTube etc.)")
        if url:
            st.video(url)
        st.text_area("Notes: who? where? numbers? items? times?", height=120)
    c1, c2, c3 = st.columns(3)
    if c1.button("Szene 1: Café", use_container_width=True):
        start_round("Viewing: Café", lambda: viewing_pool(0), P_VIEW, shuffle_opts=True)
        st.rerun()
    if c2.button("Szene 2: Schule", use_container_width=True):
        start_round("Viewing: Schule", lambda: viewing_pool(1), P_VIEW, shuffle_opts=True)
        st.rerun()
    if c3.button("Both scenes", type="primary", use_container_width=True):
        start_round("Viewing: both", lambda: viewing_pool(), P_VIEW, shuffle_opts=True)
        st.rerun()


def page_listen():
    if round_here(P_LISTEN):
        render_round()
        return
    st.title("🎧 Listening")
    st.markdown("On the test you **listen to an interview, then answer MC**. The audio here is generated by your browser's "
                "German voice, so it works offline in Chrome/Edge/Safari. Turn your volume up (and silent mode off on phones).")
    c1, c2, c3 = st.columns(3)
    if c1.button("Interview 1: Lukas", use_container_width=True):
        start_round("Listening: Lukas", lambda: listening_pool(0), P_LISTEN, shuffle_opts=True)
        st.rerun()
    if c2.button("Interview 2: Sophie", use_container_width=True):
        start_round("Listening: Sophie", lambda: listening_pool(1), P_LISTEN, shuffle_opts=True)
        st.rerun()
    if c3.button("Both interviews", type="primary", use_container_width=True):
        start_round("Listening: both", lambda: listening_pool(), P_LISTEN, shuffle_opts=True)
        st.rerun()
    st.caption("After each round you'll get the transcript to check what you missed.")


def page_read():
    if round_here(P_READ):
        render_round()
        return
    st.title("📖 Reading")
    st.markdown("Read each story, then mark every statement **richtig** or **falsch**. False statements change exactly one detail.")
    c1, c2, c3 = st.columns(3)
    if c1.button("Anna aus Hamburg", use_container_width=True):
        start_round("Reading: Anna", lambda: reading_pool(0), P_READ)
        st.rerun()
    if c2.button("Mehmet aus Wien", use_container_width=True):
        start_round("Reading: Mehmet", lambda: reading_pool(1), P_READ)
        st.rerun()
    if c3.button("Both stories", type="primary", use_container_width=True):
        start_round("Reading: both", lambda: reading_pool(), P_READ)
        st.rerun()


def new_match():
    pairs = random.sample(MATCH_PAIRS, 6)
    answers = [a for _, a in pairs]
    random.shuffle(answers)
    st.session_state.match = dict(id=random.randint(0, 10**9), pairs=pairs, answers=answers, checked=False)


def page_comp():
    if round_here(P_COMP):
        render_round()
        return
    ss = st.session_state
    st.title("🧩 Comprehension")
    mode = st.radio("Mode", ["Matching", "Multiple choice (mixed)", "Vocab MC"], horizontal=True)
    if mode == "Matching":
        if "match" not in ss:
            new_match()
        m = ss.match
        st.markdown("Match each question with its answer.")
        picks = []
        for k, (qq, aa) in enumerate(m["pairs"]):
            picks.append(st.selectbox(qq, ["— choose —"] + m["answers"], key=f"m_{m['id']}_{k}", disabled=m["checked"]))
        if not m["checked"]:
            if st.button("Check matches ✔", type="primary"):
                total_gain, right = 0, 0
                for (qq, aa), pk in zip(m["pairs"], picks):
                    q = dict(section="Comprehension", prompt=f"Which answer matches the question **{qq}**",
                             options=random.sample([a for _, a in MATCH_PAIRS if a != aa], 3) + [aa], answer=aa,
                             explain=f"{qq}  →  {aa}")
                    random.shuffle(q["options"])
                    ok = pk == aa
                    right += int(ok)
                    total_gain += record(q, ok)
                m["checked"], m["right"], m["gain"] = True, right, total_gain
                st.rerun()
        else:
            for (qq, aa), pk in zip(m["pairs"], picks):
                st.markdown(("✅ " if pk == aa else f"❌ (you chose: {pk}) ") + f"**{qq}** → {aa}")
            st.success(f"{m['right']}/6 correct · +{m['gain']} XP")
            if m["right"] == 6:
                st.balloons()
            if st.button("New set ➜", type="primary"):
                new_match()
                st.rerun()
    elif mode == "Multiple choice (mixed)":
        st.markdown("Mix of question/answer logic, word order, time, weather, and vocab.")
        if st.button("Start 10 questions", type="primary"):
            start_round("Comprehension MC", lambda: gen_matching_mc(4) + gen_comp_mc(6), P_COMP)
            st.rerun()
    else:
        if st.button("Start 10 vocab questions", type="primary"):
            start_round("Vocab MC", lambda: gen_vocab_mc(10), P_COMP)
            st.rerun()


def page_conj():
    if round_here(P_CONJ):
        render_round()
        return
    st.title("✍️ Conjugation")
    st.markdown("Pick the form that fits the subject. Wrong answers show the **full conjugation table** so you learn the pattern.")
    n = st.select_slider("Round length", [5, 10, 15, 20], value=10)
    if st.button("Start", type="primary"):
        start_round("Conjugation", lambda: gen_conjugation(n), P_CONJ)
        st.rerun()
    with st.expander("Quick reference: endings"):
        st.markdown("**ich** -e · **du** -st · **er/sie/es** -t · **wir** -en · **ihr** -t · **sie/Sie** -en  \n"
                    "Stem-changers (du + er/sie/es only): sprechen→sprichst/spricht, lesen→liest, fahren→fährst/fährt …")


def page_gen():
    if round_here(P_GEN):
        render_round()
        return
    st.title("🏷️ Gender & Plural")
    st.markdown("Identify each noun as **M, F, N, or Plural**. That's exactly the test format.")
    n = st.select_slider("Round length", [5, 10, 15, 20], value=10)
    c1, c2 = st.columns(2)
    if c1.button("Test format (M/F/N/Plural)", type="primary", use_container_width=True):
        start_round("Gender / Plural", lambda: gen_gender(n), P_GEN)
        st.rerun()
    if c2.button("Bonus: plural formation", use_container_width=True):
        start_round("Plural formation", lambda: gen_gender(n, include_formation=True), P_GEN)
        st.rerun()
    with st.expander("Quick clues"):
        st.markdown("**die:** -ung, -heit, -keit, -schaft, -ion, -in, most -e words · **das:** -chen, -lein · "
                    "**der:** days/months/seasons, male people · **Plural:** always *die*.")


def page_review():
    if round_here(P_REVIEW):
        render_round()
        return
    p = st.session_state.prog
    st.title("🔁 Review Mistakes")
    n = len(p["missed"])
    st.markdown(f"**{n}** question{'s' if n != 1 else ''} waiting. Get one right and it disappears from this list.")
    if n == 0:
        st.success("Nothing to review. Go take the Final Boss!")
        return
    if st.button("Start review (up to 10)", type="primary"):
        pool = copy.deepcopy(p["missed"])
        random.shuffle(pool)
        start_round("Review", lambda: pool[:10], P_REVIEW, shuffle_opts=True)
        st.rerun()


def page_boss():
    if round_here(P_BOSS):
        render_round()
        return
    st.title("👹 Final Boss: Mock Exam")
    st.markdown(f"**{EXAM_TOTAL} questions = {EXAM_TOTAL} points**, same section order as your test. "
                "No feedback until the end, just like the real thing.")
    st.table([{"Section": s, "Points": v} for s, v in EXAM_BLUEPRINT.items()])
    st.caption("Edit EXAM_BLUEPRINT at the top of app.py to match your teacher's actual breakdown.")
    ex = st.session_state.prog["exams"]
    if ex:
        st.markdown("**Past attempts:** " + " · ".join(f"{e['score']}/{e['total']}" for e in ex[-6:]))
    if st.button("⚔️ Start the Final Boss", type="primary"):
        start_round("Final Boss", build_exam, P_BOSS, mode="exam")
        st.rerun()


def page_progress():
    p = st.session_state.prog
    st.title("🏆 Progress")
    lvl, title, frac = level_info()
    c1, c2, c3 = st.columns(3)
    c1.metric("Level", f"{lvl} · {title}")
    c2.metric("XP", p["xp"])
    c3.metric("Best combo", p["best_combo"])
    st.markdown("### Accuracy by section")
    for s in SECTIONS:
        v = p["stats"].get(s, {"correct": 0, "total": 0})
        acc = v["correct"] / v["total"] if v["total"] else 0
        st.progress(acc, text=f"{s}: {v['correct']}/{v['total']} ({acc * 100:.0f}%)")
    st.markdown("### Mock exams")
    if p["exams"]:
        st.table([{"Date": e["date"], "Score": f"{e['score']}/{e['total']}", "Percent": f"{100 * e['score'] / e['total']:.0f}%"}
                  for e in p["exams"]])
    else:
        st.caption("None yet.")
    st.markdown("### Badges")
    for bid, name, desc, _ in BADGES:
        st.markdown(("✅ " if bid in p["badges"] else "🔒 ") + f"**{name}**: {desc}")


# =====================================================================
# MULTIPLAYER  (shared SQLite database; everyone on the same running app is in the same world)
# =====================================================================
RACE_FORMATS = {
    "⚡ Mixed blitz (15)": lambda: gen_conjugation(5) + gen_gender(5) + gen_comp_mc(5),
    "✍️ Conjugation (10)": lambda: gen_conjugation(10),
    "🏷️ Gender/Plural (10)": lambda: gen_gender(10),
    "🧩 Vocab & comprehension (10)": lambda: gen_comp_mc(10),
    "📖 Reading (12)": lambda: reading_pool(),
    "🎧 Listening (10)": lambda: random.sample(listening_pool(), 10),
}
MEDALS = ["🥇", "🥈", "🥉"]
ROOM_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ"


def medal(idx):
    return MEDALS[idx] if idx < 3 else "▫️"


def get_room(code):
    r = db_exec("SELECT * FROM rooms WHERE code=?", (code,), "one")
    return dict(r) if r else None


def get_room_players(code):
    rows = db_exec(
        "SELECT name, score, progress, correct, finished_at FROM room_players WHERE code=? "
        "ORDER BY score DESC, COALESCE(finished_at, 1e18) ASC, name ASC", (code,), "all")
    return [dict(r) for r in rows]


def enter_room(code):
    ss = st.session_state
    row = db_exec("SELECT score, progress, correct FROM room_players WHERE code=? AND name=?", (code, ss.name), "one")
    ss.room = code
    ss.race = dict(i=row["progress"], score=row["score"], correct=row["correct"], checked=False, t0=None,
                   last=None, seen=None)


def create_room(fmt):
    qs = copy.deepcopy(RACE_FORMATS[fmt]())
    for q in qs:
        if not q.get("fixed"):
            random.shuffle(q["options"])
    code = "".join(random.choice(ROOM_CHARS) for _ in range(4))
    while get_room(code):
        code = "".join(random.choice(ROOM_CHARS) for _ in range(4))
    me = st.session_state.name
    db_exec("INSERT INTO rooms(code, host, title, qs, status, created) VALUES(?,?,?,?,?,?)",
            (code, me, fmt, json.dumps(qs, ensure_ascii=False), "lobby", time.time()))
    db_exec("INSERT INTO room_players(code, name) VALUES(?,?)", (code, me))
    enter_room(code)


def join_room(code):
    code = (code or "").strip().upper()
    room = get_room(code)
    if not room:
        return "No room with that code. Check the letters and try again."
    me = st.session_state.name
    member = db_exec("SELECT 1 FROM room_players WHERE code=? AND name=?", (code, me), "one")
    if not member:
        if room["status"] != "lobby":
            return "That race has already started. Ask the host for a new room."
        db_exec("INSERT INTO room_players(code, name) VALUES(?,?)", (code, me))
    enter_room(code)
    return None


def start_race(code):
    db_exec("UPDATE rooms SET status='live' WHERE code=? AND status='lobby'", (code,))


def end_race(code):
    db_exec("UPDATE rooms SET status='done' WHERE code=?", (code,))


def leave_room(code):
    ss = st.session_state
    room = get_room(code)
    if room and room["status"] == "lobby":
        if room["host"].lower() == ss.name.lower():
            db_exec("DELETE FROM room_players WHERE code=?", (code,))
            db_exec("DELETE FROM rooms WHERE code=?", (code,))
        else:
            db_exec("DELETE FROM room_players WHERE code=? AND name=?", (code, ss.name))
    ss.room, ss.race = None, None


def _status_changed(room):
    rs = st.session_state.get("race")
    return (room is None) or (not rs) or (room["status"] != rs.get("seen"))


@st.fragment(run_every=2)
def lobby_players(code):
    room = get_room(code)
    if _status_changed(room):
        st.rerun(scope="app")
        return
    rows = get_room_players(code)
    st.markdown(f"**Players in the lobby ({len(rows)}):**")
    for r in rows:
        tag = " 👑 host" if r["name"].lower() == room["host"].lower() else ""
        you = " (you)" if r["name"].lower() == st.session_state.name.lower() else ""
        st.markdown(f"- 🙂 **{r['name']}**{you}{tag}")


@st.fragment(run_every=2)
def live_board(code, n):
    room = get_room(code)
    if _status_changed(room):
        st.rerun(scope="app")
        return
    rows = get_room_players(code)
    for idx, r in enumerate(rows):
        you = " (you)" if r["name"].lower() == st.session_state.name.lower() else ""
        done = " ✅ finished" if r["finished_at"] else ""
        st.markdown(f"{medal(idx)} **{r['name']}**{you} · **{r['score']}** pts · {r['correct']} correct{done}")
        st.progress(min(r["progress"] / n, 1.0))


def race_play(room, qs):
    ss = st.session_state
    rs = ss.race
    n, i, code = len(qs), rs["i"], room["code"]
    q = qs[i]
    if rs["t0"] is None:
        rs["t0"] = time.time()
    st.progress(i / n, text=f"Question {i + 1}/{n}  ·  your score: {rs['score']} pts")
    render_ctx(q.get("ctx"))
    st.markdown(f"### {q['prompt']}")
    choice = st.radio("Choose one:", q["options"], index=None, key=f"race_{code}_{i}", disabled=rs["checked"])
    if not rs["checked"]:
        st.caption("⏱️ Correct = 100 pts, plus up to +50 speed bonus (full bonus if you answer instantly, none after 20 s).")
        if st.button("Lock in ⚡", disabled=choice is None, type="primary"):
            elapsed = time.time() - rs["t0"]
            ok = choice == q["answer"]
            pts = (100 + max(0, int(50 * (1 - elapsed / 20)))) if ok else 0
            rs["score"] += pts
            rs["correct"] += int(ok)
            rs["checked"], rs["last"] = True, (ok, pts, elapsed)
            finished = time.time() if i + 1 >= n else None
            db_exec("UPDATE room_players SET score=?, progress=?, correct=?, finished_at=? WHERE code=? AND name=?",
                    (rs["score"], i + 1, rs["correct"], finished, code, ss.name))
            if finished:
                left = db_exec("SELECT COUNT(*) AS c FROM room_players WHERE code=? AND finished_at IS NULL",
                               (code,), "one")["c"]
                if left == 0:
                    end_race(code)
            record(q, ok, gamify=False)
            st.rerun()
    else:
        ok, pts, elapsed = rs["last"]
        if ok:
            st.success(f"Richtig! ✅  +{pts} pts  ({elapsed:.1f}s)")
        else:
            st.error(f"Not quite ❌  Correct answer: **{q['answer']}**")
        st.info(q["explain"])
        if st.button("Next ➜" if i + 1 < n else "Finish 🏁", type="primary"):
            rs["i"] += 1
            rs["checked"], rs["t0"] = False, None
            st.rerun()


def lobby_view(room):
    ss = st.session_state
    code = room["code"]
    is_host = room["host"].lower() == ss.name.lower()
    st.markdown(f"## Room code: `{code}`")
    st.caption(f"Format: {room['title']}. Friends open this same app link → Multiplayer → Join, and type the code.")
    lobby_players(code)
    if is_host:
        if st.button("🚦 Start the race!", type="primary"):
            start_race(code)
            st.rerun()
        st.caption("Everyone gets the same questions. Start when your friends have joined.")
    else:
        st.info("Waiting for the host to start… this page updates by itself.")
    if st.button("Cancel room" if is_host else "Leave room"):
        leave_room(code)
        st.rerun()


def live_view(room, qs):
    ss = st.session_state
    code, n = room["code"], len(qs)
    st.subheader(f"🏁 {room['title']}  ·  Room {code}")
    live_board(code, n)
    if room["host"].lower() == ss.name.lower():
        st.button("🛑 End race now", on_click=end_race, args=(code,))
    st.divider()
    if ss.race["i"] >= n:
        st.success("🎉 You finished! Waiting for the others. The board above updates live.")
    else:
        race_play(room, qs)


def results_view(room, qs):
    ss, p = st.session_state, st.session_state.prog
    code, n = room["code"], len(qs)
    rows = get_room_players(code)
    st.header("🏁 Race finished!")
    for idx, r in enumerate(rows):
        you = " (you)" if r["name"].lower() == ss.name.lower() else ""
        st.markdown(f"{medal(idx)} **{r['name']}**{you} · {r['score']} pts · {r['correct']}/{n} correct")
    rank = next((i for i, r in enumerate(rows) if r["name"].lower() == ss.name.lower()), None)
    if rank is not None:
        awarded = ss.setdefault("awarded", {})
        if code not in awarded:
            my = rows[rank]
            bonus = [50, 25, 10][rank] if rank < 3 and len(rows) >= 2 else 0
            xp = 20 + my["correct"] * 5 + bonus
            p["xp"] += xp
            p["races"] += 1
            if rank == 0 and len(rows) >= 2:
                p["race_wins"] += 1
            check_badges()
            save_progress()
            awarded[code] = xp
        st.success(f"+{awarded[code]} XP  (20 for racing + 5 per correct answer + podium bonus)")
        if rank == 0 and len(rows) >= 2:
            st.balloons()
    st.caption("Questions you missed are saved to 🔁 Review Mistakes.")
    if st.button("⬅ Back to race menu", type="primary"):
        leave_room(code)
        st.rerun()


def race_menu():
    ss = st.session_state
    st.markdown("Race your classmates on the **same questions**. Correct answers score 100 + up to 50 speed bonus. "
                "Podium finishers earn bonus XP.")
    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.markdown("#### 🏎️ Create a room")
            fmt = st.selectbox("Race format", list(RACE_FORMATS))
            if st.button("Create room", type="primary"):
                create_room(fmt)
                st.rerun()
    with c2:
        with st.container(border=True):
            st.markdown("#### 🔑 Join a room")
            code = st.text_input("4-letter code", max_chars=4)
            if st.button("Join"):
                err = join_room(code)
                if err:
                    st.error(err)
                else:
                    st.rerun()
    st.caption("Everyone must open the SAME running app (same link / same Wi-Fi address) to see each other.")


def race_tab():
    ss = st.session_state
    code = ss.get("room")
    if not code:
        race_menu()
        return
    room = get_room(code)
    member = room and db_exec("SELECT 1 FROM room_players WHERE code=? AND name=?", (code, ss.name), "one")
    if not room or not member:
        ss.room, ss.race = None, None
        st.warning("That room no longer exists.")
        race_menu()
        return
    qs = json.loads(room["qs"])
    rs = ss.race
    rs["seen"] = room["status"]
    n = len(qs)
    mid_last_feedback = rs["checked"] and rs["i"] >= n - 1
    if room["status"] == "lobby":
        lobby_view(room)
    elif room["status"] == "done" and not mid_last_feedback:
        results_view(room, qs)
    else:
        live_view(room, qs)


@st.fragment(run_every=5)
def leaderboard():
    rows = db_exec("SELECT * FROM players ORDER BY xp DESC, name ASC LIMIT 50", (), "all")
    me = st.session_state.name.lower()
    data = []
    for i, r in enumerate(rows):
        r = dict(r)
        acc = f"{100 * r['correct'] // r['total']}%" if r["total"] else "-"
        data.append({"#": f"{medal(i)} {i + 1}" if i < 3 else str(i + 1),
                     "Player": r["name"] + ("  ⭐ you" if r["name"].lower() == me else ""),
                     "Level": r["xp"] // XP_PER_LEVEL + 1, "XP": r["xp"], "Accuracy": acc,
                     f"Best mock (/{EXAM_TOTAL})": r["best_exam"], "Best combo": r["best_combo"],
                     "Race wins": r["race_wins"]})
    st.dataframe(data, hide_index=True)
    st.caption("Updates live. Everything you answer anywhere in the app counts toward your XP.")


def page_multi():
    ss = st.session_state
    st.title("🏁 Multiplayer")
    view = st.radio("View", ["🏎️ Race rooms", "🏆 Leaderboard"], horizontal=True, label_visibility="collapsed")
    if view.startswith("🏆"):
        leaderboard()
    else:
        race_tab()


PAGES = {
    P_HOME: page_home, P_LEARN: page_learn, P_FLASH: page_flash, P_VIEW: page_view, P_LISTEN: page_listen,
    P_READ: page_read, P_COMP: page_comp, P_CONJ: page_conj, P_GEN: page_gen, P_REVIEW: page_review,
    P_BOSS: page_boss, P_MULTI: page_multi, P_PROG: page_progress,
}


# =====================================================================
# MAIN
# =====================================================================
def init_state():
    ss = st.session_state
    if "name" not in ss:
        qp = st.query_params.get("p")
        ss["name"] = clean_name(qp) if qp else ""
    if ss.name and "prog" not in ss:
        ss.prog = load_progress(ss.name)
        today = dt.date.today().isoformat()
        if today not in ss.prog["days"]:
            ss.prog["days"].append(today)
        save_progress()
    ss.setdefault("combo", 0)
    ss.setdefault("round", None)
    ss.setdefault("page", P_HOME)


def name_gate():
    st.title("🇩🇪 Deutsch 1 Final Trainer")
    st.markdown("Pick a **player name**. Your progress and leaderboard score are saved under it. "
                "Use the same name next time to continue where you left off.")
    name = st.text_input("Player name", max_chars=16)
    if st.button("Let's go ➜", type="primary", disabled=not clean_name(name)):
        n = clean_name(name)
        st.session_state.name = n
        st.query_params["p"] = n
        st.rerun()
    st.caption("Tip: after you start, bookmark the page. The link remembers your name.")


def switch_player():
    ss = st.session_state
    for k in ["name", "prog", "round", "race", "room", "combo", "match", "awarded"]:
        ss.pop(k, None)
    st.query_params.clear()


def sidebar():
    ss = st.session_state
    with st.sidebar:
        st.title("🇩🇪 Deutsch 1")
        st.caption(f"👤 {ss.name}")
        lvl, title, frac = level_info()
        st.markdown(f"**Level {lvl}: {title}**")
        st.progress(frac, text=f"{ss.prog['xp']} XP")
        c1, c2 = st.columns(2)
        c1.metric("🔥 Combo", ss.combo)
        c2.metric("📆 Streak", f"{streak_days()}d")
        days = (FINAL_DATE - dt.date.today()).days
        if days >= 0:
            st.caption(f"Final in {days} day(s)")
        st.divider()
        st.radio("Go to", PAGE_ORDER, key="page", label_visibility="collapsed")
        st.divider()
        st.button("🔀 Switch player", on_click=switch_player)
        with st.expander("⚙️ Reset my progress"):
            if st.checkbox("Yes, wipe everything"):
                if st.button("Reset now"):
                    ss.prog = copy.deepcopy(DEFAULT_PROG)
                    ss.round = None
                    ss.combo = 0
                    save_progress()
                    st.rerun()


init_db()
init_state()
if not st.session_state.name:
    name_gate()
    st.stop()
sidebar()
PAGES[st.session_state.page]()
