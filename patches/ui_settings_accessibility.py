from pathlib import Path

def edit(rel, old, new, label):
    p = Path(rel)
    s = p.read_text(encoding="utf-8")
    if old not in s:
        raise SystemExit("Target not found: " + label)
    p.write_text(s.replace(old, new, 1), encoding="utf-8")
    print("Updated:", label)

screens = "app/src/main/java/id/assifa/app/ScreensB.kt"
ui = "app/src/main/java/id/assifa/app/Ui.kt"

edit(
    screens,
    '''        item {
            Section("Tampilan") {
                Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                    T("Mode gelap", 20, weight = FontWeight.SemiBold)
                    Spacer(Modifier.weight(1f))
                    T("Selalu aktif", 16, Green, FontWeight.SemiBold)
                }
                T("Mode terang telah dihapus agar tampilan tetap konsisten dan nyaman.", 15, P.dim)
            }
        }

''',
    "",
    "remove redundant fixed appearance section"
)

edit(
    screens,
    '''            Section("Agar tetap berjalan") {
                T("Atur baterai Assifa dan WhatsApp Business ke \\"Tanpa batasan\\" dan aktifkan Autostart.", 16, P.dim)
                Spacer(Modifier.height(8.dp))
                Button(onClick = onBattery, colors = ButtonDefaults.buttonColors(containerColor = P.accent)) {
                    T("Atur baterai", 18, Color.White)
                }
            }''',
    '''            Section("Pengaturan baterai") {
                T("Atur baterai Assifa dan WhatsApp Business ke \\"Tanpa batasan\\" dan aktifkan Autostart.", 16, P.dim)
                Spacer(Modifier.height(8.dp))
                Button(onClick = onBattery, colors = ButtonDefaults.buttonColors(containerColor = P.accent)) {
                    T("Atur baterai", 18, Color.White)
                }
            }''',
    "rename battery settings section"
)

edit(
    screens,
    '''    var toDelete by remember { mutableStateOf<CustomTone?>(null) }
    val baseViewConfiguration''',
    '''    var toDelete by remember { mutableStateOf<CustomTone?>(null) }
    var showBackupOptions by remember { mutableStateOf(false) }
    val baseViewConfiguration''',
    "backup options dialog state"
)

edit(
    screens,
    '''        item {
            Section("Cadangan Dan Pemulihan") {
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Button(onClick = onExport, colors = ButtonDefaults.buttonColors(containerColor = P.accent)) { T("Ekspor", 18, Color.White) }
                    Button(onClick = onImport, colors = ButtonDefaults.buttonColors(containerColor = P.accent)) { T("Impor", 18, Color.White) }
                }
            }
        }''',
    '''        item {
            Column(
                Modifier.fillMaxWidth()
                    .raisedSurface(RoundedCornerShape(26.dp))
                    .clickable(
                        onClickLabel = "Buka opsi ekspor dan impor cadangan",
                        role = Role.Button
                    ) { showBackupOptions = true }
                    .padding(20.dp)
            ) {
                T("Cadangan dan pemulihan", 22, weight = FontWeight.SemiBold)
                T("Ketuk untuk memilih ekspor atau impor data.", 16, P.dim)
            }
        }''',
    "replace inline backup buttons with tappable backup menu"
)

edit(
    screens,
    '''    toDelete?.let { ct ->''',
    '''    if (showBackupOptions) {
        AppDialog(onDismiss = { showBackupOptions = false }) {
            T("Cadangan dan pemulihan", 24, weight = FontWeight.Bold)
            Spacer(Modifier.height(10.dp))
            T("Pilih tindakan yang ingin dilakukan.", 17, P.dim)
            Spacer(Modifier.height(16.dp))
            Button(
                onClick = { showBackupOptions = false; onExport() },
                modifier = Modifier.fillMaxWidth(),
                colors = ButtonDefaults.buttonColors(containerColor = P.accent)
            ) { T("Ekspor cadangan", 19, Color.White) }
            Spacer(Modifier.height(10.dp))
            Button(
                onClick = { showBackupOptions = false; onImport() },
                modifier = Modifier.fillMaxWidth(),
                colors = ButtonDefaults.buttonColors(containerColor = P.accent)
            ) { T("Impor cadangan", 19, Color.White) }
            Spacer(Modifier.height(6.dp))
            TextButton(
                onClick = { showBackupOptions = false },
                modifier = Modifier.fillMaxWidth()
            ) { T("Batal", 19) }
        }
    }

    toDelete?.let { ct ->''',
    "add accessible backup action popup"
)

edit(
    ui,
    '''import androidx.compose.ui.text.font.FontWeight
''',
    '''import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.font.FontFamily
''',
    "sans serif font import"
)

edit(
    ui,
    '''        text, modifier = modifier, color = color, fontSize = size.sp, fontWeight = weight,
        textAlign = align, maxLines = maxLines, overflow = TextOverflow.Ellipsis''',
    '''        text, modifier = modifier, color = color, fontSize = size.sp, fontWeight = weight,
        fontFamily = FontFamily.SansSerif,
        textAlign = align, maxLines = maxLines, overflow = TextOverflow.Ellipsis''',
    "apply consistent Arial-like system sans serif font"
)

print("Settings cleanup, backup popup, and accessible sans-serif typography applied.")
