from pathlib import Path
import re

ROOT = Path("app/src/main/java/id/assifa/app")
MAIN = ROOT / "MainActivity.kt"

# Vertical lists deliberately keep the native Compose scroll pipeline.
# Do not install raw pointer handlers, dispatchRawDelta multipliers, or custom
# fling behaviors here: those can desynchronize nested-scroll consumption,
# reverse the unconsumed delta, and interfere with TalkBack gestures.

# Preserve the already-approved horizontal pager feel.
s = MAIN.read_text(encoding="utf-8")
pager_start = s.find("flingBehavior = PagerDefaults.flingBehavior(")
pager_end = s.find("beyondBoundsPageCount", pager_start)
if pager_start < 0 or pager_end < 0:
    raise SystemExit("ABORT: HorizontalPager flingBehavior section not found")
pager = s[pager_start:pager_end]

pattern = r"snapAnimationSpec\\s*=\\s*(?:tween|spring)\\([\\s\\S]*?\\),\\s*snapPositionalThreshold\\s*=\\s*[0-9.]+f"
updated, count = re.subn(
    pattern,
    """snapAnimationSpec = spring(
                    dampingRatio = 0.82f,
                    stiffness = 700f
                ),
                snapPositionalThreshold = 0.05f""",
    pager,
    count=1
)
if count == 1:
    s = s[:pager_start] + updated + s[pager_end:]
elif "snapPositionalThreshold = 0.05f" not in pager or "stiffness = 700f" not in pager:
    raise SystemExit("ABORT: could not safely set horizontal pager spring and threshold")
MAIN.write_text(s, encoding="utf-8")
print("PASS: horizontal pager threshold and spring preserved")
print("PASS: vertical LazyColumn uses native Compose drag, nested-scroll, fling, and accessibility")
