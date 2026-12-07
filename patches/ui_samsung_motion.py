from pathlib import Path

def edit(path, old, new, label):
    p = Path(path)
    s = p.read_text(encoding="utf-8")
    if old not in s:
        raise SystemExit("Target not found: " + label)
    p.write_text(s.replace(old, new, 1), encoding="utf-8")
    print("Updated:", label)

# 1) Apply Samsung SystemUI motion curves to page settling and bottom navigation.
main = "app/src/main/java/id/assifa/app/MainActivity.kt"
edit(
    main,
    "import androidx.compose.animation.Crossfade\n",
    "import androidx.compose.animation.Crossfade\nimport androidx.compose.animation.core.CubicBezierEasing\nimport androidx.compose.animation.core.tween\n",
    "Samsung motion curve imports"
)
edit(
    main,
    """snapAnimationSpec = spring(
                    dampingRatio = 0.92f,
                    stiffness = 420f
                ),
                snapPositionalThreshold = 0.18f""",
    """snapAnimationSpec = tween(
                    durationMillis = 420,
                    easing = CubicBezierEasing(0.05f, 0f, 0.133333f, 0.06f)
                ),
                snapPositionalThreshold = 0.14f""",
    "Samsung launch interpolator and responsive short-swipe threshold"
)
# Replace the full-page scale/alpha layers with a lighter translation-only layer.
import re
p = Path(main)
source = p.read_text(encoding="utf-8")
pattern = r"            val pageDistance = kotlin\\.math\\.abs\\(\\(pager\\.currentPage - page\\) \\+ pager\\.currentPageOffsetFraction\\)\\n            Box\\(\\n                Modifier\\.fillMaxSize\\(\\)\\.graphicsLayer \\{\\n                    val distance = pageDistance\\.coerceIn\\(0f, 1f\\)\\n                    alpha = 1f - distance \\* 0\\.10f\\n                    scaleX = 1f - distance \\* 0\\.025f\\n                    scaleY = 1f - distance \\* 0\\.025f\\n                \\}\\n            \\)"
replacement = """            val signedPageOffset = (pager.currentPage - page) + pager.currentPageOffsetFraction
            Box(
                Modifier.fillMaxSize().graphicsLayer {
                    translationX = signedPageOffset * size.width * 0.015f
                }
            )"""
source, count = re.subn(pattern, lambda _: replacement, source, count=1)
if count != 1:
    raise SystemExit("Target not found: lighter finger-follow parallax")
p.write_text(source, encoding="utf-8")
print("Updated: lighter finger-follow parallax to reduce GPU layer work")
edit(
    main,
    "beyondBoundsPageCount = 1,",
    "beyondBoundsPageCount = 0,",
    "avoid composing adjacent full screens while swiping"
)
edit(
    main,
    "animationSpec = spring(dampingRatio = 0.88f, stiffness = 420f)",
    """animationSpec = tween(
                        durationMillis = 420,
                        easing = CubicBezierEasing(0.05f, 0f, 0.133333f, 0.06f)
                    )""",
    "Samsung bottom-tab transition curve"
)

# 2) Translate Samsung's SESL dialog/list-popup motion into Compose enter transitions.
ui = "app/src/main/java/id/assifa/app/Ui.kt"
edit(
    ui,
    "import androidx.compose.runtime.Composable\n",
    """import androidx.compose.runtime.Composable
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.fadeIn
import androidx.compose.animation.scaleIn
import androidx.compose.animation.core.CubicBezierEasing
import androidx.compose.animation.core.tween
""",
    "Compose dialog transition imports"
)

# Reduce expensive real-time elevation layers on every scrolling card.
edit(
    ui,
    """@Composable
fun Modifier.raisedSurface(shape: Shape = RoundedCornerShape(22.dp)): Modifier =
    this.shadow(14.dp, shape, clip = false)
        .clip(shape)
        .background(Brush.linearGradient(listOf(Color(0xFF30264B), P.card)))
        .border(1.dp, Color.White.copy(alpha = 0.075f), shape)""",
    """@Composable
fun Modifier.raisedSurface(shape: Shape = RoundedCornerShape(22.dp)): Modifier =
    this.background(P.card, shape)
        .border(1.dp, Color.White.copy(alpha = 0.075f), shape)""",
    "GPU-light premium card surfaces for smooth list scrolling"
)

edit(
    ui,
    """            animationSpec = spring(dampingRatio = 0.78f, stiffness = 520f),""",
    """            animationSpec = tween(250, easing = CubicBezierEasing(0.22f, 0.25f, 0f, 1f)),""",
    "Samsung elastic menu easing adapted to switch thumb"
)

