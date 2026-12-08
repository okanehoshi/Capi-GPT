from pathlib import Path

p = Path("app/src/main/java/id/assifa/app/MainActivity.kt")
s = p.read_text(encoding="utf-8")

old = """        ) { page ->
            val signedPageOffset = (pager.currentPage - page) + pager.currentPageOffsetFraction
            Box(
                Modifier.fillMaxSize().graphicsLayer {
                    translationX = signedPageOffset * size.width * 0.015f
                }
            ) {
            when (page) {"""
new = """        ) { page ->
            // Do not read currentPageOffsetFraction in composition on every drag frame.
            // Pager already performs the exact finger-follow translation; adding a
            // second per-frame page transform caused unnecessary recomposition/work.
            Box(Modifier.fillMaxSize()) {
            when (page) {"""
if s.count(old) != 1:
    raise SystemExit(f"ABORT: expected one pager parallax block, found {s.count(old)}")
s = s.replace(old, new, 1)

s = s.replace("import androidx.compose.ui.graphics.graphicsLayer\n", "")
s = s.replace("import androidx.compose.animation.core.Spring\n", "")

# A slightly softer settling spring preserves momentum without a stiff snap.
s = s.replace(
"""                    dampingRatio = 0.86f,
                    stiffness = 450f""",
"""                    dampingRatio = 0.82f,
                    stiffness = 380f""",
1
)
s = s.replace(
"""                        dampingRatio = 0.86f,
                        stiffness = 450f""",
"""                        dampingRatio = 0.82f,
                        stiffness = 380f""",
1
)

if "pager.currentPageOffsetFraction" in s:
    raise SystemExit("ABORT: pager offset is still read during page composition")
if "graphicsLayer" in s:
    raise SystemExit("ABORT: custom page graphics layer remains")
p.write_text(s, encoding="utf-8")
print("PASS: removed per-frame pager composition reads and redundant parallax layer")
print("PASS: softened pager settling spring for a more fluid release")
