"""Smooth, premium-feeling scrolling for Capi.

Root causes fixed:
1. Pager had userScrollEnabled=false plus a custom pointerInput on the Initial pass
   that consumed events after 0.5 px. Taps were stolen and turned into page jumps,
   and the page never followed the finger.
2. Settings list overrode touchSlop to 0.5 px, so tiny finger jitter became a drag.
3. Page-change animation used a partial Material easing curve (very sluggish start).

Run from inside the extracted Capi/ directory.
"""
import re
from pathlib import Path

base = Path("app/src/main/java/id/assifa/app")
main = base / "MainActivity.kt"
sb = base / "ScreensB.kt"

s = main.read_text()

# --- 1. Replace the HorizontalPager header (custom gesture block) with native, spring-driven pager
start = s.index("        HorizontalPager(\n            state = pager,\n            userScrollEnabled = false,")
end = s.index("        ) { page ->", start)
new_header = '''        HorizontalPager(
            state = pager,
            userScrollEnabled = openDay == null && !diluarOpen,
            flingBehavior = PagerDefaults.flingBehavior(
                state = pager,
                pagerSnapDistance = PagerSnapDistance.atMost(1),
                snapAnimationSpec = spring(
                    dampingRatio = 0.88f,
                    stiffness = 380f
                ),
                snapPositionalThreshold = 0.22f
            ),
            beyondBoundsPageCount = 1,
            modifier = Modifier.weight(1f).fillMaxWidth()
'''
s = s[:start] + new_header + s[end:]

# --- 2. Per-frame page depth in the draw phase only (no recomposition)
old_box = "            Box(Modifier.fillMaxSize()) {\n            when (page) {"
if s.count(old_box) != 1:
    raise SystemExit(f"ABORT: page Box anchor mismatch ({s.count(old_box)})")
new_box = '''            Box(
                Modifier.fillMaxSize().graphicsLayer {
                    val distance = kotlin.math.abs(
                        (pager.currentPage - page) + pager.currentPageOffsetFraction
                    ).coerceIn(0f, 1f)
                    alpha = 1f - 0.22f * distance
                    val sc = 1f - 0.035f * distance
                    scaleX = sc
                    scaleY = sc
                }
            ) {
            when (page) {'''
s = s.replace(old_box, new_box)

# --- 3. Bottom-bar tap uses the same spring feel
old_nav = '''                pager.animateScrollToPage(
                    it,
                    animationSpec = tween(
                        durationMillis = 420,
                        easing = CubicBezierEasing(0.05f, 0f, 0.133333f, 0.06f)
                    )
                )'''
if s.count(old_nav) != 1:
    raise SystemExit(f"ABORT: bottom bar animation anchor mismatch ({s.count(old_nav)})")
s = s.replace(old_nav, '''                pager.animateScrollToPage(
                    it,
                    animationSpec = spring(dampingRatio = 0.9f, stiffness = 320f)
                )''')

if "import androidx.compose.ui.graphics.graphicsLayer" not in s:
    s = s.replace("import androidx.compose.ui.Modifier\n",
                  "import androidx.compose.ui.Modifier\nimport androidx.compose.ui.graphics.graphicsLayer\n", 1)
main.write_text(s)

# --- 4. Stop overriding touchSlop with 0.5 px: use the device's own value
t = sb.read_text()
if t.count("override val touchSlop: Float = 0.5f") != 1:
    raise SystemExit("ABORT: touchSlop override anchor mismatch")
t = t.replace("override val touchSlop: Float = 0.5f",
              "override val touchSlop: Float = baseViewConfiguration.touchSlop")
sb.write_text(t)

# --- checks
m = main.read_text()
assert "userScrollEnabled = false" not in m
assert "abs(totalX) >= 0.5f" not in m
assert "awaitFirstDown" not in m.split("fun MainContent")[1].split("fun BottomBar")[0]
assert m.count("{") == m.count("}"), "unbalanced braces in MainActivity.kt"
assert "touchSlop: Float = 0.5f" not in sb.read_text()
print("PASS: pager uses native finger-follow drag with spring settling")
print("PASS: custom 0.5 px gesture stealing removed")
print("PASS: touchSlop restored to device default")
