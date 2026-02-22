"""
Portuguese Verb Conjugator - Anki Add-on

Auto-generates flashcards with Portuguese verb conjugations.
"""

import os
import sys

# Add the add-on's own directory so sibling modules (conjugator, renderer)
# are importable as plain names regardless of how Anki loads the package.
_addon_dir = os.path.dirname(os.path.abspath(__file__))
if _addon_dir not in sys.path:
    sys.path.insert(0, _addon_dir)

# Add bundled dependencies to path
_vendor_dir = os.path.join(_addon_dir, "vendor")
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
        QHBoxLayout,
        QLabel,
        QLineEdit,
        QMessageBox,
        QPushButton,
        QWidget,
    )

    from conjugator import Tense, make_flash_card
    from renderer import render_back_html

    print("[pt_conjugator] loaded ok")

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

    # ---------------------------------------------------------------------------
    # Helper: build the conjugator row widget and wire up the click handler
    # ---------------------------------------------------------------------------
    def _make_conjugator_row(get_editor, parent: QWidget) -> QWidget:
        """Return a QWidget containing verb input, tense combo, and button.

        ``get_editor`` is a zero-argument callable that returns the current
        Editor instance at click time.
        """
        row = QWidget(parent)
        layout = QHBoxLayout(row)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(6)

        layout.addWidget(QLabel("PT Conj:"))

        verb_edit = QLineEdit()
        verb_edit.setPlaceholderText("Verb (e.g. falar)")
        verb_edit.setMaximumWidth(140)
        layout.addWidget(verb_edit)

        tense_combo = QComboBox()
        for tense in _TENSE_ORDER:
            tense_combo.addItem(tense.value, userData=tense)
        layout.addWidget(tense_combo)

        btn = QPushButton("Add Conjugation")
        layout.addWidget(btn)
        layout.addStretch()

        def _on_click() -> None:
            verb = verb_edit.text().strip().lower()
            if not verb:
                QMessageBox.warning(parent, "No verb", "Please enter a verb.")
                return

            tense: Tense = tense_combo.currentData()

            try:
                card = make_flash_card(verb, tense)
            except Exception as exc:
                QMessageBox.warning(
                    parent,
                    "Unknown verb",
                    f'Could not conjugate "{verb}".\n\nCheck the spelling and try again.\n\n({exc})',
                )
                return

            back_html = render_back_html(card)
            editor = get_editor()
            note = editor.note

            if len(note.fields) >= 2:
                note.fields[1] = back_html

            editor.loadNoteKeepingFocus()

        btn.clicked.connect(_on_click)
        return row

    # ---------------------------------------------------------------------------
    # Hook: add_cards_did_init
    # Embeds the conjugator row directly in the Add Cards dialog using native Qt.
    # This bypasses the webview toolbar entirely and is reliable on all versions.
    # ---------------------------------------------------------------------------
    def _on_add_cards_did_init(add_cards) -> None:
        print("[pt_conjugator] add_cards_did_init fired")
        try:
            from aqt.qt import QBoxLayout

            row = _make_conjugator_row(
                get_editor=lambda: add_cards.editor,
                parent=add_cards,
            )

            # Walk the widget/layout tree to find the first QBoxLayout
            # (QVBoxLayout/QHBoxLayout), which supports insertWidget.
            def _find_box_layout(widget):
                layout = widget.layout()
                if isinstance(layout, QBoxLayout):
                    return layout
                if layout is not None:
                    for i in range(layout.count()):
                        item = layout.itemAt(i)
                        if item and item.widget():
                            found = _find_box_layout(item.widget())
                            if found is not None:
                                return found
                return None

            # Prefer the generated form attribute (usually QVBoxLayout).
            form = getattr(add_cards, "form", None)
            box = None
            for attr in ("verticalLayout", "verticalLayout_2", "mainLayout"):
                candidate = getattr(form, attr, None)
                if isinstance(candidate, QBoxLayout):
                    box = candidate
                    break

            if box is None:
                box = _find_box_layout(add_cards)

            if box is not None:
                box.insertWidget(0, row)
                print("[pt_conjugator] row inserted successfully")
            else:
                # Diagnostic: log what we found so we can debug further.
                main = add_cards.layout()
                print(
                    f"[pt_conjugator] ERROR: no QBoxLayout found. "
                    f"add_cards.layout() type={type(main).__name__}"
                )
                if form is not None:
                    layout_attrs = [a for a in dir(form) if "layout" in a.lower()]
                    print(f"[pt_conjugator] form layout attrs: {layout_attrs}")
        except Exception:
            import traceback
            traceback.print_exc()

    gui_hooks.add_cards_did_init.append(_on_add_cards_did_init)

    # ---------------------------------------------------------------------------
    # Hook: editor_did_init_buttons (kept for older Anki versions)
    # ---------------------------------------------------------------------------
    def _add_conjugator_button(buttons: list, editor: Editor) -> list:
        print("[pt_conjugator] editor_did_init_buttons fired")
        try:
            btn = editor.addButton(
                icon="",
                cmd="pt_conjugator",
                func=lambda ed: None,  # handled via _links below
                tip="Add Portuguese verb conjugation",
                label="PT Conj",
            )
            editor._links["pt_conjugator"] = (
                lambda ed: ed.web.eval("alert('use the PT Conj row at the top of the dialog')")
            )
            return buttons + [btn]
        except Exception:
            import traceback
            traceback.print_exc()
            return buttons

    gui_hooks.editor_did_init_buttons.append(_add_conjugator_button)

except ImportError as e:
    # Running outside Anki (e.g. during tests) — skip UI registration.
    print(f"[pt_conjugator] skipping UI (ImportError: {e})")
