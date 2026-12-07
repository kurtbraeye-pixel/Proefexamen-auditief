#!/usr/bin/env python3
"""Maakt de voorleesbestanden (Piper) en quiz-data.js uit quiz.json.

Gebruik:  python3 build.py [pad/naar/stem.onnx]
Audio wordt gecachet op tekst: bij nieuwe vragen worden alleen nieuwe zinnen ingesproken.
"""
import hashlib, json, re, subprocess, sys, tempfile, wave
from pathlib import Path

ROOT = Path(__file__).parent
VOICE = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "voices" / "nl_BE-nathalie-medium.onnx")
AUDIO = ROOT / "audio"
AUDIO.mkdir(exist_ok=True)
LETTERS = "ABCDEF"

# Uitspraakhulp: hoe iets geschreven staat -> hoe Piper het moet zeggen.
SAY = [
    (r"15-tal", "vijftiental"),
    (r"(\d+) - (\d+)", r"\1 tot \2"),
    (r"(?i)\bkm per uur", "kilometer per uur"),
    (r"(\d+) ?m afstand", r"\1 meter afstand"),
    (r"1,65 meter", "één meter vijfenzestig"),
    (r"\bNIET\b", "niet"),
    (r"km/u", "kilometer per uur"),
    (r"€ ?(\d+)", r"\1 euro"),
    (r"(\d)\.(\d{3})\b", r"\1\2"),
    (r"in- of uitstappen", "instappen of uitstappen"),
    (r"\"", ""),
    (r"rij-, trek-, lastdieren", "rijdieren, trekdieren, lastdieren"),
    (r"autobus-, trolleybus- of tramhalte", "autobushalte, trolleybushalte of tramhalte"),
    (r"bushalte \.\.\.", "bushalte:"),
    (r"2,40 m(eter)?\b", "twee meter veertig"),
    (r"3,50 m\b", "drie meter vijftig"),
    (r"2,5 meter", "twee en een halve meter"),
    (r"(\d+)m\b", r"\1 meter"),
    (r"\bC3-bord", "C-drie-bord"),
    (r"\bC3\b", "C-drie"),
    (r"\(C27\)", "C-zevenentwintig"),
    (r"\(B1\)", "B-één"),
    (r"F19 \(eenrichtingsverkeer\)", "F-negentien, eenrichtingsverkeer,"),
    (r"\bM5\b", "M-vijf"),
    (r"\(of ezelsrug\)", ", of ezelsrug"),
]

def spoken(text):
    for pat, rep in SAY:
        text = re.sub(pat, rep, text)
    return text

from piper import PiperVoice  # noqa: E402
voice = PiperVoice.load(VOICE)

def tts(text):
    """Geeft de bestandsnaam (relatief) van het mp3-bestand voor deze tekst."""
    say = spoken(text)
    name = hashlib.sha1(say.encode()).hexdigest()[:12] + ".mp3"
    out = AUDIO / name
    if not out.exists():
        with tempfile.NamedTemporaryFile(suffix=".wav") as tmp:
            with wave.open(tmp.name, "wb") as w:
                voice.synthesize_wav(say, w)
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", tmp.name,
                            "-codec:a", "libmp3lame", "-q:a", "5", str(out)], check=True)
        print("  ingesproken:", say)
    return "audio/" + name

quiz = json.loads((ROOT / "quiz.json").read_text(encoding="utf-8"))
data = {"questions": [], "clips": {}}
for q in quiz:
    print(f"Vraag {q['id']}")
    data["questions"].append({
        "id": q["id"],
        "img": f"img/q{q['id']:02d}.jpg",
        "question": q["question"],
        "options": q["options"],
        "correct": q["correct"],
        "explanation": q["explanation"],
        "severe": q.get("severe", False),
        "audio": {
            "number": tts(f"Vraag {q['id']}."),
            "question": tts(q["question"]),
            "options": [tts(f"Antwoord {LETTERS[i]}. {o}") for i, o in enumerate(q["options"])],
            "explanation": tts(("Uitleg. Dit is een zware overtreding. " if q.get("severe") else "Uitleg. ") + q["explanation"]),
        },
    })

n = len(quiz)
PASS = 42  # minimumscore om te slagen
data["pass"] = PASS
data["clips"] = {
    "intro": tts("Welkom bij de oefenquiz voor het rijbewijs B. "
                 "Ik lees elke vraag en de antwoorden voor. Kies daarna het juiste antwoord."),
    "choose": tts("Welk antwoord kies je?"),
    "end": tts("Einde van de quiz."),
    "pass": tts(f"Je bent geslaagd. Proficiat!"),
    "fail": tts(f"Je bent niet geslaagd. Je moet minstens {PASS} van de {n} vragen juist hebben."),
    "revRight": tts("Je antwoord was juist."),
    "revWrong": tts("Je antwoord was niet juist. Het juiste antwoord is:"),
    "score": {str(k): tts(f"Je hebt {k} van de {n} vragen juist.") for k in range(n + 1)},
}
(ROOT / "quiz-data.js").write_text(
    "window.QUIZ = " + json.dumps(data, ensure_ascii=False, indent=1) + ";\n", encoding="utf-8")
print(f"Klaar: {n} vragen.")

# ongebruikte audiobestanden opruimen
used = set(re.findall(r"audio/([0-9a-f]+\.mp3)", (ROOT / "quiz-data.js").read_text(encoding="utf-8")))
for f in (ROOT / "audio").glob("*.mp3"):
    if f.name not in used:
        f.unlink()
        print("  verwijderd:", f.name)
