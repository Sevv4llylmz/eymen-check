# Builds data.js and the voice clips for Eymen's English Check.  python build.py
import json, hashlib, asyncio, pathlib, sys
import edge_tts
ROOT = pathlib.Path(__file__).parent
V = {"en": ("en-GB-LibbyNeural", "-10%", "+0Hz"), "slow": ("en-GB-LibbyNeural", "-38%", "+0Hz"), "tr": ("tr-TR-EmelNeural", "-5%", "+0Hz"),
     # Eymen's own answers: a child voice made a little deeper so it sounds like a boy
     "boy": ("en-US-AnaNeural", "-5%", "-18Hz")}
# English voices read "Eymen" wrongly; this spelling gives the Turkish sound
SAY_AS = {"Eymen": "Aymen"}

# kinds:
#  listen: hear a word, pick the picture       {say, ans, opts}
#  ask:    hear a question, pick the answer    {say, ans, opts, hint, tr}
#  kind:   Yes/No or Wh- question? then answer {say, k:'yn'|'wh', ans, opts, tr}
#  say:    look and SAY (teacher marks)        {show, prompt, model, tr}
#  read:   READ aloud (teacher marks)          {text, tr}
def L(say, ans, opts, tr=''): return {"t": "listen", "say": say, "ans": ans, "opts": opts, "tr": tr}
def A(say, ans, opts, hint, tr): return {"t": "ask", "say": say, "ans": ans, "opts": opts, "hint": hint, "tr": tr}
def K(say, k, ans, opts, tr): return {"t": "kind", "say": say, "k": k, "ans": ans, "opts": opts, "tr": tr}
def S(show, prompt, model, tr): return {"t": "say", "show": show, "prompt": prompt, "model": model, "tr": tr}
def R(text, tr): return {"t": "read", "text": text, "tr": tr}
def B(say, ans, opts, tr=''): return {"t": "balloon", "say": say, "ans": ans, "opts": opts, "tr": tr}
def M(pairs): return {"t": "memory", "pairs": pairs}
def SP(word, emo, tr): return {"t": "spell", "word": word, "emo": emo, "tr": tr}
def O(words, tr): return {"t": "order", "words": words, "tr": tr}
def SO(items): return {"t": "sort", "items": items}

