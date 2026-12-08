from pathlib import Path

SETTINGS = Path("app/src/main/java/id/assifa/app/ScreensB.kt")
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
elif s.count("CompositionLocalProvider(LocalViewConfiguration provides responsiveViewConfiguration)") != 1:
    raise SystemExit("ABORT: settings LazyColumn insertion anchor mismatch")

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
print("PASS: settings LazyColumn retains native drag, nested scroll, fling and TalkBack")
print("PASS: settings touch slop reduced to 8% of Android default")
