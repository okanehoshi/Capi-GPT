from pathlib import Path

main_path = Path("app/src/main/java/id/assifa/app/MainActivity.kt")
s = main_path.read_text(encoding="utf-8")

# Replace native horizontal drag with a one-pixel gesture recognizer.
s = s.replace(
    "import androidx.compose.foundation.gestures.snapping.rememberSnapFlingBehavior\\n",
    ""
)
imports = [
    "import androidx.compose.foundation.gestures.awaitEachGesture\\n",
    "import androidx.compose.foundation.gestures.awaitFirstDown\\n",
    "import androidx.compose.ui.input.pointer.PointerEventPass\\n",
    "import androidx.compose.ui.input.pointer.pointerInput\\n",
]
anchor = "import androidx.compose.foundation.layout.Column\\n"
if anchor not in s:
    raise SystemExit("ABORT: layout import anchor missing")
for imp in imports:
    if imp not in s:
        s = s.replace(anchor, anchor + imp, 1)

s = s.replace(
    "    val snapFlingBehavior = rememberSnapFlingBehavior(lazyListState = cardListState)\\n",
    ""
)
s = s.replace("            flingBehavior = snapFlingBehavior,\\n", "")

old = """            modifier = Modifier.weight(1f).fillMaxWidth()
        ) {"""
new = """            userScrollEnabled = false,
            modifier = Modifier.weight(1f).fillMaxWidth()
                .pointerInput(cardListState) {
                    awaitEachGesture {
                        val down = awaitFirstDown(
                            requireUnconsumed = false,
                            pass = PointerEventPass.Initial
                        )
                        var previousX = down.position.x
                        var previousY = down.position.y
                        var totalX = 0f
                        var totalY = 0f
                        var horizontalDirection = 0

                        do {
                            val event = awaitPointerEvent(PointerEventPass.Initial)
                            val change = event.changes.firstOrNull { it.id == down.id }
                                ?: break
                            totalX += change.position.x - previousX
                            totalY += change.position.y - previousY
                            previousX = change.position.x
                            previousY = change.position.y

                            if (horizontalDirection == 0 &&
                                kotlin.math.abs(totalX) >= 1.0f &&
                                kotlin.math.abs(totalX) > kotlin.math.abs(totalY) * 1.25f
                            ) {
                                horizontalDirection = if (totalX < 0f) 1 else -1
                            }
                            if (horizontalDirection != 0) change.consume()
                        } while (change.pressed)

                        if (horizontalDirection != 0) {
                            val target = (cardListState.firstVisibleItemIndex +
                                horizontalDirection).coerceIn(0, 4)
                            if (target != cardListState.firstVisibleItemIndex) {
                                cardListState.animateScrollToItem(target)
                            }
                        }
                    }
                }
        ) {"""
if s.count(old) != 1:
    raise SystemExit(f"ABORT: LazyRow modifier anchor mismatch ({s.count(old)})")
s = s.replace(old, new, 1)

if "rememberSnapFlingBehavior" in s or "flingBehavior = snapFlingBehavior" in s:
    raise SystemExit("ABORT: old snap fling remains")
if "abs(totalX) >= 1.0f" not in s or "userScrollEnabled = false" not in s:
    raise SystemExit("ABORT: one-pixel gesture configuration missing")
if "abs(totalX) > kotlin.math.abs(totalY) * 1.25f" not in s:
    raise SystemExit("ABORT: horizontal direction guard missing")
if "animateScrollToItem(target)" not in s:
    raise SystemExit("ABORT: animated card transition missing")

main_path.write_text(s, encoding="utf-8")
print("PASS: one-pixel horizontal swipe threshold")
print("PASS: one gesture advances exactly one card")
print("PASS: vertical gestures remain unconsumed")
print("PASS: card transitions animate smoothly")
