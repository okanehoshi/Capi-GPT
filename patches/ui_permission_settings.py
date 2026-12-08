from pathlib import Path

# MainActivity: track both permissions from actual Android system state.
p = Path("app/src/main/java/id/assifa/app/MainActivity.kt")
s = p.read_text(encoding="utf-8")
s = s.replace(
    "import android.content.Intent\n",
    "import android.content.Intent\nimport android.content.ComponentName\n",
    1
)
s = s.replace(
    "    private var listenerOk by mutableStateOf(false)\n",
    "    private var listenerOk by mutableStateOf(false)\n    private var accessibilityOk by mutableStateOf(false)\n",
    1
)
s = s.replace(
    "                listenerOk = listenerOk,\n",
    "                listenerOk = listenerOk,\n                accessibilityOk = accessibilityOk,\n",
    1
)
s = s.replace(
    "        listenerOk = NotificationManagerCompat.getEnabledListenerPackages(this).contains(packageName)\n",
    "        listenerOk = NotificationManagerCompat.getEnabledListenerPackages(this).contains(packageName)\n        accessibilityOk = isChatAccessibilityEnabled()\n",
    1
)
anchor = "    private fun toast(s: String) = Toast.makeText(this, s, Toast.LENGTH_LONG).show()\n"
helper = """    private fun isChatAccessibilityEnabled(): Boolean {
        val expected = ComponentName(this, ChatAccessibilityService::class.java).flattenToString()
        val enabled = Settings.Secure.getString(
            contentResolver,
            Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES
        ) ?: return false
        return enabled.split(':').any { it.equals(expected, ignoreCase = true) }
    }

"""
assert anchor in s, "MainActivity toast anchor not found"
s = s.replace(anchor, helper + anchor, 1)
s = s.replace(
    "    listenerOk: Boolean,\n    pending: AppState?,",
    "    listenerOk: Boolean,\n    accessibilityOk: Boolean,\n    pending: AppState?,",
    1
)
s = s.replace(
    "else MainContent(listenerOk, onOpenAccess, onBattery, onExport, onImport, onAddTone)",
    "else MainContent(listenerOk, accessibilityOk, onOpenAccess, onBattery, onExport, onImport, onAddTone)",
    1
)
s = s.replace(
    "fun MainContent(\n    listenerOk: Boolean,\n",
    "fun MainContent(\n    listenerOk: Boolean,\n    accessibilityOk: Boolean,\n",
    1
)
s = s.replace(
    "3 -> PengaturanScreen(listenerOk, diluarOpen,",
    "3 -> PengaturanScreen(listenerOk, accessibilityOk, diluarOpen,",
    1
)
p.write_text(s, encoding="utf-8")

# Settings: remove the large warning banner from the top and place compact permission rows
# immediately after the battery settings section.
p = Path("app/src/main/java/id/assifa/app/ScreensB.kt")
s = p.read_text(encoding="utf-8")
s = s.replace(
    "fun PengaturanScreen(\n    listenerOk: Boolean,\n",
    "fun PengaturanScreen(\n    listenerOk: Boolean,\n    accessibilityOk: Boolean,\n",
    1
)
s = s.replace(
    "        item { Header(\"Pengaturan\") }\n        item { AccessBanner(listenerOk, onOpenAccess) }\n",
    "        item { Header(\"Pengaturan\") }\n",
    1
)
battery_block = """        item {
            Section("Pengaturan baterai") {
                T("Atur baterai Assifa dan WhatsApp Business ke \\"Tanpa batasan\\" dan aktifkan Autostart.", 16, P.dim)
                Spacer(Modifier.height(8.dp))
                Button(onClick = onBattery, colors = ButtonDefaults.buttonColors(containerColor = P.accent)) {
                    T("Atur baterai", 18, Color.White)
                }
            }
        }
"""
assert battery_block in s, "Battery settings section not found"
permission_block = battery_block + """
        item {
            Section("Izin aplikasi") {
                if (listenerOk) {
                    PermissionConfirmedRow("Akses notifikasi WhatsApp Business")
                } else {
                    Column(Modifier.fillMaxWidth()) {
                        T("Aplikasi memerlukan izin membaca notifikasi WhatsApp Business", 16)
                        Spacer(Modifier.height(8.dp))
                        Button(
                            onClick = onOpenAccess,
                            colors = ButtonDefaults.buttonColors(containerColor = P.accent)
                        ) { T("Aktifkan akses notifikasi", 17, Color.White) }
                    }
                }
                Spacer(Modifier.height(12.dp))
                if (accessibilityOk) {
                    PermissionConfirmedRow("Fitur aksesibilitas")
                } else {
                    Column(Modifier.fillMaxWidth()) {
                        T("Aktifkan fitur aksesibilitas", 16)
                        Spacer(Modifier.height(8.dp))
                        Button(
                            onClick = {
                                ctx.startActivity(
                                    android.content.Intent(android.provider.Settings.ACTION_ACCESSIBILITY_SETTINGS)
                                        .addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK)
                                )
                            },
                            colors = ButtonDefaults.buttonColors(containerColor = P.accent)
                        ) { T("Aktifkan pembaca pesan", 17, Color.White) }
                    }
                }
            }
        }
"""
s = s.replace(battery_block, permission_block, 1)
helper_anchor = """@OptIn(ExperimentalFoundationApi::class)
@Composable
fun PengaturanScreen("""
helper = """@Composable
private fun PermissionConfirmedRow(label: String) {
    Row(
        Modifier.fillMaxWidth().padding(vertical = 5.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        T(label, 16, modifier = Modifier.weight(1f))
        T(
            "✓", 25, Color(0xFF75D69A), FontWeight.Bold,
            modifier = Modifier.semantics { contentDescription = "$label sudah aktif" }
        )
    }
}

"""
assert helper_anchor in s, "Settings composable anchor not found"
s = s.replace(helper_anchor, helper + helper_anchor, 1)
p.write_text(s, encoding="utf-8")

# Remove the duplicate warning banner from the Aturan page as the permission controls
# now live only below Pengaturan baterai.
p = Path("app/src/main/java/id/assifa/app/ScreensA.kt")
s = p.read_text(encoding="utf-8")
s = s.replace("            item { AccessBanner(listenerOk, onOpenAccess) }\n", "", 1)
p.write_text(s, encoding="utf-8")

print("Permission notices moved below battery settings; real notification/accessibility status checks added.")
