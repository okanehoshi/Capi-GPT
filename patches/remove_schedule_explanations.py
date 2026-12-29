from pathlib import Path
import re

ROOT = Path("app/src/main/java")
GUIDE = 'Nyalakan saklar hari yang ingin dikirim.'
removed = []

def calls(source, name):
    token = name + "("
    pos = 0
    while True:
        start = source.find(token, pos)
        if start < 0:
            break
        i = start + len(token)
        depth = 1
        while i < len(source) and depth:
            ch = source[i]
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
            i += 1
        if depth == 0:
            yield start, i, source[start:i]
            pos = i
        else:
            break

for path in ROOT.rglob("*.kt"):
    source = path.read_text(encoding="utf-8")
    if GUIDE not in source:
        continue

    targets = []
    for name in ("T", "Text"):
        for start, end, call in calls(source, name):
            low = call.lower()
            is_guide = GUIDE in call
            # These are the small per-day count/today captions below each day name.
            is_day_caption = "jadwal" in low and (
                "hari ini" in low or ".size" in low or "count" in low or "jumlah" in low
            )
            if is_guide or is_day_caption:
                targets.append((start, end, call))

    # Also remove a simple count caption that uses a string resource/variable and
    # is located in the same schedule screen file, provided it explicitly renders
    # the word "jadwal".
    if not any(GUIDE in call for _, _, call in targets):
        raise SystemExit(f"Guide text call not found in {path}")
    if not any("jadwal" in call.lower() and "hari ini" in call.lower() for _, _, call in targets):
        for name in ("T", "Text"):
            for start, end, call in calls(source, name):
                low = call.lower()
                if "jadwal" in low and (".size" in low or "count" in low or "jumlah" in low):
                    targets.append((start, end, call))

    for start, end, call in sorted(set(targets), reverse=True):
        source = source[:start] + source[end:]
        removed.append((str(path), call[:120].replace("\\n", " ")))

    path.write_text(source, encoding="utf-8")

if not removed:
    raise SystemExit("No schedule guidance/caption calls were removed; refusing a silent no-op")

print("Removed schedule screen guidance and per-day captions:")
for path, call in removed:
    print(path + ": " + call)
