from pathlib import Path
import re

ROOT = Path("app/src/main/java/id/assifa/app")

def edit(path, old, new, label):
    p = ROOT / path
    source = p.read_text(encoding="utf-8")
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"ABORT: expected exactly one anchor for {label}, found {count}")
    p.write_text(source.replace(old, new, 1), encoding="utf-8")
    print("Updated:", label)

# Restore Compose's native pager gesture/fling pipeline. The previous custom
# pointerInput controller bypassed Pager's normal drag, nested-scroll and fling
# coordination, making the swipe feel detached and potentially stuttery.
edit(
    "MainActivity.kt",
    """            userScrollEnabled = false,
            beyondBoundsPageCount = 1,
            modifier = Modifier.weight(1f).fillMaxWidth()
                .samsungHorizontalPagerGestures(pager, openDay == null && !diluarOpen)""",
    """            userScrollEnabled = openDay == null && !diluarOpen,
            flingBehavior = PagerDefaults.flingBehavior(
                state = pager,
                pagerSnapDistance = PagerSnapDistance.atMost(1),
                snapAnimationSpec = spring(
                    dampingRatio = 0.86f,
                    stiffness = 450f
                )
            ),
            beyondBoundsPageCount = 1,
            modifier = Modifier.weight(1f).fillMaxWidth()""",
    "native horizontal pager drag and spring settling"
)

# The native pager already follows the finger continuously. Keep only the
# subtle low-cost parallax layer; remove the previous aggressive custom easing
# from bottom-tab navigation and use a damped spring instead.
edit(
    "MainActivity.kt",
    """                    animationSpec = tween(
                        durationMillis = 420,
                        easing = CubicBezierEasing(0.05f, 0f, 0.133333f, 0.06f)
                    )""",
    """                    animationSpec = spring(
                        dampingRatio = 0.86f,
                        stiffness = 450f
                    )""",
    "spring-based bottom-tab navigation"
)

p = ROOT / "MainActivity.kt"
s = p.read_text(encoding="utf-8")
s = s.replace("import androidx.compose.animation.core.CubicBezierEasing\n", "")
s = s.replace("import androidx.compose.animation.core.tween\n", "")
p.write_text(s, encoding="utf-8")

# Restore LazyColumn's native scroll + nested-scroll + velocity tracking.
# Keep each existing LazyListState so list position and screen state are retained.
for filename in ("ScreensA.kt", "ScreensB.kt"):
    p = ROOT / filename
    s = p.read_text(encoding="utf-8")
    s, gesture_count = re.subn(r"\.samsungVerticalGestures\(samsungScrollState\d+\)", "", s)
    if gesture_count == 0:
        raise SystemExit(f"ABORT: no custom vertical gesture hooks found in {filename}")
    s, disabled_count = re.subn(r"(?m)^(\s*)userScrollEnabled = false,", r"\1userScrollEnabled = true,", s)
    expected_disabled = gesture_count + (1 if filename == "ScreensB.kt" else 0)
    if disabled_count != expected_disabled:
        raise SystemExit(
            f"ABORT: {filename}: expected {expected_disabled} disabled LazyColumn "
            f"scroll flags for {gesture_count} gesture hooks, found {disabled_count}"
        )
    p.write_text(s, encoding="utf-8")
    print(f"Restored native LazyColumn scrolling in {filename}: {gesture_count} lists")

# The message-test list uses a shared listState rather than samsungScrollStateN.
p = ROOT / "ScreensB.kt"
s = p.read_text(encoding="utf-8")
old = "modifier = (Modifier.weight(1f).fillMaxWidth()).samsungVerticalGestures(listState),\n            userScrollEnabled = true,"
new = "modifier = Modifier.weight(1f).fillMaxWidth(),\n            userScrollEnabled = true,"
if s.count(old) != 1:
    raise SystemExit("ABORT: message-test list gesture anchor not found exactly once")
p.write_text(s.replace(old, new, 1), encoding="utf-8")
print("Restored native scrolling for message-test list")

# Keep the time wheel's center snapping, but let LazyColumn handle touch and
# velocity natively. This preserves its existing accessibility semantics.
p = ROOT / "Ui.kt"
s = p.read_text(encoding="utf-8")
old = """            userScrollEnabled = false,
            modifier = Modifier.fillMaxSize().samsungVerticalGestures(state, snapToCenter = true)"""
new = """            userScrollEnabled = true,
            flingBehavior = rememberSnapFlingBehavior(state),
            modifier = Modifier.fillMaxSize()"""
if s.count(old) != 1:
    raise SystemExit("ABORT: time-wheel gesture anchor not found exactly once")
p.write_text(s.replace(old, new, 1), encoding="utf-8")
print("Restored native snap-fling for time wheel")

# Static safety checks: no custom gesture hook may remain on a screen.
for filename in ("MainActivity.kt", "ScreensA.kt", "ScreensB.kt", "Ui.kt"):
    source = (ROOT / filename).read_text(encoding="utf-8")
    if "samsungVerticalGestures(" in source or "samsungHorizontalPagerGestures(" in source:
        raise SystemExit(f"ABORT: custom gesture hook remains in {filename}")
print("PASS: native Compose gesture pipeline restored; accessibility/list state retained")
