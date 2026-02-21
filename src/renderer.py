"""HTML renderer for FlashCard → Anki card field content.

Converts the renderer-agnostic CardSpan/CardEntry/FlashCard structures
produced by conjugator.make_flash_card() into an HTML string suitable
for pasting into an Anki card field.

Design-doc formatting rules:
  Regular conjugation  → root (plain) + ending (<b>bold</b>)
  Irregular conjugation → full word (<b><i><u>underlined</u></i></b>)
  Negative imperativo  → "não " (plain) + root (plain) + ending (<b>bold</b>)
"""

import html as _html

from conjugator import CardEntry, CardSpan, FlashCard

# Labels belonging to the five standard subject slots.  These are omitted
# in the rendered output so the card matches the design-doc example:
#   Falar (fal<b>o</b>, fal<b>as</b>, fal<b>a</b>, fal<b>amos</b>, fal<b>am</b>)
# Non-standard labels (Imperativo "tu+" / "tu−") are shown inline.
_STANDARD_LABELS = {"eu", "tu", "você/ele/ela", "nós", "vocês/eles/elas", ""}


def _span_to_html(span: CardSpan) -> str:
    text = _html.escape(span.text)
    if span.bold and span.italic and span.underline:
        return f"<b><i><u>{text}</u></i></b>"
    if span.bold:
        return f"<b>{text}</b>"
    return text


def _entry_to_html(entry: CardEntry) -> str:
    conj = "".join(_span_to_html(s) for s in entry.spans)
    if entry.subject_label not in _STANDARD_LABELS:
        label = _html.escape(entry.subject_label)
        return f"<i>{label}</i>:&nbsp;{conj}"
    return conj


def render_back_html(card: FlashCard) -> str:
    """Return the HTML string for the back field of an Anki card.

    Format: ``VerbTitle (entry1, entry2, …)``

    Example outputs:
      ``Falar (fal<b>o</b>, fal<b>as</b>, fal<b>a</b>, fal<b>amos</b>, fal<b>am</b>)``
      ``Fazer (<b><i><u>faço</u></i></b>, faz<b>es</b>, …)``
    """
    parts = [_entry_to_html(e) for e in card.entries]
    title = _html.escape(card.back_title)
    return f"{title} ({', '.join(parts)})"
