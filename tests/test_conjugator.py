import pytest

from conjugator import (
    CardEntry,
    CardSpan,
    ConjugationResult,
    FlashCard,
    SubTense,
    Subject,
    Tense,
    VerbEnding,
    conjugate_verb,
    get_verb_ending,
    get_verb_root,
    is_irregular,
    make_flash_card,
)


# ---------------------------------------------------------------------------
# get_verb_root
# ---------------------------------------------------------------------------

def test_get_verb_root():
    assert get_verb_root("falar") == "fal"
    assert get_verb_root("poder") == "pod"
    assert get_verb_root("colorir") == "color"


# ---------------------------------------------------------------------------
# get_verb_ending
# ---------------------------------------------------------------------------

def test_get_verb_ending():
    assert get_verb_ending("falar") == VerbEnding.ar
    assert get_verb_ending("comer") == VerbEnding.er
    assert get_verb_ending("colorir") == VerbEnding.ir
    assert get_verb_ending("pôr") == VerbEnding.other


# ---------------------------------------------------------------------------
# is_irregular
# ---------------------------------------------------------------------------

def test_is_irregular_regular_ar():
    # "falas" = root "fal" + suffix "as" (ar, Presente, tu) → regular
    assert is_irregular("falas", "fal", VerbEnding.ar, SubTense.IndicativoPresente, Subject.tu) is False


def test_is_irregular_regular_er():
    # "comemos" = root "com" + suffix "emos" (er, Presente, nós) → regular
    assert is_irregular("comemos", "com", VerbEnding.er, SubTense.IndicativoPresente, Subject.nos) is False


def test_is_irregular_irregular():
    # "posso" ≠ "pod" + "o" = "podo" → irregular
    assert is_irregular("posso", "pod", VerbEnding.er, SubTense.IndicativoPresente, Subject.eu) is True


def test_is_irregular_other_ending():
    # VerbEnding.other → always irregular regardless of form
    assert is_irregular("ponho", "pô", VerbEnding.other, SubTense.IndicativoPresente, Subject.eu) is True


# ---------------------------------------------------------------------------
# conjugate_verb — falar (fully regular -ar)
# ---------------------------------------------------------------------------

def test_conjugate_falar_presente():
    result = conjugate_verb("falar", Tense.INDICATIVO_PRESENTE)
    assert len(result.entries) == 5

    expected = [
        ("eu", "falo", False),
        ("tu", "falas", False),
        ("você/ele/ela", "fala", False),
        ("nós", "falamos", False),
        ("vocês/eles/elas", "falam", False),
    ]
    for entry, (label, conj, irr) in zip(result.entries, expected):
        assert entry.subject_label == label
        assert entry.conjugation == conj
        assert entry.is_irregular is irr


# ---------------------------------------------------------------------------
# conjugate_verb — fazer (partially irregular -er)
# ---------------------------------------------------------------------------

def test_conjugate_fazer_presente():
    result = conjugate_verb("fazer", Tense.INDICATIVO_PRESENTE)
    by_label = {e.subject_label: e for e in result.entries}

    # faço ≠ faz + o = "fazo" → irregular
    assert by_label["eu"].conjugation == "faço"
    assert by_label["eu"].is_irregular is True

    # fazes = faz + es → regular
    assert by_label["tu"].conjugation == "fazes"
    assert by_label["tu"].is_irregular is False

    # faz ≠ faz + e = "faze" → irregular
    assert by_label["você/ele/ela"].conjugation == "faz"
    assert by_label["você/ele/ela"].is_irregular is True

    # fazemos = faz + emos → regular
    assert by_label["nós"].conjugation == "fazemos"
    assert by_label["nós"].is_irregular is False

    # fazem = faz + em → regular
    assert by_label["vocês/eles/elas"].conjugation == "fazem"
    assert by_label["vocês/eles/elas"].is_irregular is False


# ---------------------------------------------------------------------------
# conjugate_verb — poder (irregular eu)
# ---------------------------------------------------------------------------

def test_conjugate_poder_presente():
    result = conjugate_verb("poder", Tense.INDICATIVO_PRESENTE)
    eu_entry = result.entries[0]
    assert eu_entry.subject_label == "eu"
    assert eu_entry.conjugation == "posso"
    assert eu_entry.is_irregular is True


