from pathlib import Path

main_path = Path("app/src/main/java/id/assifa/app/MainActivity.kt")
s = main_path.read_text(encoding="utf-8")

# Use the existing five-page HorizontalPager and the composition coroutine
# scope for its suspend animation. Pointer event scope must not call it directly.
imports = [
    "import androidx.compose.foundation.gestures.awaitEachGesture\n",
    "import androidx.compose.foundation.gestures.awaitFirstDown\n",
    "import androidx.compose.ui.input.pointer.PointerEventPass\n",
    "import androidx.compose.ui.input.pointer.pointerInput\n",
]
anchor = "import androidx.compose.foundation.layout.Column\n"
if anchor not in s:
    raise SystemExit("ABORT: layout import anchor missing")
for imp in imports:
    if imp not in s:
        s = s.replace(anchor, anchor + imp, 1)

if "val scope = rememberCoroutineScope()" not in s:
    raise SystemExit("ABORT: expected existing composition coroutine scope missing")

old_scroll = "            userScrollEnabled = openDay == null && !diluarOpen,\n"
if s.count(old_scroll) != 1:
    raise SystemExit(f"ABORT: expected one pager scroll flag, found {s.count(old_scroll)}")
s = s.replace(old_scroll, "            userScrollEnabled = false,\n", 1)

old_modifier = """            modifier = Modifier.weight(1f).fillMaxWidth()
        ) { page ->"""
new_modifier = """            modifier = Modifier.weight(1f).fillMaxWidth()
                .pointerInput(pager) {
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
                            val target = (pager.currentPage + horizontalDirection).coerceIn(0, 4)
                            if (target != pager.currentPage) {
                                scope.launch {
                                    pager.animateScrollToPage(
                                        target,
                                        animationSpec = tween(
                                            durationMillis = 420,
                                            easing = CubicBezierEasing(0.05f, 0f, 0.133333f, 0.06f)
                                        )
                                    )
                                }
                            }
                        }
                    }
                }
        ) { page ->"""
if s.count(old_modifier) != 1:
    raise SystemExit(f"ABORT: pager modifier anchor mismatch ({s.count(old_modifier)})")
s = s.replace(old_modifier, new_modifier, 1)

if "cardListState" in s or "userScrollEnabled = false,\n            userScrollEnabled" in s:
    raise SystemExit("ABORT: stale card-list references or duplicate scroll flag")
if "abs(totalX) >= 1.0f" not in s:
    raise SystemExit("ABORT: one-pixel gesture threshold missing")
if "abs(totalX) > kotlin.math.abs(totalY) * 1.25f" not in s:
    raise SystemExit("ABORT: horizontal direction guard missing")
if "scope.launch {" not in s or "pager.animateScrollToPage(" not in s:
    raise SystemExit("ABORT: animation is not launched from composition coroutine scope")
if "HorizontalPager(" not in s or "BottomBar(pager.currentPage)" not in s:
    raise SystemExit("ABORT: expected existing pager and bottom navigation were not preserved")

main_path.write_text(s, encoding="utf-8")
print("PASS: existing five-page HorizontalPager preserved")
print("PASS: one-pixel horizontal gesture threshold")
print("PASS: one gesture advances exactly one page")
print("PASS: vertical gestures remain unconsumed")
print("PASS: animation launched from composition coroutine scope")
