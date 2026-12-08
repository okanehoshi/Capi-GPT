from pathlib import Path

p = Path("app/src/main/java/id/assifa/app/ScreensB.kt")
s = p.read_text(encoding="utf-8")

old_state = '''    var showBackupOptions by remember { mutableStateOf(false) }
    val baseViewConfiguration'''
new_state = '''    var showBackupOptions by remember { mutableStateOf(false) }
    var showToneOptions by remember { mutableStateOf(false) }
    val baseViewConfiguration'''
if old_state not in s:
    raise SystemExit("Tone popup state insertion point not found")
s = s.replace(old_state, new_state, 1)

old_section = '''        item {
            Section("Nada notifikasi") {
                Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                    T("Bunyikan nada saat Assifa membalas", 18, modifier = Modifier.weight(1f))
                    AppSwitch("Saklar nada", st.toneOn) { v -> Repo.setSettings { it.copy(toneOn = v) } }
                }
                listOf(1, 2, 3).forEach { n ->
                    Row(
                        Modifier.fillMaxWidth().clickable(role = Role.RadioButton) {
                            Repo.setSettings { it.copy(tone = n) }
                            Sound.play(ctx, n)
                        },
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        RadioButton(
                            selected = st.tone == n,
                            onClick = { Repo.setSettings { it.copy(tone = n) }; Sound.play(ctx, n) },
                            colors = RadioButtonDefaults.colors(selectedColor = P.accent, unselectedColor = P.dim)
                        )
                        T("Nada $n", 20)
                    }
                }
                s.tones.forEach { ct ->
                    Row(
                        Modifier
                            .fillMaxWidth()
                            .combinedClickable(
                                onClick = { Repo.setSettings { it.copy(tone = ct.id) }; Sound.play(ctx, ct.id) },
                                onLongClick = { toDelete = ct },
                                onLongClickLabel = "Hapus nada"
                            ),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        RadioButton(
                            selected = st.tone == ct.id, onClick = null,
                            colors = RadioButtonDefaults.colors(selectedColor = P.accent, unselectedColor = P.dim),
                            modifier = Modifier.padding(12.dp)
                        )
                        T(ct.name, 20, maxLines = 1)
                    }
                }
                Row(
                    Modifier.fillMaxWidth().clickable(onClickLabel = "Tambah nada", role = Role.Button) { onAddTone() }.padding(vertical = 8.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    PlusButton(40.dp, "Tambah nada") { onAddTone() }
                    Spacer(Modifier.width(14.dp))
                    T("Tambah nada", 20)
                }
            }
        }'''
new_section = '''        item {
            Section("Notifikasi") {
                Row(
                    Modifier.fillMaxWidth(),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Column(
                        Modifier.weight(1f)
                            .clickable(
                                onClickLabel = "Pilih nada notifikasi",
                                role = Role.Button
                            ) { showToneOptions = true }
                            .padding(vertical = 8.dp)
                    ) {
                        T("Nada notifikasi", 20, weight = FontWeight.SemiBold)
                        T(
                            when {
                                st.tone == 0 -> "Tanpa nada"
                                st.tone in 1..3 -> "Nada ${st.tone}"
                                else -> s.tones.firstOrNull { it.id == st.tone }?.name ?: "Nada khusus"
                            },
                            15, P.dim
                        )
                    }
                    AppSwitch("Saklar nada", st.toneOn) { v ->
                        Repo.setSettings { it.copy(toneOn = v) }
                    }
                }
            }
        }'''
if old_section not in s:
    raise SystemExit("Existing notification tone section not found")
s = s.replace(old_section, new_section, 1)

dialog_anchor = '''    if (showBackupOptions) {'''
tone_dialog = '''    if (showToneOptions) {
        AppDialog(onDismiss = { showToneOptions = false }, scroll = true) {
            T("Nada notifikasi", 24, weight = FontWeight.Bold)
            Spacer(Modifier.height(8.dp))
            T("Pilih nada. Ketuk pilihan untuk mendengarkan contohnya.", 16, P.dim)
            Spacer(Modifier.height(12.dp))
            listOf(1, 2, 3).forEach { n ->
                Row(
                    Modifier.fillMaxWidth()
                        .clickable(
                            onClickLabel = "Pilih Nada $n",
                            role = Role.RadioButton
                        ) {
                            Repo.setSettings { it.copy(tone = n) }
                            Sound.play(ctx, n)
                            showToneOptions = false
                        }
                        .padding(vertical = 7.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    RadioButton(
                        selected = st.tone == n,
                        onClick = {
                            Repo.setSettings { it.copy(tone = n) }
                            Sound.play(ctx, n)
                            showToneOptions = false
                        },
                        colors = RadioButtonDefaults.colors(
                            selectedColor = P.accent,
                            unselectedColor = P.dim
                        )
                    )
                    T("Nada $n", 19)
                }
            }
            s.tones.forEach { ct ->
                Row(
                    Modifier.fillMaxWidth()
                        .combinedClickable(
                            onClick = {
                                Repo.setSettings { it.copy(tone = ct.id) }
                                Sound.play(ctx, ct.id)
                                showToneOptions = false
                            },
                            onLongClick = { toDelete = ct; showToneOptions = false },
                            onLongClickLabel = "Hapus nada ${ct.name}"
                        )
                        .padding(vertical = 7.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    RadioButton(
                        selected = st.tone == ct.id,
                        onClick = {
                            Repo.setSettings { it.copy(tone = ct.id) }
                            Sound.play(ctx, ct.id)
                            showToneOptions = false
                        },
                        colors = RadioButtonDefaults.colors(
                            selectedColor = P.accent,
                            unselectedColor = P.dim
                        )
                    )
                    T(ct.name, 19, maxLines = 1)
                }
            }
            Spacer(Modifier.height(12.dp))
            Button(
                onClick = { showToneOptions = false; onAddTone() },
                modifier = Modifier.fillMaxWidth(),
                colors = ButtonDefaults.buttonColors(containerColor = P.accent)
            ) { T("Tambah nada dari perangkat", 18, Color.White) }
            Spacer(Modifier.height(6.dp))
            TextButton(
                onClick = { showToneOptions = false },
                modifier = Modifier.fillMaxWidth()
            ) { T("Tutup", 18) }
        }
    }

    if (showBackupOptions) {'''
if dialog_anchor not in s:
    raise SystemExit("Dialog insertion point not found")
s = s.replace(dialog_anchor, tone_dialog, 1)

p.write_text(s, encoding="utf-8")
print("Notification tone picker moved into accessible popup with device audio import.")