# ---------------------------------------------------------------------------
# ConjugationResult dataclass structure
# ---------------------------------------------------------------------------

def test_conjugate_result_dataclass():
    result = conjugate_verb("falar", Tense.INDICATIVO_PRESENTE)
    assert isinstance(result, ConjugationResult)
    assert result.verb == "falar"
    assert result.root == "fal"
    assert result.tense == Tense.INDICATIVO_PRESENTE
    assert isinstance(result.entries, list)
    assert len(result.entries) > 0


# ---------------------------------------------------------------------------
# vós must never appear
# ---------------------------------------------------------------------------

def test_no_vos_subject():
    result = conjugate_verb("falar", Tense.INDICATIVO_PRESENTE)
    for entry in result.entries:
        assert "vós" not in entry.subject_label


# ===========================================================================
# make_flash_card
# ===========================================================================

# ---------------------------------------------------------------------------
# FlashCard metadata
# ---------------------------------------------------------------------------

def test_flash_card_metadata_falar():
    card = make_flash_card("falar", Tense.INDICATIVO_PRESENTE)
    assert isinstance(card, FlashCard)
    assert card.verb == "falar"
    assert card.tense == Tense.INDICATIVO_PRESENTE
    assert card.back_title == "Falar"
    assert "Falar" in card.front
    assert "Indicativo Presente" in card.front


def test_flash_card_entry_count_falar_presente():
    card = make_flash_card("falar", Tense.INDICATIVO_PRESENTE)
    assert len(card.entries) == 5  # eu, tu, ele, nós, eles


def test_flash_card_subject_labels_falar_presente():
    card = make_flash_card("falar", Tense.INDICATIVO_PRESENTE)
    labels = [e.subject_label for e in card.entries]
    assert labels == ["eu", "tu", "você/ele/ela", "nós", "vocês/eles/elas"]


# ---------------------------------------------------------------------------
# Spans for regular entries
# ---------------------------------------------------------------------------

def test_flash_card_regular_entry_two_spans():
    # "falas": root "fal" + bold ending "as"
    card = make_flash_card("falar", Tense.INDICATIVO_PRESENTE)
    tu_entry = card.entries[1]  # tu
    assert tu_entry.is_irregular is False
    assert len(tu_entry.spans) == 2
    root_span, ending_span = tu_entry.spans
    assert root_span.text == "fal"
    assert root_span.bold is False
    assert ending_span.text == "as"
    assert ending_span.bold is True
    assert ending_span.italic is False
    assert ending_span.underline is False


def test_flash_card_regular_spans_reconstruct_word():
    # Concatenating span texts must always reproduce the full conjugation
    card = make_flash_card("falar", Tense.INDICATIVO_PRESENTE)
    expected = ["falo", "falas", "fala", "falamos", "falam"]
    for entry, word in zip(card.entries, expected):
        assert "".join(s.text for s in entry.spans) == word


# ---------------------------------------------------------------------------
# Spans for irregular entries
# ---------------------------------------------------------------------------

def test_flash_card_irregular_entry_one_span():
    # "faço" is irregular for fazer eu
    card = make_flash_card("fazer", Tense.INDICATIVO_PRESENTE)
    eu_entry = card.entries[0]
    assert eu_entry.is_irregular is True
    assert len(eu_entry.spans) == 1
    span = eu_entry.spans[0]
    assert span.text == "faço"
    assert span.bold is True
    assert span.italic is True
    assert span.underline is True


def test_flash_card_mixed_regular_irregular_fazer():
    # fazer presente: faço(irr), fazes(reg), faz(irr), fazemos(reg), fazem(reg)
    card = make_flash_card("fazer", Tense.INDICATIVO_PRESENTE)
    irregulars = {e.subject_label: e.is_irregular for e in card.entries}
    assert irregulars["eu"] is True
    assert irregulars["tu"] is False
    assert irregulars["você/ele/ela"] is True
    assert irregulars["nós"] is False
    assert irregulars["vocês/eles/elas"] is False


# ---------------------------------------------------------------------------
# Imperativo — "não " prefix handling
# ---------------------------------------------------------------------------

