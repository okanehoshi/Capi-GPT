from pathlib import Path

def edit(rel, old, new, label):
    p=Path(rel); s=p.read_text(encoding='utf-8')
    if old not in s:
        raise SystemExit('Target not found: '+label)
    p.write_text(s.replace(old,new,1),encoding='utf-8')
    print('Updated:',label)

edit('app/src/main/java/id/assifa/app/Ui.kt',
'''val DarkPal = Pal(
    bg = Color(0xFF0D101B), card = Color(0xFF191F30), text = Color(0xFFF7F8FF), dim = Color(0xFFC0C8DA),
    accent = Color(0xFF9B8CFF), accentSoft = Color(0xFF34345D)
)''',
'''val DarkPal = Pal(
    bg = Color(0xFF100D1D), card = Color(0xFF211B35), text = Color(0xFFFFFCFF), dim = Color(0xFFC9C1DC),
    accent = Color(0xFFB39BFF), accentSoft = Color(0xFF3A2D60)
)''','modern purple depth palette')

edit('app/src/main/java/id/assifa/app/Ui.kt',
'''import androidx.compose.ui.draw.scale
''',
'''import androidx.compose.ui.draw.scale
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Shape
import androidx.compose.foundation.border
''','surface imports')

edit('app/src/main/java/id/assifa/app/Ui.kt',
'''val Red = Color(0xFFEF4444)

// ---------- Teks ----------''',
'''val Red = Color(0xFFEF4444)

@Composable
fun Modifier.raisedSurface(shape: Shape = RoundedCornerShape(22.dp)): Modifier =
    this.shadow(14.dp, shape, clip = false)
        .clip(shape)
        .background(Brush.linearGradient(listOf(Color(0xFF30264B), P.card)))
        .border(1.dp, Color.White.copy(alpha = 0.075f), shape)

// ---------- Teks ----------''','raised surface helper')

edit('app/src/main/java/id/assifa/app/Ui.kt',
'''            .clip(CircleShape)
            .background(P.accent)
            .clickable(onClickLabel = desc, role = Role.Button, onClick = onClick)''',
'''            .shadow(12.dp, CircleShape)
            .clip(CircleShape)
            .background(Brush.linearGradient(listOf(Color(0xFFD0BFFF), P.accent, Color(0xFF7656D8))))
            .border(1.dp, Color.White.copy(alpha = 0.22f), CircleShape)
            .clickable(onClickLabel = desc, role = Role.Button, onClick = onClick)''','raised plus action')

edit('app/src/main/java/id/assifa/app/Ui.kt',
'''            .clip(CircleShape)
            .background(Red)
            .clickable(onClickLabel = "Hapus", role = Role.Button, onClick = onClick)''',
'''            .shadow(10.dp, CircleShape)
            .clip(CircleShape)
            .background(Brush.linearGradient(listOf(Color(0xFFFF7777), Red, Color(0xFFB91C1C))))
            .border(1.dp, Color.White.copy(alpha = 0.18f), CircleShape)
            .clickable(onClickLabel = "Hapus", role = Role.Button, onClick = onClick)''','raised delete action')

edit('app/src/main/java/id/assifa/app/Ui.kt',
'''            .clip(CircleShape)
            .background(if (enabled) P.accent else P.card)
            .clickable(enabled = enabled, onClickLabel = desc, role = Role.Button, onClick = onClick)''',
'''            .shadow(if (enabled) 9.dp else 0.dp, CircleShape)
            .clip(CircleShape)
            .background(if (enabled) Brush.linearGradient(listOf(Color(0xFFCAB8FF), P.accent, Color(0xFF7656D8))) else Brush.linearGradient(listOf(P.card, P.bg)))
            .border(1.dp, Color.White.copy(alpha = if (enabled) 0.18f else 0.05f), CircleShape)
            .clickable(enabled = enabled, onClickLabel = desc, role = Role.Button, onClick = onClick)''','raised round actions')

edit('app/src/main/java/id/assifa/app/Ui.kt',
'''        Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 14.dp),''',
'''        Modifier.fillMaxWidth()
            .background(Brush.horizontalGradient(listOf(Color(0xFF211A36), Color(0xFF171326))))
            .padding(horizontal = 18.dp, vertical = 16.dp),''','header depth treatment')

edit('app/src/main/java/id/assifa/app/Ui.kt',
'''                .clip(RoundedCornerShape(30.dp))
                .background(P.card)
                .then(if (scroll) Modifier.verticalScroll(sc) else Modifier)''',
'''                .shadow(24.dp, RoundedCornerShape(30.dp))
                .clip(RoundedCornerShape(30.dp))
                .background(Brush.linearGradient(listOf(Color(0xFF30264B), P.card, Color(0xFF171326))))
                .border(1.dp, Color.White.copy(alpha = 0.10f), RoundedCornerShape(30.dp))
                .then(if (scroll) Modifier.verticalScroll(sc) else Modifier)''','dialog 3d surface')

