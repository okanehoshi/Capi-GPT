from pathlib import Path

ROOT = Path("app/src/main/java/id/assifa/app")
A, B = ROOT / "ScreensA.kt", ROOT / "ScreensB.kt"
MAIN = ROOT / "MainActivity.kt"

if (ROOT / "ScrollMotion.kt").exists() and "acceleratedListDrag" in A.read_text() and "acceleratedListDrag" in B.read_text() and "snapPositionalThreshold = 0.05f" in MAIN.read_text() and "stiffness = 700f" in MAIN.read_text():
    print("PASS: accelerated scroll profile already applied")
    raise SystemExit(0)

def edit(path, old, new, label):
    s = path.read_text(encoding="utf-8")
    if s.count(old) != 1:
        raise SystemExit(f"ABORT {label}: expected one anchor, found {s.count(old)}")
    path.write_text(s.replace(old, new, 1), encoding="utf-8")
    print("PASS:", label)

def edit_section(path, start, end, old, new, label):
    s = path.read_text(encoding="utf-8")
    a, b = s.find(start), s.find(end)
    if a < 0 or b < 0:
        raise SystemExit(f"ABORT {label}: section not found")
    part = s[a:b]
    if part.count(old) != 1:
        raise SystemExit(f"ABORT {label}: expected one section anchor, found {part.count(old)}")
    path.write_text(s[:a] + part.replace(old, new, 1) + s[b:], encoding="utf-8")
    print("PASS:", label)

(ROOT / "ScrollMotion.kt").write_text("""package id.assifa.app

import androidx.compose.animation.core.AnimationState
import androidx.compose.animation.core.animateDecay
import androidx.compose.animation.rememberSplineBasedDecay
import androidx.compose.foundation.gestures.FlingBehavior
import androidx.compose.foundation.gestures.ScrollScope
import androidx.compose.foundation.lazy.LazyListState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.input.nestedscroll.NestedScrollConnection
import androidx.compose.ui.input.nestedscroll.NestedScrollSource
import androidx.compose.ui.input.nestedscroll.nestedScroll
import kotlin.math.abs

// Amplify only the drag delta that reaches the list, preserving its sign.
private const val DRAG_GAIN = 2.5f
private const val FLING_GAIN = 1.8f

@Composable
fun rememberAcceleratedFlingBehavior(): FlingBehavior {
    val decay = rememberSplineBasedDecay<Float>()
    return remember(decay) {
        object : FlingBehavior {
            override suspend fun ScrollScope.performFling(initialVelocity: Float): Float {
                if (abs(initialVelocity) < 1f) return initialVelocity
                var remainingVelocity = initialVelocity
                var previousValue = 0f
                AnimationState(initialValue = 0f, initialVelocity = initialVelocity * FLING_GAIN)
                    .animateDecay(decay) {
                        val delta = value - previousValue
                        previousValue = value
                        val consumed = scrollBy(delta)
                        remainingVelocity = velocity
                        if (abs(delta - consumed) > 0.5f) cancelAnimation()
                    }
                return remainingVelocity
            }
        }
    }
}

@Composable
fun Modifier.acceleratedListDrag(state: LazyListState): Modifier {
    val connection = remember(state) {
        object : NestedScrollConnection {
            override fun onPreScroll(available: Offset, source: NestedScrollSource): Offset {
                if (source != NestedScrollSource.Drag || abs(available.y) < 0.01f) return Offset.Zero
                // Consume the additional same-direction distance before the list
                // handles the original delta. This avoids post-scroll feedback.
                val extra = state.dispatchRawDelta(available.y * (DRAG_GAIN - 1f))
                return Offset(x = 0f, y = extra)
            }
        }
    }
    return this.nestedScroll(connection)
}
""", encoding="utf-8")
print("PASS: native accelerated drag and spline-decay engine")

for p in (A, B):
    s = p.read_text(encoding="utf-8")
    imp = "import androidx.compose.foundation.lazy.rememberLazyListState\n"
    if imp not in s:
        s = s.replace("import androidx.compose.foundation.lazy.LazyColumn\n", "import androidx.compose.foundation.lazy.LazyColumn\n" + imp, 1)
    while s.count(imp) > 1:
        i = s.rfind(imp)
        s = s[:i] + s[i + len(imp):]
    p.write_text(s, encoding="utf-8")

edit(A, "    BackHandler(enabled = picked.isNotEmpty()) { picked = emptySet() }\n\n    Column(Modifier.fillMaxSize()) {", "    BackHandler(enabled = picked.isNotEmpty()) { picked = emptySet() }\n    val scrollState = rememberLazyListState()\n\n    Column(Modifier.fillMaxSize()) {", "Aturan list state")
edit(A, "        LazyColumn(\n            Modifier.fillMaxSize(),", "        LazyColumn(\n            modifier = Modifier.fillMaxSize().acceleratedListDrag(scrollState),\n            state = scrollState,\n            flingBehavior = rememberAcceleratedFlingBehavior(),", "Aturan accelerated scrolling")
edit(A, "    val today = todayIndex()\n    LazyColumn(\n        Modifier.fillMaxSize().padding(horizontal = 16.dp),", "    val today = todayIndex()\n    val scrollState = rememberLazyListState()\n    LazyColumn(\n        modifier = Modifier.fillMaxSize().padding(horizontal = 16.dp).acceleratedListDrag(scrollState),\n        state = scrollState,\n        flingBehavior = rememberAcceleratedFlingBehavior(),", "Jadwal accelerated scrolling")
edit(A, "    val ctx = LocalContext.current\n\n    Box(Modifier.fillMaxSize()) {", "    val ctx = LocalContext.current\n    val scrollState = rememberLazyListState()\n\n    Box(Modifier.fillMaxSize()) {", "Day detail list state")
edit(A, "            LazyColumn(\n                Modifier.fillMaxSize(),", "            LazyColumn(\n                modifier = Modifier.fillMaxSize().acceleratedListDrag(scrollState),\n                state = scrollState,\n                flingBehavior = rememberAcceleratedFlingBehavior(),", "Day detail accelerated scrolling")