TOPICS = [
 {"id": "hello", "icon": "👋", "en": "Hello!", "tr": "Selamlaşma ve tanışma", "qs": [
   A("Hello! What's your name?", "My name is Eymen.", ["I'm eight.", "I'm fine, thank you.", "Goodbye!"], "Name? Eymen? Say: My name is ...", "Merhaba! Adın ne?"),
   A("How are you?", "I'm fine, thank you.", ["I'm eight.", "My name is Eymen.", "It's red."], "Good? Happy? Say: I'm fine.", "Nasılsın?"),
   A("How old are you?", "I'm eight.", ["I'm fine.", "It's a pen.", "Yes, I am."], "Your age. 7? 8? 9? Say: I'm ...", "Kaç yaşındasın?"),
   A("Nice to meet you!", "Nice to meet you, too!", ["Good night!", "I'm nine.", "Sit down."], "She is happy to see you. You are happy, too!", "Tanıştığıma memnun oldum!"),
   A("Where are you from?", "I'm from Turkey.", ["I'm eight.", "I'm fine.", "It's blue."], "Your country: England? Turkey? Say: I'm from ...", "Nerelisin?"),
   A("Good morning, Eymen!", "Good morning, teacher!", ["Good night, teacher!", "Thank you!", "I'm from Turkey."], "It's morning. Say the same words back!", "Günaydın Eymen!"),
   S("👦", "Tell me about you!", "Hello! My name is Eymen. I'm eight.", "Kendini tanıt: adın ve yaşın."),
   R("Hello! My name is Eymen. I'm from Turkey.", "Merhaba! Benim adım Eymen. Türkiye'denim."),
    O(["My", "name", "is", "Eymen."], "Benim adım Eymen."),
   O(["How", "old", "are", "you?"], "Kaç yaşındasın?"),
 ]},
 {"id": "num", "icon": "🔢", "en": "Numbers 1–20", "tr": "Sayılar", "qs": [
   L("seven", "n:7", ["n:11", "n:17", "n:5"], "yedi"),
   L("twelve", "n:12", ["n:20", "n:2", "n:10"], "on iki"),
   L("fifteen", "n:15", ["n:50", "n:5", "n:14"], "on beş"),
   L("three", "n:3", ["n:13", "n:8", "n:30"], "üç"),
   L("twenty", "n:20", ["n:12", "n:2", "n:10"], "yirmi"),
   L("eighteen", "n:18", ["n:8", "n:80", "n:19"], "on sekiz"),
   A("How many pencils? ✏️✏️✏️✏️", "Four pencils.", ["Two pencils.", "Fourteen pencils.", "Yes, it is."], "Count them: one, two, ...", "Kaç kalem var?"),
   S("🔢", "Count from one to ten!", "One, two, three, four, five, six, seven, eight, nine, ten.", "Birden ona kadar say."),
    B("eleven", "n:11", ["n:7", "n:1", "n:12", "n:17", "n:10"], "on bir"),
   B("nineteen", "n:19", ["n:9", "n:90", "n:15", "n:13", "n:16"], "on dokuz"),
 ]},
 {"id": "col", "icon": "🎨", "en": "Colours", "tr": "Renkler", "qs": [
   L("red", "c:#e03131", ["c:#1c7ed6", "c:#f59f00", "c:#2f9e44"], "kırmızı"),
   L("blue", "c:#1c7ed6", ["c:#2f9e44", "c:#7048e8", "c:#e03131"], "mavi"),
   L("yellow", "c:#fcc419", ["c:#f76707", "c:#ffffff", "c:#2f9e44"], "sarı"),
   L("green", "c:#2f9e44", ["c:#1c7ed6", "c:#868e96", "c:#fcc419"], "yeşil"),
   L("purple", "c:#7048e8", ["c:#e64980", "c:#1c7ed6", "c:#8b5a2b"], "mor"),
   L("brown", "c:#8b5a2b", ["c:#212529", "c:#f76707", "c:#e64980"], "kahverengi"),
   A("What colour is it? 🍌", "It's yellow.", ["It's a banana.", "It's blue.", "Yes, it is."], "Look at the banana. Red? Yellow? Say: It's ...", "Bu ne renk?"),
   S("🍎", "What colour is the apple?", "It's red.", "Elma ne renk? It's ... diye cevap ver."),
    B("orange", "c:#f76707", ["c:#fcc419", "c:#e03131", "c:#8b5a2b", "c:#e64980", "c:#1c7ed6"], "turuncu"),
   B("pink", "c:#f783ac", ["c:#e03131", "c:#7048e8", "c:#ffffff", "c:#fcc419", "c:#2f9e44"], "pembe"),
 ]},
 {"id": "class", "icon": "🎒", "en": "My classroom", "tr": "Sınıf ve okul eşyaları", "qs": [
   L("a pencil", "e:✏️", ["e:📏", "e:📕", "e:🎒"], "kurşun kalem"),
   L("a book", "e:📕", ["e:✂️", "e:✏️", "e:🪑"], "kitap"),
   L("a bag", "e:🎒", ["e:📕", "e:🖍️", "e:📏"], "çanta"),
   L("a ruler", "e:📏", ["e:✏️", "e:🎒", "e:✂️"], "cetvel"),
   A("What's this? ✂️", "It's scissors.", ["It's a book.", "Yes, it is.", "It's red."], "You cut paper with it.", "Bu ne?"),
   A("Is it a pen? 📕", "No, it isn't. It's a book.", ["Yes, it is.", "It's a pen.", "I'm fine."], "Look. Pen? No... It's a ...", "Bu bir tükenmez kalem mi?"),
   L("Stand up!", "e:🧍", ["e:🪑", "e:✋", "e:👂"], "Ayağa kalk!"),
   L("Raise your hand!", "e:✋", ["e:🧍", "e:📖", "e:🤫"], "Parmak kaldır!"),
   L("Open your book!", "e:📖", ["e:📕", "e:🤫", "e:✋"], "Kitabını aç!"),
   S("📏", "What's this?", "It's a ruler.", "Bu ne? It's a ... diye söyle."),
   R("This is my bag. It's blue.", "Bu benim çantam. O mavi."),
    M([["pencil", "✏️"], ["book", "📕"], ["bag", "🎒"], ["ruler", "📏"], ["scissors", "✂️"], ["chair", "🪑"]]),
   SP("book", "📕", "kitap"),
   SP("pen", "🖊️", "tükenmez kalem"),
 ]},
 {"id": "body", "icon": "🙂", "en": "My body & face", "tr": "Vücut ve yüz", "qs": [
   L("eyes", "e:👀", ["e:👂", "e:👃", "e:👄"], "gözler"),
   L("nose", "e:👃", ["e:👀", "e:🦶", "e:✋"], "burun"),
   L("ears", "e:👂", ["e:👄", "e:👀", "e:🦵"], "kulaklar"),
   L("feet", "e:🦶", ["e:✋", "e:🦵", "e:👃"], "ayaklar"),
   L("hands", "e:🙌", ["e:🦶", "e:👂", "e:👀"], "eller"),
   A("How many eyes have you got?", "I've got two eyes.", ["I've got one nose.", "It's blue.", "I'm eight."], "Count your eyes: one, two...", "Kaç gözün var?"),
   L("Touch your head!", "e:🙆", ["e:🦶", "e:👂", "e:👀"], "Başına dokun!"),
   S("👃", "What's this?", "It's my nose.", "Bu ne? It's my ... diye söyle."),
    M([["eyes", "👀"], ["ear", "👂"], ["nose", "👃"], ["mouth", "👄"], ["hand", "✋"], ["foot", "🦶"]]),
   SP("hand", "✋", "el"),
 ]},
 {"id": "anim", "icon": "🐶", "en": "Animals & fruit", "tr": "Hayvanlar ve meyveler", "qs": [
   L("a cat", "e:🐱", ["e:🐶", "e:🐰", "e:🐦"], "kedi"),
   L("a bird", "e:🐦", ["e:🐟", "e:🐱", "e:🐢"], "kuş"),
   L("a rabbit", "e:🐰", ["e:🐭", "e:🐶", "e:🐸"], "tavşan"),
   L("an apple", "e:🍎", ["e:🍌", "e:🍊", "e:🍇"], "elma"),
   L("grapes", "e:🍇", ["e:🍓", "e:🍎", "e:🍌"], "üzüm"),
   L("a strawberry", "e:🍓", ["e:🍒", "e:🍇", "e:🍊"], "çilek"),
   A("Do you like bananas? 🍌 😋", "Yes, I do.", ["Yes, it is.", "I'm a banana.", "It's yellow."], "Do you like ...? Say: Yes, I do. / No, I don't.", "Muz sever misin?"),
   A("Can a fish fly? 🐟", "No, it can't.", ["Yes, it can.", "No, I don't.", "It's a fish."], "A fish swims. Can it fly in the sky?", "Balık uçabilir mi?"),
   A("Have you got a pet?", "Yes, I have. I've got a cat.", ["Yes, I do.", "It's a cat.", "I'm fine."], "A pet: a cat, a dog... at home?", "Evcil hayvanın var mı?"),
   S("🐶", "What's this?", "It's a dog.", "Bu ne? It's a ... diye söyle."),
    M([["cat", "🐱"], ["dog", "🐶"], ["fish", "🐟"], ["bird", "🐦"], ["apple", "🍎"], ["banana", "🍌"]]),
   SP("cat", "🐱", "kedi"),
   O(["I", "like", "apples."], "Elmaları severim."),
 ]},
 {"id": "q", "icon": "❓", "en": "Question Master", "tr": "Soru ustası: Yes/No mu, Wh- mı?", "qs": [
   K("Do you like apples?", "yn", "Yes, I do.", ["Apples.", "It's red.", "I'm eight."], "Elma sever misin?"),
   K("What's your name?", "wh", "My name is Eymen.", ["Yes, it is.", "Yes, I do.", "No, I'm not."], "Adın ne?"),
   K("Is it a cat?", "yn", "Yes, it is.", ["Yes, I do.", "It's a cat.", "Cat."], "O bir kedi mi?"),
   K("How old are you?", "wh", "I'm eight.", ["Yes, I am.", "No, I don't.", "Yes, it is."], "Kaç yaşındasın?"),
   K("Are you happy?", "yn", "Yes, I am.", ["Yes, I do.", "Happy.", "Yes, it is."], "Mutlu musun?"),
   K("What colour is your bag?", "wh", "It's blue.", ["Yes, it is.", "No, it isn't.", "Yes, I do."], "Çantan ne renk?"),
   K("Can you swim?", "yn", "Yes, I can.", ["Yes, I do.", "Swim.", "Yes, I am."], "Yüzebilir misin?"),
   K("Where is the pencil?", "wh", "It's in the bag.", ["Yes, it is.", "No, I can't.", "Yes, I do."], "Kalem nerede?"),
   K("Do you play football?", "yn", "Yes, I do.", ["Football.", "Yes, I can.", "Yes, it is."], "Futbol oynar mısın?"),
   K("Who is your teacher?", "wh", "My teacher is Şevval.", ["Yes, she is.", "Yes, I do.", "No, I'm not."], "Öğretmenin kim?"),
    SO([["Do you like pizza?", "yn"], ["What's this?", "wh"], ["Is it a dog?", "yn"], ["Where is my bag?", "wh"], ["Can you jump?", "yn"], ["How old are you?", "wh"]]),
 ]},
]
UI = {
 "en": ["Well done!", "Great job!", "Super!", "Excellent!", "Fantastic!", "Listen and say it.", "Now read it.", "Is it a Yes or No question, or a Wh- question?",
        "Yes or No question!", "It's a Wh- question!", "Listen and find the picture.", "Listen and choose the answer.", "Look and say.", "Read it aloud.",
        "Pop the right balloon!", "Find the pairs!", "Spell the word!", "Put the words in order!", "Put each question in the right basket!"],
 "tr": ["Yes/No sorusu: Do, Is, Are, Can, Have ile başlar. Cevap Yes veya No ile başlar.",
        "Wh- sorusu: What, Where, Who, How ile başlar. Cevap bir bilgi verir, Yes veya No denmez."],
}
clips = {}
def add(v, text):
    k = v + "_" + hashlib.md5((v + "|" + text).encode()).hexdigest()[:10]
    clips[k] = (v, text)
    return k
