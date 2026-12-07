from pathlib import Path

def edit(rel, old, new, label):
    p = Path(rel)
    s = p.read_text(encoding="utf-8")
    if old not in s:
        raise SystemExit("Target not found: " + label)
    p.write_text(s.replace(old, new, 1), encoding="utf-8")
    print("Updated:", label)

# A richer, less flat dark palette with clearer surfaces and accessible contrast.
edit(
 "app/src/main/java/id/assifa/app/Ui.kt",
 """val DarkPal = Pal(
    bg = Color(0xFF120C1C), card = Color(0xFF1F1630), text = Color.White, dim = Color(0xFFBDB2D6),
    accent = Color(0xFF8B5CF6), accentSoft = Color(0xFF4C1D95)
)""",
 """val DarkPal = Pal(
    bg = Color(0xFF0D101B), card = Color(0xFF191F30), text = Color(0xFFF7F8FF), dim = Color(0xFFC0C8DA),
    accent = Color(0xFF9B8CFF), accentSoft = Color(0xFF34345D)
)""",
 "modern dark palette"
)

# Increase the visual consistency of common cards/dialogs without changing their content or actions.
edit(
 "app/src/main/java/id/assifa/app/ScreensB.kt",
 "Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(20.dp)).background(P.card).padding(16.dp)) {",
 "Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(24.dp)).background(P.card).padding(18.dp)) {",
 "settings section cards"
)
edit(
 "app/src/main/java/id/assifa/app/Ui.kt",
 ".clip(RoundedCornerShape(28.dp))\n                .background(P.card)",
 ".clip(RoundedCornerShape(30.dp))\n                .background(P.card)",
 "dialog surface shape"
)

# Make bottom navigation visually modern and expose each tab as a single named,
# selected accessibility target. Icons remain decorative because the tab label names the action.
edit(
 "app/src/main/java/id/assifa/app/MainActivity.kt",
 """    Row(Modifier.fillMaxWidth().background(P.card).padding(vertical = 8.dp)) {""",
 """    Row(
        Modifier.fillMaxWidth()
            .background(P.card)
            .padding(horizontal = 8.dp, vertical = 7.dp)
    ) {""",
 "bottom navigation surface"
)
edit(
 "app/src/main/java/id/assifa/app/MainActivity.kt",
 """.selectable(selected = sel, role = Role.Tab, onClick = { onSelect(i) })
                    .padding(vertical = 4.dp),""",
 """.selectable(selected = sel, role = Role.Tab, onClick = { onSelect(i) })
                    .semantics(mergeDescendants = true) {
                        contentDescription = label
                        selected = sel
                    }
                    .padding(vertical = 4.dp),""",
 "accessible tab labels"
)
edit(
 "app/src/main/java/id/assifa/app/MainActivity.kt",
 """.clip(RoundedCornerShape(16.dp))
                        .background(if (sel) P.accent else Color.Transparent)
                        .padding(horizontal = 18.dp, vertical = 6.dp)""",
 """.clip(RoundedCornerShape(18.dp))
                        .background(if (sel) P.accent else Color.Transparent)
                        .padding(horizontal = 16.dp, vertical = 7.dp)""",
 "bottom navigation selected pill"
)
edit(
 "app/src/main/java/id/assifa/app/MainActivity.kt",
 "T(label, 12, if (sel) P.accent else P.dim, if (sel) FontWeight.Bold else FontWeight.Normal, maxLines = 1)",
 "T(label, 13, if (sel) P.accent else P.dim, if (sel) FontWeight.SemiBold else FontWeight.Medium, maxLines = 1)",
 "bottom navigation label clarity"
)

# Keep only the current and naturally-prefetched pager pages in memory.
edit(
 "app/src/main/java/id/assifa/app/MainActivity.kt",
 "beyondBoundsPageCount = 1,",
 "beyondBoundsPageCount = 0,",
 "pager memory footprint"
)

# Ensure Compose semantics APIs used by the accessible bottom navigation are imported.
main_activity = Path("app/src/main/java/id/assifa/app/MainActivity.kt")
source = main_activity.read_text(encoding="utf-8")
if "import androidx.compose.ui.semantics.semantics" not in source:
    lines = source.splitlines(keepends=True)
    package_index = next((i for i, line in enumerate(lines) if line.startswith("package ")), None)
    if package_index is None:
        raise SystemExit("Package declaration not found in MainActivity.kt")
    lines.insert(package_index + 1, "\nimport androidx.compose.ui.semantics.semantics\nimport androidx.compose.ui.semantics.contentDescription\nimport androidx.compose.ui.semantics.selected\n")
    main_activity.write_text("".join(lines), encoding="utf-8")
    print("Added Compose semantics imports.")
else:
    print("Compose semantics imports already present.")

print("Capi smooth and accessible UI update applied.")
