from pathlib import Path

main_path = Path("app/src/main/java/id/assifa/app/MainActivity.kt")
s = main_path.read_text(encoding="utf-8")

# Switch from HorizontalPager to a horizontal card rail with native snap fling.
for line in [
    "import androidx.compose.foundation.pager.HorizontalPager\n",
    "import androidx.compose.foundation.pager.PagerDefaults\n",
    "import androidx.compose.foundation.pager.PagerSnapDistance\n",
    "import androidx.compose.foundation.pager.rememberPagerState\n",
]:
    s = s.replace(line, "")

imports = [
    "import androidx.compose.foundation.lazy.LazyRow\n",
    "import androidx.compose.foundation.lazy.items\n",
    "import androidx.compose.foundation.lazy.rememberLazyListState\n",
    "import androidx.compose.foundation.gestures.snapping.rememberSnapFlingBehavior\n",
    "import androidx.compose.foundation.layout.PaddingValues\n",
    "import androidx.compose.runtime.derivedStateOf\n",
]
anchor = "import androidx.compose.foundation.layout.Column\n"
if anchor not in s:
    raise SystemExit("ABORT: layout import anchor missing")
for imp in imports:
    if imp not in s:
        s = s.replace(anchor, anchor + imp, 1)

old_state = "    val pager = rememberPagerState(pageCount = { 5 })\n"
new_state = """    val cardListState = rememberLazyListState()
    val snapFlingBehavior = rememberSnapFlingBehavior(lazyListState = cardListState)
    val currentCard by remember {
        derivedStateOf { cardListState.firstVisibleItemIndex.coerceIn(0, 4) }
    }
"""
if s.count(old_state) != 1:
    raise SystemExit(f"ABORT: expected one pager state declaration, found {s.count(old_state)}")
s = s.replace(old_state, new_state, 1)

start = s.find("        HorizontalPager(\n")
end_marker = """        BottomBar(pager.currentPage) {
            scope.launch {
                pager.animateScrollToPage(
                    it,
                    animationSpec = tween(
                        durationMillis = 420,
                        easing = CubicBezierEasing(0.05f, 0f, 0.133333f, 0.06f)
                    )
                )
            }
        }
"""
end = s.find(end_marker, start)
if start < 0 or end < 0:
    raise SystemExit("ABORT: pager and bottom navigation block not found")
end += len(end_marker)

new_block = """        LazyRow(
            state = cardListState,
            flingBehavior = snapFlingBehavior,
            contentPadding = PaddingValues(horizontal = 12.dp),
            horizontalArrangement = Arrangement.spacedBy(4.dp),
            modifier = Modifier.weight(1f).fillMaxWidth()
        ) {
            items(5) { page ->
                Box(
                    Modifier.fillParentMaxWidth(0.94f)
                        .fillParentMaxHeight()
                        .padding(horizontal = 6.dp)
                        .clip(RoundedCornerShape(24.dp))
                        .background(P.bg)
                ) {
                    when (page) {
                        0 -> AturanScreen(listenerOk, onOpenAccess)
                        1 -> JadwalScreen(openDay) { openDay = it }
                        2 -> StopScreen()
                        3 -> PengaturanScreen(listenerOk, accessibilityOk, diluarOpen, { diluarOpen = it }, onOpenAccess, onBattery, onExport, onImport, onAddTone)
                        else -> UjiScreen()
                    }
                }
            }
        }
        BottomBar(currentCard) { targetPage ->
            scope.launch { cardListState.animateScrollToItem(targetPage) }
        }
"""
s = s[:start] + new_block + s[end:]

if "HorizontalPager(" in s or "pager.currentPage" in s or "rememberPagerState" in s:
    raise SystemExit("ABORT: old pager references remain")
for required in ["items(5)", "rememberSnapFlingBehavior", "animateScrollToItem(targetPage)", "0 -> AturanScreen", "3 -> PengaturanScreen", "else -> UjiScreen"]:
    if required not in s:
        raise SystemExit(f"ABORT: card navigation validation failed: {required}")

main_path.write_text(s, encoding="utf-8")
print("PASS: HorizontalPager replaced by LazyRow card rail")
print("PASS: native snap fling and bottom navigation target the same card index")
print("PASS: all five original screens retained")
