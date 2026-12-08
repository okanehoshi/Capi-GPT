from pathlib import Path
base = Path("app/src/main/java/id/assifa/app")
p = base / "Models.kt"
s = p.read_text()
if "welcomeImagePath: String" not in s:
    s = s.replace('    val tones: List<CustomTone> = emptyList()\n) {', '    val tones: List<CustomTone> = emptyList(),\n    val welcomeImagePath: String = ""\n) {')
    s = s.replace('            AppState(rules, dayOn, slots, customs, stops, fallbacks, settings, tones)', '            AppState(rules, dayOn, slots, customs, stops, fallbacks, settings, tones, o.optString("welcomeImagePath", ""))')
    s = s.replace('        prefs().edit().putString("state", o.toString()).apply()', '        o.put("welcomeImagePath", s.welcomeImagePath)\n        prefs().edit().putString("state", o.toString()).apply()')
    s = s.replace('    // ---------- Jadwal ----------', '    fun setWelcomeImagePath(path: String) = update { it.copy(welcomeImagePath = path) }\n\n    // ---------- Jadwal ----------')
    p.write_text(s)
p = base / "ScreensA.kt"
s = p.read_text()
if "rememberLauncherForActivityResult" not in s:
    s = s.replace('import androidx.activity.compose.BackHandler', 'import androidx.activity.compose.BackHandler\nimport androidx.activity.compose.rememberLauncherForActivityResult\nimport androidx.activity.result.contract.ActivityResultContracts')
if "import java.io.File" not in s:
    s = s.replace('import android.content.Intent', 'import android.content.Intent\nimport java.io.File')
needle = '''    var label by remember { mutableStateOf(initial?.label ?: "") }
    val valid = reply.isNotBlank() && (mode == Mode.WELCOME || incoming.isNotBlank())

    AppDialog(onDismiss, scroll = true) {'''
repl = '''    var label by remember { mutableStateOf(initial?.label ?: "") }
    val context = LocalContext.current
    val savedWelcomeImage = Repo.state.welcomeImagePath
    val imagePicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) {
            try {
                val dir = File(context.filesDir, "welcome-media").apply { mkdirs() }
                val mime = context.contentResolver.getType(uri).orEmpty()
                val ext = when (mime) { "image/png" -> "png"; "image/webp" -> "webp"; "image/gif" -> "gif"; else -> "jpg" }
                val target = File(dir, "welcome_image.$ext")
                context.contentResolver.openInputStream(uri)?.use { input -> target.outputStream().use { output -> input.copyTo(output) } }
                val old = savedWelcomeImage
                Repo.setWelcomeImagePath(target.absolutePath)
                if (old.isNotBlank() && old != target.absolutePath) runCatching { File(old).delete() }
            } catch (e: Exception) {
                Toast.makeText(context, "Gambar gagal disimpan", Toast.LENGTH_LONG).show()
            }
        }
    }
    val valid = reply.isNotBlank() && (mode == Mode.WELCOME || incoming.isNotBlank())

    AppDialog(onDismiss, scroll = true) {'''
if needle in s:
    s = s.replace(needle, repl)
elif "val savedWelcomeImage = Repo.state.welcomeImagePath" not in s:
    raise SystemExit("RuleEditor state anchor missing")
needle = '''        Spacer(Modifier.height(12.dp))
        T("Mode pencocokan", 18, P.dim)'''
repl = '''        // Image attachment is available for every reply rule.
            Spacer(Modifier.height(10.dp))
            if (savedWelcomeImage.isNotBlank() && File(savedWelcomeImage).exists()) {
                T("Gambar sambutan: ${File(savedWelcomeImage).name}", 16, P.text)
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Button(onClick = { imagePicker.launch(arrayOf("image/*")) }, colors = ButtonDefaults.buttonColors(containerColor = P.accent)) {
                        T("Ganti gambar", 16, Color.White)
                    }
                    TextButton(onClick = {
                        runCatching { File(savedWelcomeImage).delete() }
                        Repo.setWelcomeImagePath("")
                    }) { T("Hapus gambar", 16, P.dim) }
                }
            } else {
                Button(onClick = { imagePicker.launch(arrayOf("image/*")) }, colors = ButtonDefaults.buttonColors(containerColor = P.accent)) {
                    T("Tambah gambar", 17, Color.White)
                }
            }
        Spacer(Modifier.height(12.dp))
        T("Mode pencocokan", 18, P.dim)'''
if needle in s and "Gambar sambutan:" not in s:
    s = s.replace(needle, repl)
elif "Tambah gambar" not in s:
    raise SystemExit("RuleEditor UI anchor missing")
p.write_text(s)
