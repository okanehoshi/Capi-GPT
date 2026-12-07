from pathlib import Path
import re

root = Path("app/src/main/java/id/assifa/app")

# Replace the previous pager gesture detector with the new raw-touch controller.
p = root / "MainActivity.kt"
s = p.read_text(encoding="utf-8")
pat = r"            modifier = Modifier\.weight\(1f\)\.fillMaxWidth\(\)\.pointerInput\(pager, openDay, diluarOpen\) \{.*?\n            \}\n        \) \{ page ->"
rep = """            modifier = Modifier.weight(1f).fillMaxWidth()
                .samsungHorizontalPagerGestures(pager, openDay == null && !diluarOpen)
        ) { page ->"""
s, n = re.subn(pat, rep, s, count=1, flags=re.S)
if n != 1:
    raise SystemExit("Old pager gesture block not found")
s = s.replace("import androidx.compose.foundation.gestures.detectHorizontalDragGestures\n", "")
s = s.replace("import androidx.compose.ui.input.pointer.pointerInput\n", "")
p.write_text(s, encoding="utf-8")

# Disable built-in LazyColumn touch handling and attach our direct-drag controller.
for filename in ("ScreensA.kt", "ScreensB.kt"):
    p = root / filename
    s = p.read_text(encoding="utf-8")
    if "import androidx.compose.foundation.lazy.rememberLazyListState\n" not in s:
        s = s.replace("import androidx.compose.foundation.lazy.LazyColumn\n",
                      "import androidx.compose.foundation.lazy.LazyColumn\nimport androidx.compose.foundation.lazy.rememberLazyListState\n")
    matches = list(re.finditer(r"(?m)^(\s*)LazyColumn\(\n", s))
    for number, m in reversed(list(enumerate(matches, 1))):
        start = m.start()
        indent = m.group(1)
        op = s.find("(", start)
        depth = 0
        end = None
        for i in range(op, len(s)):
            if s[i] == "(":
                depth += 1
            elif s[i] == ")":
                depth -= 1
                if depth == 0:
                    end = i + 1
                    break
        if end is None:
            raise SystemExit("Unclosed LazyColumn: " + filename)
        chunk = s[start:end]
        mm = re.search(r"(?m)^(\s*)modifier = (.+),\s*$", chunk)
        if not mm:
            raise SystemExit("Missing list modifier: " + filename)
        if re.search(r"(?m)^\s*state = listState\s*,?", chunk):
            state = "listState"
        else:
            state = "samsungScrollState" + str(number)
            declaration = indent + "val " + state + " = rememberLazyListState()\n"
            s = s[:start] + declaration + s[start:]
            start += len(declaration)
            end += len(declaration)
            chunk = s[start:end]
            mm = re.search(r"(?m)^(\s*)modifier = (.+),\s*$", chunk)
        mi = start + mm.start()
        old = mm.group(0)
        pad = mm.group(1)
        expr = mm.group(2)
        new = (pad + "modifier = (" + expr + ").samsungVerticalGestures(" + state + "),\n" +
               ("" if state == "listState" else pad + "state = " + state + ",\n") +
               pad + "userScrollEnabled = false,")
        s = s[:mi] + new + s[mi + len(old):]
        end += len(new) - len(old)
        chunk = s[start:end]
        chunk = re.sub(r"(?m)^\s*flingBehavior = rememberSamsungOverScrollerFlingBehavior\(\),\n", "", chunk)
        s = s[:start] + chunk + s[end:]
    p.write_text(s, encoding="utf-8")

# Apply the same controller to the number wheel while preserving center snapping.
p = root / "Ui.kt"
s = p.read_text(encoding="utf-8")
old = "LazyColumn(state = state, flingBehavior = rememberSnapFlingBehavior(state), modifier = Modifier.fillMaxSize()) {"
new = """LazyColumn(
            state = state,
            userScrollEnabled = false,
            modifier = Modifier.fillMaxSize().samsungVerticalGestures(state, snapToCenter = true)
        ) {"""
if old not in s:
    raise SystemExit("Wheel list target not found")
p.write_text(s.replace(old, new, 1), encoding="utf-8")

