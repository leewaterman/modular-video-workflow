"""Check a rough cut against its audio: transcribe the joined cut and compare with the expected words.
usage: uv run tools/checkcuts.py working/rough <version>"""
import json, re, sys, difflib
from faster_whisper import WhisperModel
d, v = sys.argv[1:3]
cl = json.load(open(f"{d}/cutlists.json"))
exp = [re.sub(r"[^a-z0-9']", "", w["w"].lower()) for p in cl["versions"][v] for w in cl["pieces"][p]["words"]]
exp = [w for w in exp if w]
m = WhisperModel("small", device="cpu", compute_type="int8")
segs, _ = m.transcribe(f"{d}/rough-{v}.mp4", word_timestamps=True, language="en", beam_size=5)
got = [re.sub(r"[^a-z0-9']", "", w.word.lower()) for s in segs for w in s.words]; got = [w for w in got if w]
sm = difflib.SequenceMatcher(None, exp, got, autojunk=False)
print("expected", len(exp), "heard", len(got), "match ratio", round(sm.ratio(), 3))
for op, a, b, c, e in sm.get_opcodes():
    if op != "equal": print(op, exp[a:b], "->", got[c:e])