for t in TOPICS:
    for q in t["qs"]:
        for f in ("say", "ans", "model", "text", "prompt"):
            if isinstance(q.get(f), str) and not q[f].startswith(("n:", "c:", "e:")):
                add("en", q[f].split(" ")[0] if False else strip_emoji(q[f]) if False else q[f])
        if q["t"] == "listen": add("slow", q["say"])
        if q["t"] in ("ask", "kind"):
            for o in q["opts"]: add("en", o)
        if q.get("hint"): add("en", q["hint"])
        if q["t"] == "balloon": add("slow", q["say"])
        if q["t"] == "memory":
            for w, _ in q["pairs"]: add("en", w)
        if q["t"] == "spell": add("en", q["word"]); add("slow", q["word"])
        if q["t"] == "order": add("en", " ".join(q["words"]))
        if q["t"] == "sort":
            for w, _ in q["items"]: add("en", w)
        if q.get("tr"): add("tr", q["tr"])
        # Eymen's answers in the boy voice
        if q["t"] in ("ask", "kind"):
            add("boy", q["ans"])
            for o in q["opts"]: add("boy", o)
        if q["t"] == "say": add("boy", q["model"])
        if q["t"] == "read": add("boy", q["text"])
        if q["t"] == "order": add("boy", " ".join(q["words"]))
