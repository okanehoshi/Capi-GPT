from pathlib import Path
import re

def replace_once(path, old, new, label):
    p = Path(path)
    s = p.read_text(encoding="utf-8")
    if old not in s:
        raise SystemExit("Target not found: " + label)
    p.write_text(s.replace(old, new, 1), encoding="utf-8")
    print("Updated:", label)

# A dedicated One UI-style gesture controller: the pager no longer accepts
# Compose's built-in touch/fling recognizer. Finger movement is dispatched
# directly to PagerState, then settled with the Samsung launch curve.
main = Path("app/src/main/java/id/assifa/app/MainActivity.kt")
s = main.read_text(encoding="utf-8")
replace_once(
    str(main),
    "import androidx.compose.foundation.pager.HorizontalPager\n",
    "import androidx.compose.foundation.pager.HorizontalPager\nimport androidx.compose.foundation.gestures.detectHorizontalDragGestures\nimport androidx.compose.ui.input.pointer.pointerInput\n",
    "custom horizontal gesture imports"
)
s = main.read_text(encoding="utf-8")
s, count = re.subn(
    r"            flingBehavior = PagerDefaults\.flingBehavior\(\n.*?            \),\n",
    "",
    s,
    count=1,
    flags=re.S
)
if count != 1:
    raise SystemExit("Target not found: remove built-in pager fling engine")
s = re.sub(
    r"userScrollEnabled = false,\n\s*snapPositionalThreshold = 0\.14f\n\s*\),",
    "userScrollEnabled = false,",
    s,
    count=1
)
s = s.replace(
    "userScrollEnabled = openDay == null && !diluarOpen,",
    "userScrollEnabled = false,"
    , 1
)
s = s.replace(
    "modifier = Modifier.weight(1f).fillMaxWidth()",
    """modifier = Modifier.weight(1f).fillMaxWidth().pointerInput(pager, openDay, diluarOpen) {
                var dragStartPage = pager.currentPage
                var totalDrag = 0f
                detectHorizontalDragGestures(
                    onDragStart = {
                        dragStartPage = pager.currentPage
                        totalDrag = 0f
                    },
                    onHorizontalDrag = { change, dragAmount ->
                        if (openDay == null && !diluarOpen) {
                            totalDrag += dragAmount
                            pager.dispatchRawDelta(-dragAmount)
                            change.consume()
                        }
                    },
                    onDragEnd = {
                        val threshold = size.width * 0.18f
                        val target = when {
                            totalDrag <= -threshold -> (dragStartPage + 1).coerceAtMost(4)
                            totalDrag >= threshold -> (dragStartPage - 1).coerceAtLeast(0)
                            else -> dragStartPage
                        }
                        scope.launch {
                            pager.animateScrollToPage(
                                target,
                                animationSpec = tween(
                                    durationMillis = 390,
                                    easing = CubicBezierEasing(0.05f, 0f, 0.133333f, 0.06f)
                                )
                            )
                        }
                    },
                    onDragCancel = {
                        scope.launch {
                            pager.animateScrollToPage(
                                dragStartPage,
                                animationSpec = tween(
                                    durationMillis = 300,
                                    easing = CubicBezierEasing(0.05f, 0f, 0.133333f, 0.06f)
                                )
                            )
                        }
                    }
                )
            }""",
    1
)
main.write_text(s, encoding="utf-8")
print("Updated: replace built-in pager touch/fling with direct finger tracking and One UI settle")

# Install Android's OverScroller as the list fling engine. LazyColumn keeps its
# native Compose drag and semantics for TalkBack; only the inertial phase is
# replaced, preserving accessibility scrolling and child click handling.
motion = Path("app/src/main/java/id/assifa/app/SamsungMotion.kt")
motion.write_text("""package id.assifa.app

import android.content.Context
import android.widget.OverScroller
import androidx.compose.foundation.gestures.FlingBehavior
import androidx.compose.foundation.gestures.ScrollScope
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.Velocity
import androidx.compose.runtime.withFrameNanos
import kotlin.math.abs
import kotlin.math.sign

@Composable
fun rememberSamsungOverScrollerFlingBehavior(): FlingBehavior {
    val context = LocalContext.current
    return remember(context) { SamsungOverScrollerFlingBehavior(context) }
}

private class SamsungOverScrollerFlingBehavior(context: Context) : FlingBehavior {
    private val appContext = context.applicationContext

    override suspend fun ScrollScope.performFling(initialVelocity: Float): Float {
        if (abs(initialVelocity) < 40f) return 0f

        val scroller = OverScroller(appContext)
        val startVelocity = initialVelocity.toInt()
        scroller.fling(
            0, 0, 0, startVelocity,
            0, 0, Int.MIN_VALUE / 4, Int.MAX_VALUE / 4
        )

        var previousY = 0
        var remainingVelocity = initialVelocity
        while (scroller.computeScrollOffset()) {
            withFrameNanos { }
            val currentY = scroller.currY
            val delta = (currentY - previousY).toFloat()
            previousY = currentY
            if (abs(delta) > 0.01f) {
                val consumed = scrollBy(delta)
                if (abs(consumed - delta) > 0.5f) {
                    scroller.forceFinished(true)
                    return 0f
                }
            }
            remainingVelocity = scroller.currVelocity * sign(initialVelocity)
        }
        return if (scroller.isFinished) 0f else remainingVelocity
    }
}
""", encoding="utf-8")
print("Created: Android OverScroller-backed inertial scrolling engine")

# Route all ordinary vertical lists through the new OverScroller fling profile.
for name in ("ScreensA.kt", "ScreensB.kt"):
    p = Path("app/src/main/java/id/assifa/app") / name
    s = p.read_text(encoding="utf-8")
    s, count = re.subn(
        r"(?m)^(\\s*)flingBehavior = rememberSamsungOverScrollerFlingBehavior\\(\\),\\n(\\s*)Modifier\\.",
        lambda m: m.group(2) + "modifier = Modifier.",
        s
    )
    if count == 0:
        raise SystemExit("No inserted fling arguments found in " + name)
    s, positioned = re.subn(
        r"(?m)^(\\s*)modifier = (Modifier\\.[^\\n]*),\\n",
        lambda m: m.group(0) + m.group(1) + "flingBehavior = rememberSamsungOverScrollerFlingBehavior(),\\n",
        s
    )
    if positioned != count:
        raise SystemExit("Could not normalize LazyColumn arguments in " + name)
    p.write_text(s, encoding="utf-8")
    print(f"Updated: {count} vertical lists in {name}")

print("Samsung-style gesture engine replacement applied.")
