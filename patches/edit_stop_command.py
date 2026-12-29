from pathlib import Path

screens = Path("app/src/main/java/id/assifa/app/ScreensB.kt")
models = Path("app/src/main/java/id/assifa/app/Models.kt")
s = screens.read_text()
m = models.read_text()

old_row = '''.combinedClickable(
                            onClick = { if (picked.isNotEmpty()) picked = if (sel) picked - st.id else picked + st.id },
                            onLongClick = { picked = picked + st.id },
                            onLongClickLabel = "Pilih untuk dihapus"
                        )'''
new_row = '''.combinedClickable(
                            onClick = {
                                if (picked.isNotEmpty()) {
                                    picked = if (sel) picked - st.id else picked + st.id
                                } else {
                                    editing = st
                                }
                            },
                            onLongClick = { picked = picked + st.id },
                            onLongClickLabel = "Pilih untuk dihapus"
                        )'''
if old_row not in s:
    raise SystemExit("Stop row click anchor not found")
s = s.replace(old_row, new_row, 1)

old_state = '''    var picked by remember { mutableStateOf(setOf<String>()) }
    var showAdd by remember { mutableStateOf(false) }'''
new_state = '''    var picked by remember { mutableStateOf(setOf<String>()) }
    var showAdd by remember { mutableStateOf(false) }
    var editing by remember { mutableStateOf<StopCmd?>(null) }'''
if old_state not in s:
    raise SystemExit("Stop state anchor not found")
s = s.replace(old_state, new_state, 1)

old_dialog = '''    if (showAdd) AddStopDialog({ showAdd = false }) { n, m -> Repo.addStop(StopCmd(name = n, message = m)); showAdd = false }
}

@Composable
fun AddStopDialog(onDismiss: () -> Unit, onOk: (String, String) -> Unit) {
    var name by remember { mutableStateOf("") }
    var msg by remember { mutableStateOf("") }
    val valid = name.isNotBlank() && msg.isNotBlank()
    AppDialog(onDismiss, scroll = true) {
        T("Perintah Stop", 24, weight = FontWeight.Bold)'''
new_dialog = '''    if (showAdd) AddStopDialog({ showAdd = false }) { n, m -> Repo.addStop(StopCmd(name = n, message = m)); showAdd = false }
    editing?.let { current ->
        AddStopDialog(
            onDismiss = { editing = null },
            onOk = { n, m -> Repo.updateStop(current.copy(name = n, message = m)); editing = null },
            initial = current
        )
    }
}

@Composable
fun AddStopDialog(
    onDismiss: () -> Unit,
    onOk: (String, String) -> Unit,
    initial: StopCmd? = null
) {
    var name by remember(initial?.id) { mutableStateOf(initial?.name.orEmpty()) }
    var msg by remember(initial?.id) { mutableStateOf(initial?.message.orEmpty()) }
    val valid = name.isNotBlank() && msg.isNotBlank()
    AppDialog(onDismiss, scroll = true) {
        T(if (initial == null) "Perintah Stop" else "Edit Perintah Stop", 24, weight = FontWeight.Bold)'''
if old_dialog not in s:
    raise SystemExit("Stop dialog anchor not found")
s = s.replace(old_dialog, new_dialog, 1)

old_button = '''            TextButton(enabled = valid, onClick = { onOk(name.trim(), msg.trim()) }) {
                T("OK", 20, if (valid) P.accent else P.dim, FontWeight.Bold)
            }'''
new_button = '''            TextButton(enabled = valid, onClick = { onOk(name.trim(), msg.trim()) }) {
                T(if (initial == null) "OK" else "Simpan", 20, if (valid) P.accent else P.dim, FontWeight.Bold)
            }'''
if old_button not in s:
    raise SystemExit("Stop dialog save button anchor not found")
s = s.replace(old_button, new_button, 1)

old_repo = '''    fun addStop(c: StopCmd) = update { s -> s.copy(stops = s.stops + c) }

    fun removeStops(ids: Set<String>)'''
new_repo = '''    fun addStop(c: StopCmd) = update { s -> s.copy(stops = s.stops + c) }

    fun updateStop(c: StopCmd) =
        update { s -> s.copy(stops = s.stops.map { if (it.id == c.id) it.copy(name = c.name, message = c.message) else it }) }

    fun removeStops(ids: Set<String>)'''
if old_repo not in m:
    raise SystemExit("Stop repository anchor not found")
m = m.replace(old_repo, new_repo, 1)

screens.write_text(s)
models.write_text(m)
print("Stop edit support applied")
