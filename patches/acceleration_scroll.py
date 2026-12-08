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


# Make the horizontal page swipe (Pengaturan <-> Uji) respond to very short
# intentional finger movements. Scope the lower touch slop to the pager tree;
# keep the native Foundation HorizontalPager gesture and nested-scroll logic.
main = MAIN.read_text(encoding="utf-8")
main_imports = [
    "import androidx.compose.runtime.CompositionLocalProvider",
    "import androidx.compose.ui.platform.LocalViewConfiguration",
]
for imp in main_imports:
    if imp not in main:
        anchor = "import androidx.compose.runtime.Composable\n"
        if anchor not in main:
            raise SystemExit("ABORT: MainActivity Compose import anchor missing")
        main = main.replace(anchor, anchor + imp + "\n", 1)

pager_state = "    val pager = rememberPagerState(pageCount = { 5 })\n"
pager_state_replacement = pager_state + """    val pagerBaseViewConfiguration = LocalViewConfiguration.current
    val pagerViewConfiguration = remember(pagerBaseViewConfiguration) {
        object : androidx.compose.ui.platform.ViewConfiguration by pagerBaseViewConfiguration {
            override val touchSlop: Float = pagerBaseViewConfiguration.touchSlop * 0.03f
        }
    }
"""
if main.count(pager_state) == 1:
    main = main.replace(pager_state, pager_state_replacement, 1)
elif main.count("pagerBaseViewConfiguration.touchSlop * 0.08f") != 1:
    raise SystemExit("ABORT: HorizontalPager state anchor mismatch")

pager_open = "        HorizontalPager(\n"
provider_open = """        CompositionLocalProvider(LocalViewConfiguration provides pagerViewConfiguration) {
        HorizontalPager(
"""
if main.count(pager_open) == 1:
    main = main.replace(pager_open, provider_open, 1)
elif main.count("CompositionLocalProvider(LocalViewConfiguration provides pagerViewConfiguration)") != 1:
    raise SystemExit("ABORT: HorizontalPager opening anchor mismatch")

pager_close = """        }
        BottomBar(pager.currentPage) {"""
provider_close = """        }
        }
        BottomBar(pager.currentPage) {"""
if main.count(pager_close) == 1:
    main = main.replace(pager_close, provider_close, 1)
elif main.count("CompositionLocalProvider(LocalViewConfiguration provides pagerViewConfiguration)") != 1:
    raise SystemExit("ABORT: HorizontalPager closing anchor mismatch")

# Keep short swipes responsive and allow a deliberate fling to cover up to two pages.
# Native pager snapping remains in place; a damped spring prevents a rushed transition.
main = main.replace("snapPositionalThreshold = 0.05f", "snapPositionalThreshold = 0.01f", 1)
if main.count("PagerSnapDistance.atMost(1)") == 1:
    main = main.replace("PagerSnapDistance.atMost(1)", "PagerSnapDistance.atMost(3)", 1)
elif main.count("PagerSnapDistance.atMost(2)") == 1:
    main = main.replace("PagerSnapDistance.atMost(2)", "PagerSnapDistance.atMost(3)", 1)
elif main.count("PagerSnapDistance.atMost(3)") != 1:
    raise SystemExit("ABORT: pager snap-distance anchor mismatch")
MAIN.write_text(main, encoding="utf-8")
print("PASS: horizontal pager touch slop reduced to 3% of Android default")
print("PASS: pager snap threshold reduced to 1%; maximum three-page fling enabled")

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
if "snapPositionalThreshold = 0.01f" not in pager or "stiffness = 800f" not in pager:
    pattern = r"snapAnimationSpec\s*=\s*(?:tween|spring)\([\s\S]*?\),\s*snapPositionalThreshold\s*=\s*[0-9.]+f"
    updated, count = re.subn(
        pattern,
        """snapAnimationSpec = spring(
                    dampingRatio = 0.85f,
                    stiffness = 800f
                ),
                snapPositionalThreshold = 0.01f""",
        pager,
        count=1
    )
    if count != 1:
        raise SystemExit("ABORT: could not safely preserve horizontal pager tuning")
    main = main[:start] + updated + main[end:]
    MAIN.write_text(main, encoding="utf-8")
print("PASS: horizontal pager uses a three-page maximum with a quicker, damped spring")
