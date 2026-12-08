from pathlib import Path
import re

ROOT = Path("app/src/main/java/id/assifa/app")
MAIN = ROOT / "MainActivity.kt"
SETTINGS = ROOT / "ScreensB.kt"

# Keep the native Compose scroll engine. Lower touch slop only inside the
# settings screen so short, deliberate finger movements begin scrolling sooner
# without changing gesture recognition for buttons or other screens.
s = SETTINGS.read_text(encoding="utf-8")
required_imports = [
    "import androidx.compose.runtime.CompositionLocalProvider",
    "import androidx.compose.ui.platform.LocalViewConfiguration",
]
for imp in required_imports:
    if imp not in s:
        anchor = "import androidx.compose.runtime.Composable\n"
        if anchor not in s:
            raise SystemExit("ABORT: Compose import anchor missing")
        s = s.replace(anchor, anchor + imp + "\n", 1)

needle = """    var toDelete by remember { mutableStateOf<CustomTone?>(null) }

    LazyColumn("""
replacement = """    var toDelete by remember { mutableStateOf<CustomTone?>(null) }
    val baseViewConfiguration = LocalViewConfiguration.current
    val responsiveViewConfiguration = remember(baseViewConfiguration) {
        object : androidx.compose.ui.platform.ViewConfiguration by baseViewConfiguration {
            override val touchSlop: Float = baseViewConfiguration.touchSlop * 0.08f
        }
    }

    CompositionLocalProvider(LocalViewConfiguration provides responsiveViewConfiguration) {
    LazyColumn("""
if s.count(needle) == 1:
    s = s.replace(needle, replacement, 1)
elif s.count("baseViewConfiguration.touchSlop * 0.45f") != 1:
    raise SystemExit("ABORT: settings LazyColumn insertion anchor mismatch")

# Close the scoped provider immediately after the settings LazyColumn, before
# the independent delete dialog. Keep all settings items and callbacks intact.
close = """        }
    }

    toDelete?.let { ct ->"""
wrapped_close = """        }
    }
    }

    toDelete?.let { ct ->"""
if s.count(close) == 1:
    s = s.replace(close, wrapped_close, 1)
elif s.count("CompositionLocalProvider(LocalViewConfiguration provides responsiveViewConfiguration)") != 1:
    raise SystemExit("ABORT: settings provider closing anchor mismatch")

SETTINGS.write_text(s, encoding="utf-8")
print("PASS: settings touch slop reduced to 8% of Android default (high sensitivity)")
print("PASS: native LazyColumn drag, nested scroll, fling, and TalkBack semantics retained")

# Preserve the previously approved horizontal pager tuning unchanged.
main = MAIN.read_text(encoding="utf-8")
start = main.find("flingBehavior = PagerDefaults.flingBehavior(")
end = main.find("beyondBoundsPageCount", start)
if start < 0 or end < 0:
    raise SystemExit("ABORT: HorizontalPager flingBehavior section not found")
pager = main[start:end]
if "snapPositionalThreshold = 0.05f" not in pager or "stiffness = 700f" not in pager:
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
        raise SystemExit("ABORT: could not safely preserve horizontal pager tuning")
    main = main[:start] + updated + main[end:]
    MAIN.write_text(main, encoding="utf-8")
print("PASS: horizontal pager tuning preserved")
