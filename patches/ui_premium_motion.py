from pathlib import Path
import re

def edit(rel, old, new, label):
    p = Path(rel)
    s = p.read_text(encoding="utf-8")
    if old not in s:
        raise SystemExit("Target not found: " + label)
    p.write_text(s.replace(old, new, 1), encoding="utf-8")
    print("Updated:", label)

ui = "app/src/main/java/id/assifa/app/Ui.kt"
main = "app/src/main/java/id/assifa/app/MainActivity.kt"

# Imports for a fully custom, animated, TalkBack-aware switch and page transitions.
edit(ui,
'''import androidx.compose.runtime.Composable
''',
'''import androidx.compose.runtime.Composable
import androidx.compose.animation.core.animateDpAsState
import androidx.compose.animation.core.spring
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.layout.offset
import androidx.compose.ui.semantics.stateDescription
''',
"custom switch imports")

# Replace the generic Material switch with a purpose-designed purple pill switch.
edit(ui,
'''enum class Ic { ATURAN, JADWAL, STOP, PENGATURAN, UJI, KIRIM, NAIK, TURUN, TUTUP }''',
'''enum class Ic { ATURAN, JADWAL, STOP, PENGATURAN, UJI, KIRIM, NAIK, TURUN, TUTUP, CHECK }''',
"check icon")

edit(ui,
'''            Ic.TUTUP -> {
                drawLine(tint, Offset(w * .24f, h * .24f), Offset(w * .76f, h * .76f), sw * 1.2f, StrokeCap.Round)
                drawLine(tint, Offset(w * .76f, h * .24f), Offset(w * .24f, h * .76f), sw * 1.2f, StrokeCap.Round)
            }''',
'''            Ic.TUTUP -> {
                drawLine(tint, Offset(w * .24f, h * .24f), Offset(w * .76f, h * .76f), sw * 1.2f, StrokeCap.Round)
                drawLine(tint, Offset(w * .76f, h * .24f), Offset(w * .24f, h * .76f), sw * 1.2f, StrokeCap.Round)
            }
            Ic.CHECK -> {
                val p = Path().apply {
                    moveTo(w * .20f, h * .53f)
                    lineTo(w * .42f, h * .73f)
                    lineTo(w * .82f, h * .28f)
                }
                drawPath(path = p, color = tint, style = st)
            }''',
"check glyph")

start = '''@Composable
fun AppSwitch(label: String, checked: Boolean, locked: Boolean = false, onChange: (Boolean) -> Unit) {
    if (locked) {
        // Mode Stop: bulat bertanda X dan tidak bisa diklik
        Box(
            Modifier
                .size(44.dp)
                .clip(CircleShape)
                .background(Red)
                .semantics { contentDescription = "$label, terkunci karena mode Stop" },
            contentAlignment = Alignment.Center
        ) { AppIcon(Ic.TUTUP, Color.White, 22.dp) }
    } else {
        Switch(
            checked = checked,
            onCheckedChange = onChange,
            modifier = Modifier.scale(1.15f).semantics { contentDescription = label },
            colors = SwitchDefaults.colors(
                checkedThumbColor = Color.White, checkedTrackColor = Green, checkedBorderColor = Green,
                uncheckedThumbColor = Color.White, uncheckedTrackColor = Red, uncheckedBorderColor = Red
            )
        )
    }
}'''
replacement = '''@Composable
fun AppSwitch(label: String, checked: Boolean, locked: Boolean = false, onChange: (Boolean) -> Unit) {
    if (locked) {
        Box(
            Modifier
                .size(width = 74.dp, height = 42.dp)
                .shadow(5.dp, RoundedCornerShape(21.dp))
                .clip(RoundedCornerShape(21.dp))
                .background(Brush.horizontalGradient(listOf(Color(0xFF713B55), Color(0xFF392238))))
                .border(1.dp, Color(0xFFFF9BAF).copy(alpha = 0.35f), RoundedCornerShape(21.dp))
                .semantics {
                    contentDescription = "$label, terkunci karena mode Stop"
                    stateDescription = "Terkunci"
                },
            contentAlignment = Alignment.Center
        ) { AppIcon(Ic.TUTUP, Color(0xFFFFC5D0), 21.dp) }
    } else {
        val thumbX by animateDpAsState(
            targetValue = if (checked) 36.dp else 4.dp,
            animationSpec = spring(dampingRatio = 0.78f, stiffness = 520f),
            label = "switchThumb"
        )
        Box(
            Modifier
                .size(width = 74.dp, height = 42.dp)
                .shadow(5.dp, CircleShape)
                .clip(CircleShape)
                .background(
                    if (checked) Brush.horizontalGradient(listOf(Color(0xFFB99BFF), Color(0xFF8054E8), Color(0xFF6338C5)))
                    else Brush.horizontalGradient(listOf(Color(0xFF51465F), Color(0xFF30283E)))
                )
                .border(1.dp, Color.White.copy(alpha = if (checked) 0.30f else 0.13f), CircleShape)
                .toggleable(value = checked, role = Role.Switch, onValueChange = onChange)
                .semantics {
                    contentDescription = label
                    stateDescription = if (checked) "Aktif" else "Nonaktif"
                },
            contentAlignment = Alignment.CenterStart
        ) {
            T(
                if (checked) "ON" else "OFF",
                10,
                Color.White.copy(alpha = 0.92f),
                FontWeight.Bold,
                modifier = if (checked) Modifier.align(Alignment.CenterStart).padding(start = 10.dp)
                           else Modifier.align(Alignment.CenterEnd).padding(end = 9.dp)
            )
            Box(
                Modifier
                    .offset(x = thumbX)
                    .size(34.dp)
                    .shadow(5.dp, CircleShape)
                    .clip(CircleShape)
                    .background(Brush.linearGradient(listOf(Color.White, Color(0xFFE9E1FF))))
                    .border(1.dp, Color.White, CircleShape),
                contentAlignment = Alignment.Center
            ) {
                AppIcon(if (checked) Ic.CHECK else Ic.TUTUP, Color(0xFF7650C8), 18.dp)
            }
        }
    }
}'''
edit(ui, start, replacement, "premium animated accessible switch")