def test_flash_card_imperativo_entry_labels():
    card = make_flash_card("falar", Tense.IMPERATIVO)
    labels = [e.subject_label for e in card.entries]
    assert labels == ["tu", "tu", "você/ele/ela", "nós", "vocês/eles/elas"]


def test_flash_card_imperativo_negativo_prefix_span():
    # negative tu entry for regular "falar": "não " + "fal" + bold("es")
    card = make_flash_card("falar", Tense.IMPERATIVO)
    neg_tu = card.entries[1]  # negative tu (index 1)
    assert neg_tu.is_irregular is False
    assert len(neg_tu.spans) == 3
    assert neg_tu.spans[0].text == "não "
    assert neg_tu.spans[0].bold is False
    assert neg_tu.spans[1].text == "fal"
    assert neg_tu.spans[2].text == "es"
    assert neg_tu.spans[2].bold is True


def test_flash_card_imperativo_negativo_irregular_nao_not_bold():
    # For an irregular verb, "não " must still be a plain span —
    # only the verb form itself gets bold+italic+underline.
    card = make_flash_card("fazer", Tense.IMPERATIVO)
    neg_tu = card.entries[1]  # tu−
    assert neg_tu.is_irregular is True
    assert len(neg_tu.spans) == 2
    assert neg_tu.spans[0].text == "não "
    assert neg_tu.spans[0].bold is False
    assert neg_tu.spans[0].italic is False
    assert neg_tu.spans[1].bold is True
    assert neg_tu.spans[1].italic is True
    assert neg_tu.spans[1].underline is True


# ---------------------------------------------------------------------------
# Single-form tenses
# ---------------------------------------------------------------------------

def test_flash_card_gerundio_single_entry():
    card = make_flash_card("falar", Tense.GERUNDIO)
    assert len(card.entries) == 1
    entry = card.entries[0]
    assert entry.subject_label == ""
    assert entry.is_irregular is False
    assert "".join(s.text for s in entry.spans) == "falando"
    # ending "ando" should be bold
    assert entry.spans[-1].text == "ando"
    assert entry.spans[-1].bold is True


def test_flash_card_participio_single_entry():
    card = make_flash_card("falar", Tense.PARTICIPIO)
    assert len(card.entries) == 1
    assert "".join(s.text for s in card.entries[0].spans) == "falado"


# ---------------------------------------------------------------------------
# Future and conditional — split at infinitive, not stem
# ---------------------------------------------------------------------------

def test_flash_card_futuro_ar_split_at_infinitive():
    # "falarei" should split as falar + *ei*, not fal + *arei*
    card = make_flash_card("falar", Tense.INDICATIVO_FUTURO)
    eu_entry = card.entries[0]
    assert eu_entry.is_irregular is False
    assert len(eu_entry.spans) == 2
    assert eu_entry.spans[0].text == "falar"
    assert eu_entry.spans[0].bold is False
    assert eu_entry.spans[1].text == "ei"
    assert eu_entry.spans[1].bold is True


def test_flash_card_futuro_er_split_at_infinitive():
    # "comerei" should split as comer + *ei*
    card = make_flash_card("comer", Tense.INDICATIVO_FUTURO)
    eu_entry = card.entries[0]
    assert eu_entry.is_irregular is False
    assert eu_entry.spans[0].text == "comer"
    assert eu_entry.spans[1].text == "ei"
    assert eu_entry.spans[1].bold is True


def test_flash_card_futuro_ir_split_at_infinitive():
    # "partirei" should split as partir + *ei*
    card = make_flash_card("partir", Tense.INDICATIVO_FUTURO)
    eu_entry = card.entries[0]
    assert eu_entry.is_irregular is False
    assert eu_entry.spans[0].text == "partir"
    assert eu_entry.spans[1].text == "ei"
    assert eu_entry.spans[1].bold is True


def test_flash_card_futuro_spans_reconstruct_word():
    # Concatenating spans must still reproduce the full conjugated form
    card = make_flash_card("falar", Tense.INDICATIVO_FUTURO)
    expected_words = ["falarei", "falarás", "falará", "falaremos", "falarão"]
    for entry, word in zip(card.entries, expected_words):
        assert "".join(s.text for s in entry.spans) == word


