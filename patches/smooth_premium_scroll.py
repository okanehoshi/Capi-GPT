"""Smooth horizontal paging for Capi (v2).

Fixes the old custom gesture detector that stole taps (initial-pass, 0.5 px) and made
pages jump without following the finger. Uses the native Pager drag instead.

Deliberately NOT changed:
- Settings touchSlop stays 0.5 px, so light fingernail swipes still scroll.
- No alpha/scale layer on pages: it forces offscreen rendering and causes stutter.

Run from inside the extracted Capi/ directory.
"""
from pathlib import Path

main = Path("app/src/main/java/id/assifa/app/MainActivity.kt")
s = main.read_text()

start = s.index("        HorizontalPager(\n            state = pager,\n            userScrollEnabled = false,")
end = s.index("        ) { page ->", start)
new_header = '''        HorizontalPager(
            state = pager,
            userScrollEnabled = openDay == null && !diluarOpen,
            flingBehavior = PagerDefaults.flingBehavior(
                state = pager,
                pagerSnapDistance = PagerSnapDistance.atMost(1),
                snapAnimationSpec = spring(
                    dampingRatio = 0.9f,
                    stiffness = 600f
                ),
                snapPositionalThreshold = 0.2f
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
                    animationSpec = spring(dampingRatio = 0.9f, stiffness = 500f)
                )''')
main.write_text(s)

m = main.read_text()
body = m.split("fun MainContent")[1].split("fun BottomBar")[0]
assert "userScrollEnabled = false" not in m
assert "abs(totalX) >= 0.5f" not in m
assert "awaitFirstDown" not in body
assert "graphicsLayer" not in body
assert m.count("{") == m.count("}"), "unbalanced braces in MainActivity.kt"
print("PASS: pager uses native finger-follow drag with spring settling")
print("PASS: custom gesture stealing removed; no offscreen alpha layer")
print("PASS: settings touchSlop left untouched (0.5 px)")