# Use premium rounded-square action buttons, not identical flat circles.
s = Path(ui).read_text(encoding="utf-8")
s = s.replace('''.size(size)
            .shadow(12.dp, CircleShape)
            .clip(CircleShape)''','''.size(size)
            .shadow(14.dp, RoundedCornerShape(18.dp))
            .clip(RoundedCornerShape(18.dp))''',1)
s = s.replace('''.border(1.dp, Color.White.copy(alpha = 0.22f), CircleShape)''','''.border(1.dp, Color.White.copy(alpha = 0.26f), RoundedCornerShape(18.dp))''',1)
s = s.replace('''.size(48.dp)
            .shadow(10.dp, CircleShape)
            .clip(CircleShape)''','''.size(48.dp)
            .shadow(12.dp, RoundedCornerShape(17.dp))
            .clip(RoundedCornerShape(17.dp))''',1)
s = s.replace('''.border(1.dp, Color.White.copy(alpha = 0.18f), CircleShape)''','''.border(1.dp, Color.White.copy(alpha = 0.22f), RoundedCornerShape(17.dp))''',1)
s = s.replace('''.size(48.dp)
            .shadow(if (enabled) 9.dp else 0.dp, CircleShape)
            .clip(CircleShape)''','''.size(48.dp)
            .shadow(if (enabled) 11.dp else 0.dp, RoundedCornerShape(17.dp))
            .clip(RoundedCornerShape(17.dp))''',1)
s = s.replace('''.border(1.dp, Color.White.copy(alpha = if (enabled) 0.18f else 0.05f), CircleShape)''','''.border(1.dp, Color.White.copy(alpha = if (enabled) 0.22f else 0.05f), RoundedCornerShape(17.dp))''',1)
Path(ui).write_text(s, encoding="utf-8")
print("Updated: premium rounded-square action controls")

# Turn previously flat cards into layered, softly raised surfaces.
for rel in ["app/src/main/java/id/assifa/app/ScreensA.kt", "app/src/main/java/id/assifa/app/ScreensB.kt"]:
    p = Path(rel)
    s = p.read_text(encoding="utf-8")
    s, count = re.subn(
        r'\.clip\(RoundedCornerShape\(20\.dp\)\)\s*\.background\(P\.card\)',
        '.raisedSurface(RoundedCornerShape(22.dp))',
        s
    )
    p.write_text(s, encoding="utf-8")
    print(f"Updated: {rel} ({count} elevated cards)")

# Add a restrained live-follow page treatment and a lower snap threshold for short swipes.
edit(main,
'''import androidx.compose.animation.core.spring
''',
'''import androidx.compose.animation.core.spring
import androidx.compose.ui.graphics.graphicsLayer
''',
"pager visual motion import")

edit(main,
'''                    stiffness = 650f
                )
            ),
            beyondBoundsPageCount = 1,''',
'''                    stiffness = 420f
                ),
                snapPositionalThreshold = 0.18f
            ),
            beyondBoundsPageCount = 1,''',
"short swipe threshold and fluid spring")

edit(main,
'''        ) { page ->
            when (page) {''',
'''        ) { page ->
            val pageDistance = kotlin.math.abs((pager.currentPage - page) + pager.currentPageOffsetFraction)
            Box(
                Modifier.fillMaxSize().graphicsLayer {
                    val distance = pageDistance.coerceIn(0f, 1f)
                    alpha = 1f - distance * 0.10f
                    scaleX = 1f - distance * 0.025f
                    scaleY = 1f - distance * 0.025f
                }
            ) {
            when (page) {''',
"finger-follow page depth")

edit(main,
'''                else -> UjiScreen()
            }
        }
        BottomBar(pager.currentPage) { scope.launch { pager.animateScrollToPage(it) } }''',
'''                else -> UjiScreen()
            }
            }
        }
        BottomBar(pager.currentPage) {
            scope.launch {
                pager.animateScrollToPage(
                    it,
                    animationSpec = spring(dampingRatio = 0.88f, stiffness = 420f)
                )
            }
        }''',
"spring navigation tap transition")

print("Premium Capi motion, switch, action controls and raised cards applied.")