for rel in ['app/src/main/java/id/assifa/app/ScreensA.kt','app/src/main/java/id/assifa/app/ScreensB.kt']:
    p=Path(rel); s=p.read_text(encoding='utf-8')
    s=s.replace('.clip(RoundedCornerShape(20.dp))\\n                    .background(P.card)', '.raisedSurface(RoundedCornerShape(22.dp))')
    s=s.replace('.clip(RoundedCornerShape(20.dp)).background(P.card).padding(16.dp)', '.raisedSurface(RoundedCornerShape(22.dp)).padding(18.dp)')
    s=s.replace('.clip(RoundedCornerShape(24.dp)).background(P.card).padding(18.dp)', '.raisedSurface(RoundedCornerShape(26.dp)).padding(20.dp)')
    p.write_text(s,encoding='utf-8')
    print('Updated raised cards:',rel)

edit('app/src/main/java/id/assifa/app/MainActivity.kt',
'''import androidx.compose.foundation.pager.HorizontalPager
import androidx.compose.foundation.pager.rememberPagerState''',
'''import androidx.compose.foundation.pager.HorizontalPager
import androidx.compose.foundation.pager.PagerDefaults
import androidx.compose.foundation.pager.PagerSnapDistance
import androidx.compose.foundation.pager.rememberPagerState
import androidx.compose.animation.core.Spring
import androidx.compose.animation.core.spring
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.graphics.Brush
import androidx.compose.foundation.border''','pager motion imports')

edit('app/src/main/java/id/assifa/app/MainActivity.kt',
'''            state = pager,
            userScrollEnabled = openDay == null && !diluarOpen,
            beyondBoundsPageCount = 0,''',
'''            state = pager,
            userScrollEnabled = openDay == null && !diluarOpen,
            flingBehavior = PagerDefaults.flingBehavior(
                state = pager,
                pagerSnapDistance = PagerSnapDistance.atMost(1),
                snapAnimationSpec = spring(
                    dampingRatio = Spring.DampingRatioNoBouncy,
                    stiffness = Spring.StiffnessMediumLow
                )
            ),
            beyondBoundsPageCount = 1,''','responsive pager physics')

edit('app/src/main/java/id/assifa/app/MainActivity.kt',
'''    Row(
        Modifier.fillMaxWidth()
            .background(P.card)
            .padding(horizontal = 8.dp, vertical = 7.dp)
    ) {''',
'''    Row(
        Modifier.fillMaxWidth()
            .shadow(20.dp, RoundedCornerShape(topStart = 26.dp, topEnd = 26.dp))
            .background(Brush.verticalGradient(listOf(Color(0xFF2B2342), Color(0xFF171326))))
            .border(1.dp, Color.White.copy(alpha = 0.07f), RoundedCornerShape(topStart = 26.dp, topEnd = 26.dp))
            .padding(horizontal = 7.dp, vertical = 9.dp)
    ) {''','floating navigation rail')

edit('app/src/main/java/id/assifa/app/MainActivity.kt',
'''                        .clip(RoundedCornerShape(18.dp))
                        .background(if (sel) P.accent else Color.Transparent)
                        .padding(horizontal = 16.dp, vertical = 7.dp)''',
'''                        .shadow(if (sel) 9.dp else 0.dp, RoundedCornerShape(18.dp))
                        .clip(RoundedCornerShape(18.dp))
                        .background(if (sel) Brush.linearGradient(listOf(Color(0xFFD0BFFF), P.accent, Color(0xFF7656D8))) else Brush.linearGradient(listOf(Color.Transparent, Color.Transparent)))
                        .border(if (sel) 1.dp else 0.dp, Color.White.copy(alpha = if (sel) 0.22f else 0f), RoundedCornerShape(18.dp))
                        .padding(horizontal = 16.dp, vertical = 8.dp)''','navigation selected depth')

edit('app/src/main/java/id/assifa/app/MainActivity.kt',
'''    Box(Modifier.fillMaxSize().background(Color(0xFF2A0F4D)), contentAlignment = Alignment.Center) {''',
'''    Box(Modifier.fillMaxSize().background(Brush.linearGradient(listOf(Color(0xFF100D1D), Color(0xFF38245E), Color(0xFF171326)))), contentAlignment = Alignment.Center) {''','gradient splash screen')

print('Modern 3D and responsive navigation update applied.')