# Keep the custom switch look, but reduce offscreen shadow rendering on frequently repeated rows.
edit(
    ui,
    ".shadow(5.dp, RoundedCornerShape(21.dp))",
    ".shadow(2.dp, RoundedCornerShape(21.dp))",
    "lighter locked switch elevation"
)
edit(
    ui,
    ".shadow(5.dp, CircleShape)",
    ".shadow(2.dp, CircleShape)",
    "lighter switch track and thumb elevation"
)
edit(
    ui,
    ".shadow(5.dp, CircleShape)",
    ".shadow(2.dp, CircleShape)",
    "lighter remaining switch thumb elevation"
)
edit(
    ui,
    ".shadow(14.dp, RoundedCornerShape(18.dp))",
    ".shadow(4.dp, RoundedCornerShape(18.dp))",
    "lighter plus button elevation"
)
edit(
    ui,
    ".shadow(12.dp, RoundedCornerShape(17.dp))",
    ".shadow(4.dp, RoundedCornerShape(17.dp))",
    "lighter delete button elevation"
)
edit(
    ui,
    ".shadow(if (enabled) 11.dp else 0.dp, RoundedCornerShape(17.dp))",
    ".shadow(if (enabled) 4.dp else 0.dp, RoundedCornerShape(17.dp))",
    "lighter action button elevation"
)
edit(
    ui,
    ".shadow(24.dp, RoundedCornerShape(30.dp))",
    ".shadow(10.dp, RoundedCornerShape(30.dp))",
    "lighter dialog elevation"
)

# Apply Samsung dialog entry: 90% scale to full size with a fast-out-slow-in curve,
# plus the SESL 150 ms fade. The dialog content and TalkBack tree remain unchanged.
edit(
    ui,
    """    Dialog(onDismissRequest = onDismiss, properties = DialogProperties(usePlatformDefaultWidth = false)) {
        Column(""",
    """    Dialog(onDismissRequest = onDismiss, properties = DialogProperties(usePlatformDefaultWidth = false)) {
        AnimatedVisibility(
            visible = true,
            enter = fadeIn(animationSpec = tween(150)) +
                scaleIn(
                    initialScale = 0.90f,
                    animationSpec = tween(350, easing = CubicBezierEasing(0.4f, 0f, 1f, 1f))
                )
        ) {
        Column(""",
    "Samsung SESL dialog enter transition"
)
edit(
    ui,
    """            content = content
        )
    }
}

// ---------- Pemilih angka""",
    """            content = content
        )
        }
    }
}

// ---------- Pemilih angka""",
    "close Samsung dialog visibility wrapper"
)

# 3) Tell LazyColumn its repeated row types, so Compose can reuse item compositions efficiently.
edit(
    "app/src/main/java/id/assifa/app/ScreensA.kt",
    "items(rules, key = { it.id }) { r ->",
    "items(rules, key = { it.id }, contentType = { \"rule-row\" }) { r ->",
    "reusable rule list item type"
)
edit(
    "app/src/main/java/id/assifa/app/ScreensA.kt",
    "items(slots, key = { it.id }) { sl ->",
    "items(slots, key = { it.id }, contentType = { \"schedule-row\" }) { sl ->",
    "reusable schedule list item type"
)
edit(
    "app/src/main/java/id/assifa/app/ScreensB.kt",
    "items(stops, key = { it.id }) { st ->",
    "items(stops, key = { it.id }, contentType = { \"stop-row\" }) { st ->",
    "reusable stop list item type"
)
edit(
    "app/src/main/java/id/assifa/app/ScreensB.kt",
    "items(s.fallbacks, key = { it.id }) { f ->",
    "items(s.fallbacks, key = { it.id }, contentType = { \"fallback-row\" }) { f ->",
    "reusable fallback list item type"
)
edit(
    "app/src/main/java/id/assifa/app/ScreensB.kt",
    "itemsIndexed(msgs) { _, m ->",
    "itemsIndexed(msgs, key = { index, _ -> index }, contentType = { _, _ -> \"chat-bubble\" }) { _, m ->",
    "stable chat message identity and reusable bubble type"
)
edit(
    ui,
    "items(total) { i ->",
    "items(total, key = { it }, contentType = { \"wheel-number\" }) { i ->",
    "reusable wheel picker item type"
)

print("Samsung UI motion translation and scrolling performance updates applied.")
