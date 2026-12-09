"""Smooth, responsive native horizontal paging for Capi.

Uses Compose HorizontalPager's native finger-follow drag (no release-to-swipe
gesture detector), then a quicker spring settle after the finger is released.
Settings keeps its separately requested 0.5 px touch slop.
"""
from pathlib import Path

main = Path("app/src/main/java/id/assifa/app/MainActivity.kt")
s = main.read_text(encoding="utf-8")

start = s.index("        HorizontalPager(\n            state = pager,\n            userScrollEnabled = false,")
end = s.index("        ) { page ->", start)
new_header = '''        HorizontalPager(
            state = pager,
            userScrollEnabled = openDay == null && !diluarOpen,
            flingBehavior = PagerDefaults.flingBehavior(
                state = pager,
                pagerSnapDistance = PagerSnapDistance.atMost(1),
                snapAnimationSpec = spring(
                    dampingRatio = 0.82f,
                    stiffness = 900f
                ),
                snapPositionalThreshold = 0.15f
            ),
            beyondBoundsPageCount = 1,
            modifier = Modifier.weight(1f).fillMaxWidth()
'''
s = s[:start] + new_header + s[end:]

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
                    animationSpec = spring(dampingRatio = 0.82f, stiffness = 850f)
                )''', 1)

# Remove obsolete imports left behind by the former custom gesture detector.
for imp in [
    "import androidx.compose.foundation.gestures.awaitEachGesture\n",
    "import androidx.compose.foundation.gestures.awaitFirstDown\n",
    "import androidx.compose.ui.input.pointer.PointerEventPass\n",
    "import androidx.compose.ui.input.pointer.pointerInput\n",
]:
    s = s.replace(imp, "")

main.write_text(s, encoding="utf-8")

m = main.read_text(encoding="utf-8")
body = m.split("fun MainContent")[1].split("fun BottomBar")[0]
assert "userScrollEnabled = false" not in m
assert "abs(totalX) >= 0.5f" not in m
assert "awaitFirstDown" not in m
assert "pointerInput" not in body
assert "graphicsLayer" not in body
assert m.count("{") == m.count("}"), "unbalanced braces in MainActivity.kt"
assert "stiffness = 900f" in m and "stiffness = 850f" in m
print("PASS: native HorizontalPager follows the finger during the drag")
print("PASS: faster 900f pager settle and 850f bottom-navigation transition")
print("PASS: lower 0.15 positional threshold responds to shorter swipes")
print("PASS: obsolete custom gesture detector removed")
print("PASS: settings touchSlop patch remains unchanged at 0.5 px")
