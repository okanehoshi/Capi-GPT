from pathlib import Path

p = Path("app/src/main/java/id/assifa/app/MainActivity.kt")
s = p.read_text()

for line in [
    "import androidx.compose.foundation.pager.PagerDefaults\n",
    "import androidx.compose.foundation.pager.PagerSnapDistance\n",
    "import androidx.compose.animation.core.spring\n",
]:
    s = s.replace(line, "")

old = """            flingBehavior = PagerDefaults.flingBehavior(
                state = pager,
                pagerSnapDistance = PagerSnapDistance.atMost(1),
                snapAnimationSpec = spring(
                    dampingRatio = 0.82f,
                    stiffness = 380f
                )
            ),
            beyondBoundsPageCount = 1,
"""
if old not in s:
    raise SystemExit("Expected custom pager physics block was not found; refusing to patch an unknown source layout.")

s = s.replace(old, "")
if "flingBehavior = PagerDefaults.flingBehavior" in s or "beyondBoundsPageCount = 1" in s:
    raise SystemExit("Native pager defaults were not fully restored.")

p.write_text(s)
print("Applied native horizontal pager defaults: natural decay/snap, no forced adjacent-page precomposition.")