motion = """@file:OptIn(androidx.compose.foundation.ExperimentalFoundationApi::class)
package id.assifa.app

import android.widget.OverScroller
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.foundation.lazy.LazyListState
import androidx.compose.foundation.pager.PagerState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.withFrameNanos
import androidx.compose.ui.Modifier
import androidx.compose.ui.input.pointer.PointerEventPass
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.input.pointer.util.VelocityTracker
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalViewConfiguration
import androidx.compose.ui.semantics.CustomAccessibilityAction
import androidx.compose.ui.semantics.customActions
import androidx.compose.ui.semantics.semantics
import kotlinx.coroutines.launch
import kotlin.math.abs

@Composable
fun Modifier.samsungVerticalGestures(state: LazyListState, snapToCenter: Boolean = false): Modifier {
    val context = LocalContext.current.applicationContext
    val scope = rememberCoroutineScope()
    val slop = LocalViewConfiguration.current.touchSlop
    return pointerInput(state, context, slop, snapToCenter) {
        awaitEachGesture {
            val down = awaitFirstDown(requireUnconsumed = false)
            val tracker = VelocityTracker()
            tracker.addPosition(down.uptimeMillis, down.position)
            var lastY = down.position.y
            var dragging = false
            var released = false
            while (!released) {
                val event = awaitPointerEvent(PointerEventPass.Initial)
                val change = event.changes.firstOrNull { it.id == down.id } ?: break
                tracker.addPosition(change.uptimeMillis, change.position)
                val dy = change.position.y - lastY
                if (!dragging && abs(change.position.y - down.position.y) > slop) dragging = true
                if (dragging && abs(dy) > 0f) {
                    state.dispatchRawDelta(-dy)
                    change.consume()
                }
                lastY = change.position.y
                released = !change.pressed
            }
            if (dragging) {
                val velocity = -tracker.calculateVelocity().y
                scope.launch {
                    if (abs(velocity) > 80f) {
                        val scroller = OverScroller(context)
                        scroller.fling(0, 0, 0, velocity.toInt(), 0, 0, Int.MIN_VALUE / 4, Int.MAX_VALUE / 4)
                        var previousY = 0
                        while (scroller.computeScrollOffset()) {
                            withFrameNanos { }
                            val y = scroller.currY
                            val delta = (y - previousY).toFloat()
                            previousY = y
                            if (abs(delta) > 0.01f) {
                                val consumed = state.dispatchRawDelta(delta)
                                if (abs(consumed - delta) > 0.75f) scroller.forceFinished(true)
                            }
                        }
                    }
                    if (snapToCenter) {
                        val info = state.layoutInfo
                        val center = info.viewportSize.height / 2
                        val nearest = info.visibleItemsInfo.minByOrNull { abs(it.offset + it.size / 2 - center) }?.index
                        if (nearest != null) state.animateScrollToItem((nearest - 1).coerceAtLeast(0))
                    }
                }
            }
        }
    }.semantics {
        customActions = listOf(
            CustomAccessibilityAction("Gulir ke bawah") {
                scope.launch { state.animateScrollToItem((state.firstVisibleItemIndex + 5).coerceAtLeast(0)) }
                true
            },
            CustomAccessibilityAction("Gulir ke atas") {
                scope.launch { state.animateScrollToItem((state.firstVisibleItemIndex - 5).coerceAtLeast(0)) }
                true
            }
        )
    }
}

@Composable
fun Modifier.samsungHorizontalPagerGestures(pager: PagerState, enabled: Boolean): Modifier {
    val scope = rememberCoroutineScope()
    val slop = LocalViewConfiguration.current.touchSlop
    return pointerInput(pager, enabled, slop) {
        if (!enabled) return@pointerInput
        awaitEachGesture {
            val down = awaitFirstDown(requireUnconsumed = false)
            val startPage = pager.currentPage
            val tracker = VelocityTracker()
            tracker.addPosition(down.uptimeMillis, down.position)
            var last = down.position
            var dxTotal = 0f
            var dyTotal = 0f
            var dragging = false
            var released = false
            while (!released) {
                val event = awaitPointerEvent(PointerEventPass.Initial)
                val change = event.changes.firstOrNull { it.id == down.id } ?: break
                tracker.addPosition(change.uptimeMillis, change.position)
                val dx = change.position.x - last.x
                val dy = change.position.y - last.y
                dxTotal += dx
                dyTotal += dy
                if (!dragging && abs(dxTotal) > slop && abs(dxTotal) > abs(dyTotal) * 1.15f) dragging = true
                if (dragging) {
                    pager.dispatchRawDelta(-dx)
                    change.consume()
                }
                last = change.position
                released = !change.pressed
                if (!dragging && abs(dyTotal) > slop && abs(dyTotal) > abs(dxTotal)) break
            }
            if (dragging) {
                val vx = tracker.calculateVelocity().x
                val threshold = size.width * 0.19f
                val target = when {
                    dxTotal < -threshold || vx < -950f -> (startPage + 1).coerceAtMost(pager.pageCount - 1)
                    dxTotal > threshold || vx > 950f -> (startPage - 1).coerceAtLeast(0)
                    else -> startPage
                }
                scope.launch {
                    pager.animateScrollToPage(target, animationSpec = androidx.compose.animation.core.tween(
                        durationMillis = 360,
                        easing = androidx.compose.animation.core.CubicBezierEasing(0.22f, 0f, 0f, 1f)
                    ))
                }
            }
        }
    }
}
"""
(root / "SamsungMotion.kt").write_text(motion, encoding="utf-8")