edit(B, "    var showAdd by remember { mutableStateOf(false) }\n    BackHandler(enabled = picked.isNotEmpty()) { picked = emptySet() }\n\n    Column(Modifier.fillMaxSize()) {\n        Header(\"Stop\")", "    var showAdd by remember { mutableStateOf(false) }\n    val scrollState = rememberLazyListState()\n    BackHandler(enabled = picked.isNotEmpty()) { picked = emptySet() }\n\n    Column(Modifier.fillMaxSize()) {\n        Header(\"Stop\")", "Stop list state")
edit_section(B, "fun StopScreen()", "fun PengaturanScreen(", "        LazyColumn(\n            Modifier.fillMaxSize(),\n            contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = 4.dp, bottom = 24.dp),", "        LazyColumn(\n            modifier = Modifier.fillMaxSize().acceleratedListDrag(scrollState),\n            state = scrollState,\n            flingBehavior = rememberAcceleratedFlingBehavior(),\n            contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = 4.dp, bottom = 24.dp),", "Stop accelerated scrolling")
edit(B, "    var toDelete by remember { mutableStateOf<CustomTone?>(null) }\n\n    LazyColumn(\n        Modifier.fillMaxSize().padding(horizontal = 16.dp),", "    var toDelete by remember { mutableStateOf<CustomTone?>(null) }\n    val scrollState = rememberLazyListState()\n\n    LazyColumn(\n        modifier = Modifier.fillMaxSize().padding(horizontal = 16.dp).acceleratedListDrag(scrollState),\n        state = scrollState,\n        flingBehavior = rememberAcceleratedFlingBehavior(),", "Settings accelerated scrolling")
edit(B, "fun DiluarAturanScreen(onBack: () -> Unit) {\n    val s = Repo.state\n    var picked by remember { mutableStateOf(setOf<String>()) }\n    var showAdd by remember { mutableStateOf(false) }\n    BackHandler", "fun DiluarAturanScreen(onBack: () -> Unit) {\n    val s = Repo.state\n    var picked by remember { mutableStateOf(setOf<String>()) }\n    var showAdd by remember { mutableStateOf(false) }\n    val scrollState = rememberLazyListState()\n    BackHandler", "Fallback list state")
edit_section(B, "fun DiluarAturanScreen(", "fun UjiScreen(", "        LazyColumn(\n            Modifier.fillMaxSize(),\n            contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = 4.dp, bottom = 24.dp),", "        LazyColumn(\n            modifier = Modifier.fillMaxSize().acceleratedListDrag(scrollState),\n            state = scrollState,\n            flingBehavior = rememberAcceleratedFlingBehavior(),\n            contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = 4.dp, bottom = 24.dp),", "Fallback accelerated scrolling")
edit(B, "        LazyColumn(\n            Modifier.weight(1f).fillMaxWidth(),\n            state = listState,", "        LazyColumn(\n            modifier = Modifier.weight(1f).fillMaxWidth().acceleratedListDrag(listState),\n            state = listState,\n            flingBehavior = rememberAcceleratedFlingBehavior(),", "Test chat accelerated scrolling")

s = MAIN.read_text(encoding="utf-8")
# Earlier UI stages can leave either a tween or a spring and can use different
# threshold values (0.14f, 0.10f, etc.). Match the actual pager block rather
# than assuming one exact value from a previous stage.
pager_start = s.find("flingBehavior = PagerDefaults.flingBehavior(")
pager_end = s.find("beyondBoundsPageCount", pager_start)
if pager_start < 0 or pager_end < 0:
    raise SystemExit("ABORT: HorizontalPager flingBehavior section not found")
pager = s[pager_start:pager_end]

import re
pattern = r"snapAnimationSpec\s*=\s*(?:tween|spring)\([\s\S]*?\),\s*snapPositionalThreshold\s*=\s*[0-9.]+f"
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
if count != 1:
    if "snapPositionalThreshold = 0.05f" in pager and "stiffness = 700f" in pager:
        print("PASS: horizontal pager sensitivity already applied")
    else:
        raise SystemExit("ABORT: could not safely identify snap animation and threshold inside HorizontalPager")
else:
    s = s[:pager_start] + updated + s[pager_end:]
MAIN.write_text(s, encoding="utf-8")
print("PASS: horizontal pager threshold 0.05 and high-response spring")