for s in UI["en"]: add("en", s)
for s in UI["tr"]: add("tr", s)
for t in TOPICS: add("en", t["en"]); add("tr", t["tr"])

import re
EMO = re.compile(r"[\U0001F000-\U0001FFFF\u2600-\u27BF\uFE0F]+")
async def one(sem, k, v, text):
    p = ROOT / "audio" / (k + ".mp3")
    if p.exists() and p.stat().st_size > 1500: return
    name, rate, pitch = V[v]
    say = EMO.sub("", text).strip() or text
    if v != "tr":
        for a, b in SAY_AS.items(): say = say.replace(a, b)
    async with sem:
        for a in range(5):
            try:
                await edge_tts.Communicate(say, name, rate=rate, pitch=pitch).save(str(p)); return
            except Exception as e:
                await asyncio.sleep(1 + a)
        print("FAILED", k, text, file=sys.stderr)
async def main():
    sem = asyncio.Semaphore(8)
    await asyncio.gather(*(one(sem, k, v, t) for k, (v, t) in clips.items()))
# clips that say Eymen in English are made again with the right sound
if "--fix-name" in sys.argv:
    for k, (v, t) in clips.items():
        if v != "tr" and "Eymen" in t:
            f = ROOT / "audio" / (k + ".mp3")
            if f.exists(): f.unlink()
asyncio.run(main())
index = {v + "|" + t: k for k, (v, t) in clips.items()}
(ROOT / "data.js").write_text("window.TOPICS=" + json.dumps(TOPICS, ensure_ascii=False) + ";\nwindow.UI=" + json.dumps(UI, ensure_ascii=False) + ";\nwindow.CLIPS=" + json.dumps(index, ensure_ascii=False) + ";\n", encoding="utf-8")
print(len(clips), "clips")
