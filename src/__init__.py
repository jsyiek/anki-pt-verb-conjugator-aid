"""
Portuguese Verb Conjugator - Anki Add-on

Auto-generates flashcards with Portuguese verb conjugations.
"""

import os
import sys

# Add bundled dependencies to path
_vendor_dir = os.path.join(os.path.dirname(__file__), "vendor")
if os.path.isdir(_vendor_dir):
    sys.path.insert(0, _vendor_dir)

# ---------------------------------------------------------------------------
# Anki UI — only activate when running inside Anki (aqt is available)
# ---------------------------------------------------------------------------
try:
    from aqt import gui_hooks
    from aqt.editor import Editor
    from aqt.qt import (
        QComboBox,
        QDialog,
        QHBoxLayout,
        QLabel,
        QLineEdit,
        QMessageBox,
        QPushButton,
        QSizePolicy,
        QVBoxLayout,
        Qt,
    )

    from conjugator import Tense, make_flash_card
    from renderer import render_back_html

    # Ordered list of tenses shown in the dropdown, matching the design doc.
    _TENSE_ORDER = [
        Tense.INDICATIVO_PRESENTE,
        Tense.INDICATIVO_IMPERFEITO,
        Tense.INDICATIVO_PERFEITO,
        Tense.INDICATIVO_FUTURO,
        Tense.INDICATIVO_MAIS_QUE_PERFEITO,
        Tense.CONJUNTIVO_PRESENTE,
        Tense.CONJUNTIVO_IMPERFEITO,
        Tense.CONJUNTIVO_FUTURO,
        Tense.CONDICIONAL,
        Tense.IMPERATIVO,
        Tense.GERUNDIO,
        Tense.INFINITIVO,
        Tense.PARTICIPIO,
    ]

    class ConjugatorDialog(QDialog):
        """Small dialog for entering a verb + tense and auto-filling the card."""

        def __init__(self, editor: Editor, parent=None):
            super().__init__(parent)
            self._editor = editor
            self.setWindowTitle("Add Portuguese Conjugation")
            self._build_ui()

        def _build_ui(self) -> None:
            root = QVBoxLayout(self)
            root.setSpacing(8)
            root.setContentsMargins(12, 12, 12, 12)

            # --- Verb row ---
            verb_row = QHBoxLayout()
            verb_label = QLabel("Verb:")
            verb_label.setFixedWidth(44)
            self._verb_edit = QLineEdit()
            self._verb_edit.setPlaceholderText("e.g. falar")
            verb_row.addWidget(verb_label)
            verb_row.addWidget(self._verb_edit)
            root.addLayout(verb_row)

            # --- Tense row ---
            tense_row = QHBoxLayout()
            tense_label = QLabel("Tense:")
            tense_label.setFixedWidth(44)
            self._tense_combo = QComboBox()
            for tense in _TENSE_ORDER:
                self._tense_combo.addItem(tense.value, userData=tense)
            tense_row.addWidget(tense_label)
            tense_row.addWidget(self._tense_combo)
            root.addLayout(tense_row)

            # --- Button row ---
            btn_row = QHBoxLayout()
            btn_row.addStretch()
            self._add_btn = QPushButton("Add Conjugation")
            self._add_btn.setDefault(True)
            self._add_btn.clicked.connect(self._on_add)
            btn_row.addWidget(self._add_btn)
            root.addLayout(btn_row)

            self._verb_edit.setFocus()

        def _on_add(self) -> None:
            verb = self._verb_edit.text().strip().lower()
            if not verb:
                QMessageBox.warning(self, "No verb", "Please enter a verb.")
                return

            tense: Tense = self._tense_combo.currentData()

            try:
                card = make_flash_card(verb, tense)
            except Exception as exc:
                QMessageBox.warning(
                    self,
                    "Unknown verb",
                    f"Could not conjugate \"{verb}\".\n\nCheck the spelling and try again.\n\n({exc})",
                )
                return

            back_html = render_back_html(card)
            note = self._editor.note

            if len(note.fields) >= 1:
                note.fields[0] = card.front
            if len(note.fields) >= 2:
                note.fields[1] = back_html

            self._editor.loadNoteKeepingFocus()
            self.accept()

    # --- Register editor toolbar button ---

    def _add_conjugator_button(buttons: list, editor: Editor) -> list:
        btn = editor.addButton(
            icon=None,
            cmd="pt_conjugator",
            func=lambda ed: ConjugatorDialog(ed, ed.widget).exec(),
            tip="Add Portuguese verb conjugation (PT Conj)",
            label="PT Conj",
            keys=None,
        )
        return buttons + [btn]

    gui_hooks.editor_did_init_buttons.append(_add_conjugator_button)

except ImportError:
    # Running outside Anki (e.g. during tests) — skip UI registration.
    pass