def test_flash_card_futuro_all_regular_ar_entries():
    card = make_flash_card("falar", Tense.INDICATIVO_FUTURO)
    for entry in card.entries:
        assert entry.is_irregular is False
        # Every regular entry splits at "falar"
        assert entry.spans[0].text == "falar"
        assert entry.spans[1].bold is True


def test_flash_card_condicional_ar_split_at_infinitive():
    # "falaria" should split as falar + *ia*, not fal + *aria*
    card = make_flash_card("falar", Tense.CONDICIONAL)
    eu_entry = card.entries[0]
    assert eu_entry.is_irregular is False
    assert len(eu_entry.spans) == 2
    assert eu_entry.spans[0].text == "falar"
    assert eu_entry.spans[0].bold is False
    assert eu_entry.spans[1].text == "ia"
    assert eu_entry.spans[1].bold is True


def test_flash_card_condicional_er_split_at_infinitive():
    # "comeria" should split as comer + *ia*
    card = make_flash_card("comer", Tense.CONDICIONAL)
    eu_entry = card.entries[0]
    assert eu_entry.is_irregular is False
    assert eu_entry.spans[0].text == "comer"
    assert eu_entry.spans[1].text == "ia"
    assert eu_entry.spans[1].bold is True


def test_flash_card_condicional_all_regular_ar_entries():
    card = make_flash_card("falar", Tense.CONDICIONAL)
    for entry in card.entries:
        assert entry.is_irregular is False
        assert entry.spans[0].text == "falar"
        assert entry.spans[1].bold is True


def test_flash_card_futuro_irregular_verb_full_decoration():
    # fazer future is irregular (farei ≠ fazerei) — full bold+italic+underline span
    card = make_flash_card("fazer", Tense.INDICATIVO_FUTURO)
    for entry in card.entries:
        assert entry.is_irregular is True
        assert len(entry.spans) == 1
        assert entry.spans[0].bold is True
        assert entry.spans[0].italic is True
        assert entry.spans[0].underline is True


# ---------------------------------------------------------------------------
# Conjuntivo Futuro — split at eu base form, personal endings "es"/"mos"/"em"
# ---------------------------------------------------------------------------

def test_flash_card_conjuntivo_futuro_regular_split_at_infinitive():
    # andar: eu/ele = "andar" (no suffix), tu = andar+*es*, nós = andar+*mos*, eles = andar+*em*
    card = make_flash_card("andar", Tense.CONJUNTIVO_FUTURO)
    by_label = {e.subject_label: e for e in card.entries}

    # eu and ele have empty personal ending — spans reconstruct to bare base
    for label in ("eu", "você/ele/ela"):
        entry = by_label[label]
        assert entry.is_irregular is False
        assert "".join(s.text for s in entry.spans) == "andar"

    # tu → andar + *es*
    tu = by_label["tu"]
    assert tu.is_irregular is False
    assert tu.spans[0].text == "andar"
    assert tu.spans[0].bold is False
    assert tu.spans[1].text == "es"
    assert tu.spans[1].bold is True

    # nós → andar + *mos*
    nos = by_label["nós"]
    assert nos.spans[0].text == "andar"
    assert nos.spans[1].text == "mos"
    assert nos.spans[1].bold is True

    # eles → andar + *em*
    eles = by_label["vocês/eles/elas"]
    assert eles.spans[0].text == "andar"
    assert eles.spans[1].text == "em"
    assert eles.spans[1].bold is True


def test_flash_card_conjuntivo_futuro_irregular_base():
    # estar: base is "estiver", personal endings still "es"/"mos"/"em"
    card = make_flash_card("estar", Tense.CONJUNTIVO_FUTURO)
    by_label = {e.subject_label: e for e in card.entries}

    tu = by_label["tu"]
    assert tu.is_irregular is False
    assert tu.spans[0].text == "estiver"
    assert tu.spans[1].text == "es"
    assert tu.spans[1].bold is True

    nos = by_label["nós"]
    assert nos.spans[0].text == "estiver"
    assert nos.spans[1].text == "mos"
    assert nos.spans[1].bold is True
