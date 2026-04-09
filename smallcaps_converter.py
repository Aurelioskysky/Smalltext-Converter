#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Small Caps Converter v3.3 Hotfix - YAML Escape Safe
Fix: \n, \t, \\, \" non vengono MAI convertiti. Struttura YAML 100% intatta.
Framework: PyQt6 | Dark/Light | Drag & Drop | Live Preview | Credits
"""

import sys
from pathlib import Path
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QGridLayout, QLabel, QLineEdit, QPushButton, QFileDialog,
                             QRadioButton, QCheckBox, QTextEdit, QGroupBox, QProgressBar,
                             QTabWidget, QPlainTextEdit, QMessageBox, QStatusBar, QSplitter,
                             QMenu)
from PyQt6.QtGui import QAction, QFont, QPalette, QColor, QTextCursor, QDragEnterEvent, QDropEvent
from PyQt6.QtCore import QThread, pyqtSignal, Qt, QTimer

# ========================
# 🔤 MOTORE DI CONVERSIONE (YAML-SAFE v2)
# ========================
SMALL_CAPS = {
    'a': 'ᴀ', 'b': 'ʙ', 'c': 'ᴄ', 'd': 'ᴅ', 'e': 'ᴇ',
    'f': 'ꜰ', 'g': 'ɢ', 'h': 'ʜ', 'i': 'ɪ', 'j': 'ᴊ',
    'k': 'ᴋ', 'l': 'ʟ', 'm': 'ᴍ', 'n': 'ɴ', 'o': 'ᴏ',
    'p': 'ᴘ', 'q': 'ǫ', 'r': 'ʀ', 's': 'ꜱ', 't': 'ᴛ',
    'u': 'ᴜ', 'v': 'ᴠ', 'w': 'ᴡ', 'x': 'x', 'y': 'ʏ',
    'z': 'ᴢ'
}
SMALL_CAPS.update({k.upper(): v for k, v in SMALL_CAPS.items()})
HEX_CHARS = set('0123456789abcdefABCDEF')
COLOR_CODES = set('0123456789aAbBcCdDeEfFkKlLmMnNoOrR')
ESCAPE_CHARS = set('ntr\\\"\'bfxuU0123456789') # Preserva \n, \t, \\, \", \u, ecc.

def convert_aware(text: str) -> str:
    result, i, n = [], 0, len(text)
    while i < n:
        c = text[i]
        # Placeholder {var}
        if c == '{':
            end = text.find('}', i)
            if end != -1: result.append(text[i:end+1]); i = end + 1; continue
        # Tag <...>
        if c == '<':
            end = text.find('>', i)
            if end != -1: result.append(text[i:end+1]); i = end + 1; continue
        # Color codes &X / &#RRGGBB
        if c == '&' and i + 1 < n:
            nxt = text[i+1]
            if nxt == '#' and i + 8 <= n and all(ch in HEX_CHARS for ch in text[i+2:i+8]):
                result.append(text[i:i+8]); i += 8; continue
            elif nxt in COLOR_CODES:
                result.append(text[i:i+2]); i += 2; continue
        # 🔑 FIX CRITICO: Salta QUALSIASI sequenza di escape (\n, \t, \\, \", \u, ecc.)
        if c == '\\' and i + 1 < n and text[i+1] in ESCAPE_CHARS:
            result.append(text[i:i+2])
            i += 2
            continue
        # Conversione lettera
        result.append(SMALL_CAPS.get(c, c))
        i += 1
    return ''.join(result)

def process_line(line: str) -> str:
    indent = len(line) - len(line.lstrip())
    prefix = " " * indent
    content = line.lstrip()
    if not content or content.startswith('#'): return line

    list_prefix = ""
    if content.startswith("- "):
        list_prefix = "- "
        content = content[2:]

    colon_idx = content.find(':')
    if colon_idx == -1:
        return prefix + list_prefix + convert_aware(content)

    key = content[:colon_idx+1]
    val_part = content[colon_idx+1:]
    val_stripped = val_part.lstrip()
    spacing = ' ' * (len(val_part) - len(val_stripped))

    if val_stripped.startswith(('|', '>', '|-', '>-', '|+', '>+')):
        return prefix + list_prefix + key + spacing + val_stripped

    if val_stripped.startswith('"'):
        i = 1
        while i < len(val_stripped):
            if val_stripped[i] == '\\' and i + 1 < len(val_stripped): i += 2; continue
            if val_stripped[i] == '"': break
            i += 1
        if i < len(val_stripped):
            return prefix + list_prefix + key + spacing + '"' + convert_aware(val_stripped[1:i]) + val_stripped[i:]

    if val_stripped.startswith("'"):
        i = 1
        while i < len(val_stripped):
            if val_stripped[i] == "'" and i + 1 < len(val_stripped) and val_stripped[i+1] == "'": i += 2; continue
            if val_stripped[i] == "'": break
            i += 1
        if i < len(val_stripped):
            return prefix + list_prefix + key + spacing + "'" + convert_aware(val_stripped[1:i]) + val_stripped[i:]

    comment_idx = -1
    for i, ch in enumerate(val_stripped):
        if ch == '#' and (i == 0 or val_stripped[i-1] == ' '):
            comment_idx = i; break
    if comment_idx != -1:
        return prefix + list_prefix + key + spacing + convert_aware(val_stripped[:comment_idx]) + val_stripped[comment_idx:]
    
    return prefix + list_prefix + key + spacing + convert_aware(val_stripped)

def process_config(content: str) -> str:
    lines = content.split('\n')
    result, in_block, block_indent = [], False, 0
    for line in lines:
        stripped = line.lstrip()
        indent = len(line) - len(stripped)
        if in_block:
            if indent > block_indent and stripped and not stripped.startswith('#'):
                result.append(' ' * indent + convert_aware(stripped)); continue
            else: in_block = False
        if not stripped or stripped.startswith('#'):
            result.append(line); continue
        if ': ' in line or stripped.endswith(':'):
            val_part = line.partition(':')[2]
            if val_part.lstrip().startswith(('|', '>', '|-', '>-', '|+', '>+')):
                in_block, block_indent = True, indent
                result.append(line); continue
        result.append(process_line(line))
    return '\n'.join(result)

# ========================
# 🧵 WORKER
# ========================
class FileWorker(QThread):
    log_signal = pyqtSignal(str, str)
    progress_signal = pyqtSignal(int, int)
    finished_signal = pyqtSignal(int)
    def __init__(self, files, inplace, create_backup):
        super().__init__()
        self.files, self.inplace, self.create_backup = files, inplace, create_backup
    def run(self):
        processed, total = 0, len(self.files)
        self.progress_signal.emit(0, total)
        for i, f in enumerate(self.files):
            try:
                content = f.read_text(encoding="utf-8")
                converted = process_config(content)
                if converted == content:
                    self.log_signal.emit(f"⏭️  {f.name} → Nessuna modifica.", "#AA7700"); continue
                if self.inplace:
                    if self.create_backup:
                        bak = f.with_suffix(f.suffix + ".bak")
                        bak.write_text(content, encoding="utf-8")
                    dest = f
                else:
                    dest = f.parent / f"{f.stem}_converted{f.suffix}"
                dest.write_text(converted, encoding="utf-8")
                self.log_signal.emit(f"✅ {f.name} → {dest.name}", "#008800")
                processed += 1
            except Exception as e:
                self.log_signal.emit(f"❌ Errore su {f.name}: {e}", "#CC0000")
            finally:
                self.progress_signal.emit(i + 1, total)
        self.finished_signal.emit(processed)

# ========================
# 🖥️ GUI
# ========================
class SmallCapsGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Small Caps Converter v3.3 Hotfix")
        self.resize(950, 700)
        self.is_dark = True
        self.worker = None
        self.preview_timer = QTimer(self)
        self.preview_timer.setSingleShot(True)
        self.preview_timer.timeout.connect(self._do_live_convert)
        self.setAcceptDrops(True)
        self.setup_ui()
        self.apply_theme()

    def setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(12)

        top = QHBoxLayout()
        top.addWidget(QLabel("⛏️ Small Caps Converter per Minecraft"))
        top.addStretch()
        self.theme_btn = QPushButton("🌙 Tema Scuro")
        self.theme_btn.setFixedWidth(130)
        self.theme_btn.clicked.connect(self.toggle_theme)
        self.info_btn = QPushButton("ℹ️ Info")
        self.info_btn.clicked.connect(self.show_credits)
        top.addWidget(self.info_btn)
        top.addWidget(self.theme_btn)
        main_layout.addLayout(top)

        self.tabs = QTabWidget()
        self.tabs.addTab(self.create_file_tab(), "📂 File / Cartella")
        self.tabs.addTab(self.create_text_tab(), "📝 Testo Manuale")
        main_layout.addWidget(self.tabs)

        self.statusBar().showMessage("✅ Pronto")
        self.statusBar().addPermanentWidget(QLabel("v3.3 | Dev: @skyyeah | MIT License"))

    def create_file_tab(self):
        w = QWidget()
        layout = QVBoxLayout(w)
        src_gb = QGroupBox("📂 Sorgente")
        src_layout = QGridLayout()
        self.mode_file = QRadioButton("File singolo")
        self.mode_folder = QRadioButton("Cartella (ricorsiva)")
        self.mode_folder.setChecked(True)
        self.input_edit = QLineEdit()
        self.input_edit.setPlaceholderText("Trascina qui file/cartella...")
        self.browse_btn = QPushButton("📁 Sfoglia")
        self.browse_btn.clicked.connect(self.browse_input)
        self.file_count_lbl = QLabel("File trovati: 0")
        self.file_count_lbl.setStyleSheet("color: #8ab4f8; font-weight: bold;")
        src_layout.addWidget(self.mode_file, 0, 0)
        src_layout.addWidget(self.mode_folder, 0, 1)
        src_layout.addWidget(self.input_edit, 1, 0, 1, 3)
        src_layout.addWidget(self.browse_btn, 1, 3)
        src_layout.addWidget(self.file_count_lbl, 2, 0, 1, 4)
        src_gb.setLayout(src_layout)
        layout.addWidget(src_gb)

        opt_gb = QGroupBox("⚙️ Opzioni")
        opt_layout = QHBoxLayout()
        self.inplace_cb = QCheckBox("Sovrascrivi originale")
        self.backup_cb = QCheckBox("Backup .bak")
        self.backup_cb.setChecked(True)
        self.inplace_cb.toggled.connect(self.backup_cb.setEnabled)
        self.ext_edit = QLineEdit(".yml, .yaml")
        opt_layout.addWidget(self.inplace_cb)
        opt_layout.addWidget(self.backup_cb)
        opt_layout.addWidget(QLabel("Est:"))
        opt_layout.addWidget(self.ext_edit, stretch=1)
        opt_gb.setLayout(opt_layout)
        layout.addWidget(opt_gb)

        self.progress = QProgressBar()
        layout.addWidget(self.progress)
        layout.addWidget(QLabel("📋 Log Operazioni:"))
        self.log_edit = QTextEdit()
        self.log_edit.setReadOnly(True)
        self.log_edit.setFont(QFont("Consolas", 10))
        layout.addWidget(self.log_edit, stretch=1)

        act_layout = QHBoxLayout()
        self.clear_log_btn = QPushButton("🗑️ Pulisci Log")
        self.clear_log_btn.clicked.connect(self.log_edit.clear)
        self.run_btn = QPushButton("🚀 AVVIA CONVERSIONE")
        self.run_btn.setStyleSheet("padding: 12px; font-size: 13px; font-weight: bold;")
        self.run_btn.clicked.connect(self.start_file_conversion)
        act_layout.addWidget(self.clear_log_btn)
        act_layout.addWidget(self.run_btn)
        layout.addLayout(act_layout)
        return w

    def create_text_tab(self):
        w = QWidget()
        layout = QVBoxLayout(w)
        ctrl = QHBoxLayout()
        self.live_preview_cb = QCheckBox("👁️ Anteprima in tempo reale")
        self.live_preview_cb.setChecked(True)
        self.live_preview_cb.stateChanged.connect(self._toggle_preview)
        self.paste_btn = QPushButton("📋 Incolla")
        self.paste_btn.clicked.connect(lambda: self.text_input.paste())
        self.convert_btn = QPushButton("🔄 Converti Ora")
        self.convert_btn.clicked.connect(self._do_live_convert)
        self.copy_btn = QPushButton("📤 Copia Risultato")
        self.copy_btn.clicked.connect(self.copy_result)
        ctrl.addWidget(self.live_preview_cb)
        ctrl.addWidget(self.paste_btn)
        ctrl.addStretch()
        ctrl.addWidget(self.convert_btn)
        ctrl.addWidget(self.copy_btn)
        layout.addLayout(ctrl)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        self.text_input = QPlainTextEdit()
        self.text_input.setFont(QFont("Consolas", 11))
        self.text_input.setPlaceholderText("Incolla config YAML qui (Ctrl+V o usa il pulsante)...")
        self.text_input.setContextMenuPolicy(Qt.ContextMenuPolicy.DefaultContextMenu)
        self.text_input.textChanged.connect(lambda: self.preview_timer.start(300) if self.live_preview_cb.isChecked() else None)
        splitter.addWidget(self.text_input)

        self.text_output = QPlainTextEdit()
        self.text_output.setFont(self.text_input.font())
        self.text_output.setReadOnly(True)
        splitter.addWidget(self.text_output)
        splitter.setSizes([450, 450])
        layout.addWidget(splitter)
        return w

    def toggle_theme(self):
        self.is_dark = not self.is_dark
        self.apply_theme()

    def apply_theme(self):
        self.theme_btn.setText("☀️ Tema Chiaro" if self.is_dark else "🌙 Tema Scuro")
        pal = QPalette()
        if self.is_dark:
            pal.setColor(QPalette.ColorRole.Window, QColor(22, 22, 24))
            pal.setColor(QPalette.ColorRole.WindowText, QColor(220, 220, 225))
            pal.setColor(QPalette.ColorRole.Base, QColor(30, 30, 33))
            pal.setColor(QPalette.ColorRole.Text, QColor(220, 220, 225))
            pal.setColor(QPalette.ColorRole.Button, QColor(45, 45, 50))
            pal.setColor(QPalette.ColorRole.ButtonText, QColor(220, 220, 225))
            qss = """
                QMainWindow { background-color: #161618; }
                QGroupBox { border: 1px solid #444; border-radius: 8px; margin-top: 10px; padding-top: 10px; font-weight: bold; color: #8ab4f8; }
                QGroupBox::title { subcontrol-origin: margin; padding: 0 10px; }
                QLineEdit, QPlainTextEdit, QTextEdit, QComboBox { background: #1e1e21; border: 1px solid #555; border-radius: 6px; padding: 8px; font-size: 11pt; }
                QPushButton { background: #2e7d32; color: #fff; border: none; padding: 8px 14px; border-radius: 6px; font-weight: 600; }
                QPushButton:hover { background: #388e3c; } QPushButton:pressed { background: #1b5e20; } QPushButton:disabled { background: #444; color: #888; }
                QTabWidget::pane { border: 1px solid #444; }
                QTabBar::tab { background: #2a2a2d; color: #ccc; padding: 10px 18px; border-top-left-radius: 6px; border-top-right-radius: 6px; margin-right: 2px; }
                QTabBar::tab:selected { background: #2e7d32; color: #fff; }
                QProgressBar { border: 1px solid #444; border-radius: 6px; text-align: center; background: #2a2a2d; }
                QProgressBar::chunk { background: #4CAF50; border-radius: 5px; }
                QSplitter::handle { background: #444; width: 4px; }
                QStatusBar { background: #1a1a1c; color: #8ab4f8; }
            """
        else:
            pal.setColor(QPalette.ColorRole.Window, QColor(240, 242, 245))
            pal.setColor(QPalette.ColorRole.WindowText, QColor(30, 30, 35))
            pal.setColor(QPalette.ColorRole.Base, QColor(255, 255, 255))
            pal.setColor(QPalette.ColorRole.Text, QColor(30, 30, 35))
            pal.setColor(QPalette.ColorRole.Button, QColor(230, 230, 235))
            pal.setColor(QPalette.ColorRole.ButtonText, QColor(30, 30, 35))
            qss = """
                QMainWindow { background-color: #f0f2f5; }
                QGroupBox { border: 1px solid #ccc; border-radius: 8px; margin-top: 10px; padding-top: 10px; font-weight: bold; color: #1a56db; }
                QGroupBox::title { subcontrol-origin: margin; padding: 0 10px; }
                QLineEdit, QPlainTextEdit, QTextEdit, QComboBox { background: #fff; border: 1px solid #ccc; border-radius: 6px; padding: 8px; font-size: 11pt; }
                QPushButton { background: #2e7d32; color: #fff; border: none; padding: 8px 14px; border-radius: 6px; font-weight: 600; }
                QPushButton:hover { background: #388e3c; } QPushButton:pressed { background: #1b5e20; } QPushButton:disabled { background: #ccc; color: #666; }
                QTabWidget::pane { border: 1px solid #ccc; }
                QTabBar::tab { background: #e5e7eb; color: #374151; padding: 10px 18px; border-top-left-radius: 6px; border-top-right-radius: 6px; margin-right: 2px; }
                QTabBar::tab:selected { background: #2e7d32; color: #fff; }
                QProgressBar { border: 1px solid #ccc; border-radius: 6px; text-align: center; background: #e5e7eb; }
                QProgressBar::chunk { background: #4CAF50; border-radius: 5px; }
                QSplitter::handle { background: #ccc; width: 4px; }
                QStatusBar { background: #e8eaed; color: #1a56db; }
            """
        QApplication.instance().setPalette(pal)
        self.setStyleSheet(qss)
        self.update()

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls(): event.acceptProposedAction()
    def dropEvent(self, event: QDropEvent):
        urls = event.mimeData().urls()
        if urls:
            path = urls[0].toLocalFile()
            self.input_edit.setText(path)
            if Path(path).is_file(): self.mode_file.setChecked(True)
            elif Path(path).is_dir(): self.mode_folder.setChecked(True)
            self._update_file_count()

    def browse_input(self):
        path = QFileDialog.getOpenFileName(self, "File", "", "YAML (*.yml *.yaml);;Tutti (*)")[0] if self.mode_file.isChecked() else QFileDialog.getExistingDirectory(self, "Cartella")
        if path: self.input_edit.setText(path); self._update_file_count()

    def _update_file_count(self):
        inp = self.input_edit.text().strip()
        if not inp or not Path(inp).exists(): self.file_count_lbl.setText("File trovati: 0"); return
        p = Path(inp).resolve()
        if p.is_file(): self.file_count_lbl.setText("File trovati: 1"); return
        exts = [e.strip() for e in self.ext_edit.text().split(',') if e.strip()]
        exts = [e if e.startswith('.') else f'.{e}' for e in exts]
        count = sum(1 for ext in exts for _ in p.rglob(f"*{ext}"))
        self.file_count_lbl.setText(f"File trovati: {count}")

    def _toggle_preview(self, state):
        if state == 2 and self.text_input.toPlainText().strip(): self.preview_timer.start(300)
        else: self.preview_timer.stop()

    def _do_live_convert(self):
        raw = self.text_input.toPlainText()
        if raw.strip():
            try: self.text_output.setPlainText(process_config(raw))
            except Exception as e: self.text_output.setPlainText(f"[Errore]: {e}")

    def copy_result(self):
        if self.text_output.toPlainText().strip():
            QApplication.clipboard().setText(self.text_output.toPlainText())
            self.statusBar().showMessage("📋 Copiato!", 3000)

    def show_credits(self):
        QMessageBox.information(self, "ℹ️ Crediti & Info",
            "<b>Small Caps Converter v3.3 Hotfix</b><br><br>"
            "🛠️ <b>Sviluppatore:</b> @skyyeah<br>"
            "📜 <b>Licenza:</b> MIT<br>"
            "🧩 <b>Framework:</b> PyQt6<br>"
            "🎯 <b>Funzionalità:</b><br>"
            "• Conversione a-z → small caps Unicode<br>"
            "• Preserva indentazione, commenti, escape \\n/\\t/\\\\<br>"
            "• Ignora placeholder {var}, tag <...>, color code &X/&#RRGGBB<br>"
            "• Anteprima live, Drag & Drop, Tema Chiaro/Scuro<br><br>"
            "🔗 <b>Repo:</b> github.com/skyyeah/smallcaps-converter"
        )

    def log(self, msg, color):
        self.log_edit.append(f'<span style="color:{color}">{msg}</span>')
        self.log_edit.moveCursor(QTextCursor.MoveOperation.End)

    def start_file_conversion(self):
        if self.worker and self.worker.isRunning():
            QMessageBox.warning(self, "Attenzione", "Conversione in corso.")
            return
        inp = self.input_edit.text().strip()
        if not inp or not Path(inp).exists():
            QMessageBox.critical(self, "Errore", "Percorso non valido.")
            return
        self.run_btn.setEnabled(False); self.browse_btn.setEnabled(False)
        self.progress.setValue(0); self.log_edit.clear()
        self.statusBar().showMessage("⏳ Inizializzazione...")
        try:
            p = Path(inp).resolve()
            files = [p] if p.is_file() else [f for ext in self.ext_edit.text().split(',') for f in p.rglob(f"*{ext.strip()}") if ext.strip()]
            if not files:
                self.log("⚠️ Nessun file trovato.", "#AA7700"); self.run_btn.setEnabled(True); self.browse_btn.setEnabled(True); return
            self.log(f"🔄 Avvio su {len(files)} file...", "#0055AA")
            self.statusBar().showMessage(f"Elaborazione di {len(files)} file...")
            self.worker = FileWorker(files, self.inplace_cb.isChecked(), self.backup_cb.isChecked() and self.inplace_cb.isChecked())
            self.worker.log_signal.connect(self.log)
            self.worker.progress_signal.connect(lambda c, t: self.progress.setValue(int(c/t*100)))
            self.worker.finished_signal.connect(lambda c: (self.log(f"\n🎉 {c} file convertiti.", "#008800"), self.run_btn.setEnabled(True), self.browse_btn.setEnabled(True), self.statusBar().showMessage(f"✅ Finito! {c} file.")))
            self.worker.start()
        except Exception as e:
            self.log(f"💥 {e}", "#CC0000"); self.run_btn.setEnabled(True); self.browse_btn.setEnabled(True)

def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    win = SmallCapsGUI()
    win.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()