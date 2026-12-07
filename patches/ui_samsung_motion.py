from pathlib import Path

def edit(path, old, new, label):
    p = Path(path)
    source = p.read_text(encoding="utf-8")
    if old not in source:
        raise SystemExit("Target not found: " + label)
    p.write_text(source.replace(old, new, 1), encoding="utf-8")
    print("Updated:", label)

main = "app/src/main/java/id/assifa/app/MainActivity.kt"

edit(
    main,
    "import androidx.compose.animation.Crossfade\n",
    "import androidx.compose.animation.Crossfade\nimport androidx.compose.animation.rememberSplineBasedDecay\nimport androidx.compose.animation.core.CubicBezierEasing\nimport androidx.compose.animation.core.tween\n",
    "Samsung-style motion imports"
)

edit(
    main,
    """                snapAnimationSpec = spring(
                    dampingRatio = 0.92f,
                    stiffness = 420f
                ),
                snapPositionalThreshold = 0.18f""",
    """                decayAnimationSpec = rememberSplineBasedDecay<Float>(),
                snapAnimationSpec = tween(
                    durationMillis = 420,
                    easing = CubicBezierEasing(0.05f, 0f, 0.133333f, 0.06f)
                ),
                snapPositionalThreshold = 0.14f""",
    "Samsung fast-out-extra-slow-in pager settle and short-swipe response"
)

edit(
    main,
    """            val pageDistance = kotlin.math.abs((pager.currentPage - page) + pager.currentPageOffsetFraction)
            Box(
                Modifier.fillMaxSize().graphicsLayer {
                    val distance = pageDistance.coerceIn(0f, 1f)
                    alpha = 1f - distance * 0.10f
                    scaleX = 1f - distance * 0.025f
                    scaleY = 1f - distance * 0.025f
                }""",
    """            val signedPageOffset = (pager.currentPage - page) + pager.currentPageOffsetFraction
            val pageDistance = kotlin.math.abs(signedPageOffset)
            Box(
                Modifier.fillMaxSize().graphicsLayer {
                    val distance = pageDistance.coerceIn(0f, 1f)
                    translationX = signedPageOffset * size.width * 0.025f
                    alpha = 1f - distance * 0.08f
                    scaleX = 1f - distance * 0.018f
                    scaleY = 1f - distance * 0.018f
                }""",
    "subtle finger-follow parallax"
)

edit(
    main,
    """                    animationSpec = spring(dampingRatio = 0.88f, stiffness = 420f)""",
    """                    animationSpec = tween(
                        durationMillis = 420,
                        easing = CubicBezierEasing(0.05f, 0f, 0.133333f, 0.06f)
                    )""",
    "matching bottom navigation transition curve"
)

print("Samsung-inspired motion profile applied. Native Compose vertical scroll/fling and TalkBack semantics are preserved.")
