"""Portuguese Verb Conjugation Module.

Provides conjugation lookup via mlconjug3, with regularity detection,
and flash-card data structures ready for rendering.
"""

from __future__ import annotations

import enum
import warnings
from dataclasses import dataclass, field


class Category(str, enum.Enum):
    Indicativo = "Indicativo"
    Conjuntivo = "Conjuntivo"
    Condicional = "Condicional"
    Imperativo = "Imperativo"
    Gerundio = "Gerúndio"
    Infinitivo = "Infinitivo"
    Participio = "Particípio"


class SubTense(str, enum.Enum):
    IndicativoPresente             = "Indicativo presente"
    IndicativoImperfeito           = "Indicativo pretérito imperfeito"
    IndicativoPerfeitoSimples      = "Indicativo pretérito perfeito simples"
    IndicativoFuturo               = "Indicativo Futuro do Presente Simples"
    IndicativoMaisQuePerfeito      = "Indicativo Pretérito Mais que Perfeito Simples"
    ConjuntivoPresente             = "Conjuntivo  Subjuntivo Presente"   # note: double space
    ConjuntivoImperfeito           = "Conjuntivo  Subjuntivo Pretérito Imperfeito"
    ConjuntivoFuturo               = "Conjuntivo  Subjuntivo Futuro Simples"
    CondicionalFuturo              = "Condicional Futuro do Pretérito Simples"
    ImperativoAfirmativo           = "Imperativo Afirmativo"
    ImperativoNegativo             = "Imperativo Negativo"
    GerundioGerundio               = "Gerúndio Gerúndio"
    InfinitivoPessoalPresente      = "Infinitivo Pessoal Presente"
    ParticipioPasticipo            = "Particípio Particípio"


class Subject(str, enum.Enum):
    eu   = "eu"
    tu   = "tu"
    ele  = "ele"   # represents você/ele/ela
    nos  = "nós"
    eles = "eles"  # represents vocês/eles/elas


class VerbEnding(str, enum.Enum):
    ar    = "ar"
    er    = "er"
    ir    = "ir"
    other = "other"  # e.g., 'pôr' → all-irregular


class Tense(str, enum.Enum):
    INDICATIVO_PRESENTE          = "Indicativo Presente"
    INDICATIVO_IMPERFEITO        = "Indicativo Pretérito Imperfeito"
    INDICATIVO_PERFEITO          = "Indicativo Pretérito Perfeito Simples"
    INDICATIVO_FUTURO            = "Indicativo Futuro do Presente Simples"
    INDICATIVO_MAIS_QUE_PERFEITO = "Indicativo Pretérito Mais que Perfeito Simples"
    CONJUNTIVO_PRESENTE          = "Conjuntivo Presente"
    CONJUNTIVO_IMPERFEITO        = "Conjuntivo Pretérito Imperfeito"
    CONJUNTIVO_FUTURO            = "Conjuntivo Futuro Simples"
    CONDICIONAL                  = "Condicional"
    IMPERATIVO                   = "Imperativo"
    GERUNDIO                     = "Gerúndio"
    INFINITIVO                   = "Infinitivo Pessoal Presente"
    PARTICIPIO                   = "Particípio"


TENSE_TO_SUBTENSES: dict[Tense, list[SubTense]] = {
    Tense.INDICATIVO_PRESENTE:          [SubTense.IndicativoPresente],
    Tense.INDICATIVO_IMPERFEITO:        [SubTense.IndicativoImperfeito],
    Tense.INDICATIVO_PERFEITO:          [SubTense.IndicativoPerfeitoSimples],
    Tense.INDICATIVO_FUTURO:            [SubTense.IndicativoFuturo],
    Tense.INDICATIVO_MAIS_QUE_PERFEITO: [SubTense.IndicativoMaisQuePerfeito],
    Tense.CONJUNTIVO_PRESENTE:          [SubTense.ConjuntivoPresente],
    Tense.CONJUNTIVO_IMPERFEITO:        [SubTense.ConjuntivoImperfeito],
    Tense.CONJUNTIVO_FUTURO:            [SubTense.ConjuntivoFuturo],
    Tense.CONDICIONAL:                  [SubTense.CondicionalFuturo],
    Tense.IMPERATIVO:                   [SubTense.ImperativoAfirmativo, SubTense.ImperativoNegativo],
    Tense.GERUNDIO:                     [SubTense.GerundioGerundio],
    Tense.INFINITIVO:                   [SubTense.InfinitivoPessoalPresente],
    Tense.PARTICIPIO:                   [SubTense.ParticipioPasticipo],
}

SUBTENSE_TO_CATEGORY: dict[SubTense, Category] = {
    SubTense.IndicativoPresente:        Category.Indicativo,
    SubTense.IndicativoImperfeito:      Category.Indicativo,
    SubTense.IndicativoPerfeitoSimples: Category.Indicativo,
    SubTense.IndicativoFuturo:          Category.Indicativo,
    SubTense.IndicativoMaisQuePerfeito: Category.Indicativo,
    SubTense.ConjuntivoPresente:        Category.Conjuntivo,
    SubTense.ConjuntivoImperfeito:      Category.Conjuntivo,
    SubTense.ConjuntivoFuturo:          Category.Conjuntivo,
    SubTense.CondicionalFuturo:         Category.Condicional,
    SubTense.ImperativoAfirmativo:      Category.Imperativo,
    SubTense.ImperativoNegativo:        Category.Imperativo,
    SubTense.GerundioGerundio:          Category.Gerundio,
    SubTense.InfinitivoPessoalPresente: Category.Infinitivo,
    SubTense.ParticipioPasticipo:       Category.Participio,
}

SUBJECT_LABELS: dict[Subject, str] = {
    Subject.eu:   "eu",
    Subject.tu:   "tu",
    Subject.ele:  "você/ele/ela",
    Subject.nos:  "nós",
    Subject.eles: "vocês/eles/elas",
}

# mlconjug3 uses positional keys for Imperativo instead of pronouns
_IMPERATIVO_KEY_TO_SUBJECT: dict[str, Subject] = {
    "2s": Subject.tu,
    "3s": Subject.ele,
    "1p": Subject.nos,
    "3p": Subject.eles,
}

# Regular conjugation suffixes: full_form = root + suffix
# VerbEnding.other is absent → always irregular
PRIMITIVE_CONJUGATIONS: dict[VerbEnding, dict[SubTense, dict[Subject, str]]] = {
    VerbEnding.ar: {
        SubTense.IndicativoPresente: {
            Subject.eu:   "o",
            Subject.tu:   "as",
            Subject.ele:  "a",
            Subject.nos:  "amos",
            Subject.eles: "am",
        },
        SubTense.IndicativoImperfeito: {
            Subject.eu:   "ava",
            Subject.tu:   "avas",
            Subject.ele:  "ava",
            Subject.nos:  "ávamos",
            Subject.eles: "avam",
        },
        SubTense.IndicativoPerfeitoSimples: {
            Subject.eu:   "ei",
            Subject.tu:   "aste",
            Subject.ele:  "ou",
            Subject.nos:  "amos",
            Subject.eles: "aram",
        },
        SubTense.IndicativoFuturo: {
            Subject.eu:   "arei",
            Subject.tu:   "arás",
            Subject.ele:  "ará",
            Subject.nos:  "aremos",
            Subject.eles: "arão",
        },
        SubTense.IndicativoMaisQuePerfeito: {
            Subject.eu:   "ara",
            Subject.tu:   "aras",
            Subject.ele:  "ara",
            Subject.nos:  "áramos",
            Subject.eles: "aram",
        },
        SubTense.ConjuntivoPresente: {
            Subject.eu:   "e",
            Subject.tu:   "es",
            Subject.ele:  "e",
            Subject.nos:  "emos",
            Subject.eles: "em",
        },
        SubTense.ConjuntivoImperfeito: {
            Subject.eu:   "asse",
            Subject.tu:   "asses",
            Subject.ele:  "asse",
            Subject.nos:  "ássemos",
            Subject.eles: "assem",
        },
        SubTense.ConjuntivoFuturo: {
            Subject.eu:   "ar",
            Subject.tu:   "ares",
            Subject.ele:  "ar",
            Subject.nos:  "armos",
            Subject.eles: "arem",
        },
        SubTense.CondicionalFuturo: {
            Subject.eu:   "aria",
            Subject.tu:   "arias",
            Subject.ele:  "aria",
            Subject.nos:  "aríamos",
            Subject.eles: "ariam",
        },
        SubTense.ImperativoAfirmativo: {
            Subject.tu:   "a",
            Subject.ele:  "e",
            Subject.nos:  "emos",
            Subject.eles: "em",
        },
        SubTense.ImperativoNegativo: {
            Subject.tu:   "es",
            Subject.ele:  "e",
            Subject.nos:  "emos",
            Subject.eles: "em",
        },
    },
    VerbEnding.er: {
        SubTense.IndicativoPresente: {
            Subject.eu:   "o",
            Subject.tu:   "es",
            Subject.ele:  "e",
            Subject.nos:  "emos",
            Subject.eles: "em",
        },
        SubTense.IndicativoImperfeito: {
            Subject.eu:   "ia",
            Subject.tu:   "ias",
            Subject.ele:  "ia",
            Subject.nos:  "íamos",
            Subject.eles: "iam",
        },
        SubTense.IndicativoPerfeitoSimples: {
            Subject.eu:   "i",
            Subject.tu:   "este",
            Subject.ele:  "eu",
            Subject.nos:  "emos",
            Subject.eles: "eram",
        },
        SubTense.IndicativoFuturo: {
            Subject.eu:   "erei",
            Subject.tu:   "erás",
            Subject.ele:  "erá",
            Subject.nos:  "eremos",
            Subject.eles: "erão",
        },
        SubTense.IndicativoMaisQuePerfeito: {
            Subject.eu:   "era",
            Subject.tu:   "eras",
            Subject.ele:  "era",
            Subject.nos:  "êramos",
            Subject.eles: "eram",
        },
        SubTense.ConjuntivoPresente: {
            Subject.eu:   "a",
            Subject.tu:   "as",
            Subject.ele:  "a",
            Subject.nos:  "amos",
            Subject.eles: "am",
        },
        SubTense.ConjuntivoImperfeito: {
            Subject.eu:   "esse",
            Subject.tu:   "esses",
            Subject.ele:  "esse",
            Subject.nos:  "êssemos",
            Subject.eles: "essem",
        },
        SubTense.ConjuntivoFuturo: {
            Subject.eu:   "er",
            Subject.tu:   "eres",
            Subject.ele:  "er",
            Subject.nos:  "ermos",
            Subject.eles: "erem",
        },
        SubTense.CondicionalFuturo: {
            Subject.eu:   "eria",
            Subject.tu:   "erias",
            Subject.ele:  "eria",
            Subject.nos:  "eríamos",
            Subject.eles: "eriam",
        },
        SubTense.ImperativoAfirmativo: {
            Subject.tu:   "e",
            Subject.ele:  "a",
            Subject.nos:  "amos",
            Subject.eles: "am",
        },
        SubTense.ImperativoNegativo: {
            Subject.tu:   "as",
            Subject.ele:  "a",
            Subject.nos:  "amos",
            Subject.eles: "am",
        },
    },
    VerbEnding.ir: {
        SubTense.IndicativoPresente: {
            Subject.eu:   "o",
            Subject.tu:   "es",
            Subject.ele:  "e",
            Subject.nos:  "imos",
            Subject.eles: "em",
        },
        SubTense.IndicativoImperfeito: {
            Subject.eu:   "ia",
            Subject.tu:   "ias",
            Subject.ele:  "ia",
            Subject.nos:  "íamos",
            Subject.eles: "iam",
        },
        SubTense.IndicativoPerfeitoSimples: {
            Subject.eu:   "i",
            Subject.tu:   "iste",
            Subject.ele:  "iu",
            Subject.nos:  "imos",
            Subject.eles: "iram",
        },
        SubTense.IndicativoFuturo: {
            Subject.eu:   "irei",
            Subject.tu:   "irás",
            Subject.ele:  "irá",
            Subject.nos:  "iremos",
            Subject.eles: "irão",
        },
        SubTense.IndicativoMaisQuePerfeito: {
            Subject.eu:   "ira",
            Subject.tu:   "iras",
            Subject.ele:  "ira",
            Subject.nos:  "íramos",
            Subject.eles: "iram",
        },
        SubTense.ConjuntivoPresente: {
            Subject.eu:   "a",
            Subject.tu:   "as",
            Subject.ele:  "a",
            Subject.nos:  "amos",
            Subject.eles: "am",
        },
        SubTense.ConjuntivoImperfeito: {
            Subject.eu:   "isse",
            Subject.tu:   "isses",
            Subject.ele:  "isse",
            Subject.nos:  "íssemos",
            Subject.eles: "issem",
        },
        SubTense.ConjuntivoFuturo: {
            Subject.eu:   "ir",
            Subject.tu:   "ires",
            Subject.ele:  "ir",
            Subject.nos:  "irmos",
            Subject.eles: "irem",
        },
        SubTense.CondicionalFuturo: {
            Subject.eu:   "iria",
            Subject.tu:   "irias",
            Subject.ele:  "iria",
            Subject.nos:  "iríamos",
            Subject.eles: "iriam",
        },
        SubTense.ImperativoAfirmativo: {
            Subject.tu:   "e",
            Subject.ele:  "a",
            Subject.nos:  "amos",
            Subject.eles: "am",
        },
        SubTense.ImperativoNegativo: {
            Subject.tu:   "as",
            Subject.ele:  "a",
            Subject.nos:  "amos",
            Subject.eles: "am",
        },
    },
}

# Expected suffixes for non-conjugated (single-form) tenses
_SINGLE_FORM_SUFFIXES: dict[SubTense, dict[VerbEnding, str]] = {
    SubTense.GerundioGerundio: {
        VerbEnding.ar: "ando",
        VerbEnding.er: "endo",
        VerbEnding.ir: "indo",
    },
    SubTense.ParticipioPasticipo: {
        VerbEnding.ar: "ado",
        VerbEnding.er: "ido",
        VerbEnding.ir: "ido",
    },
    SubTense.InfinitivoPessoalPresente: {
        VerbEnding.ar: "ar",
        VerbEnding.er: "er",
        VerbEnding.ir: "ir",
    },
}

_SINGLE_FORM_SUBTENSES = frozenset({
    SubTense.GerundioGerundio,
    SubTense.ParticipioPasticipo,
    SubTense.InfinitivoPessoalPresente,
})


@dataclass
class ConjugationEntry:
    subject_label: str
    conjugation: str
    is_irregular: bool


@dataclass
class ConjugationResult:
    verb: str
    root: str
    tense: Tense
    entries: list[ConjugationEntry]


def get_verb_root(verb: str) -> str:
    return verb[:-2]


def get_verb_ending(verb: str) -> VerbEnding:
    suffix = verb[-2:].lower()
    if suffix in ("ar", "er", "ir"):
        return VerbEnding(suffix)
    return VerbEnding.other


def is_irregular(
    conjugation: str,
    root: str,
    verb_ending: VerbEnding,
    subtense: SubTense,
    subject: Subject,
) -> bool:
    """Return True if conjugation differs from the expected regular form.

    For VerbEnding.other or a missing entry in the suffix table, returns True.
    For ImperativoNegativo, the leading "não " is stripped before comparison.
    """
    if verb_ending == VerbEnding.other:
        return True

    ending_table = PRIMITIVE_CONJUGATIONS.get(verb_ending)
    if ending_table is None:
        return True

    subtense_table = ending_table.get(subtense)
    if subtense_table is None:
        return True

    expected_suffix = subtense_table.get(subject)
    if expected_suffix is None:
        return True

    form = conjugation
    if subtense == SubTense.ImperativoNegativo and form.startswith("não "):
        form = form[4:]

    return form != root + expected_suffix


def conjugate_verb(verb: str, tense: Tense) -> ConjugationResult:
    """Conjugate a Portuguese verb for the given tense.

    Returns a ConjugationResult with one ConjugationEntry per applicable
    subject (eu, tu, você/ele/ela, nós, vocês/eles/elas). vós is excluded.
    For Imperativo, entries are ordered: tu+, tu−, você/ele/ela, nós, vocês/eles/elas.
    For single-form tenses (Gerúndio, Infinitivo, Particípio), one entry with
    subject_label="" is returned.
    """
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        import mlconjug3
        pt_conj = mlconjug3.Conjugator(language="pt")
        verb_conj = pt_conj.conjugate(verb)

    root = get_verb_root(verb)
    verb_ending = get_verb_ending(verb)
    conjug_info = verb_conj.conjug_info

    entries: list[ConjugationEntry] = []

    if tense == Tense.IMPERATIVO:
        aff = conjug_info[Category.Imperativo.value][SubTense.ImperativoAfirmativo.value]
        neg = conjug_info[Category.Imperativo.value][SubTense.ImperativoNegativo.value]

        # tu+ from Afirmativo '2s'
        aff_tu = aff.get("2s")
        if aff_tu is not None:
            irr = is_irregular(aff_tu, root, verb_ending, SubTense.ImperativoAfirmativo, Subject.tu)
        else:
            irr = True
        entries.append(ConjugationEntry("tu", aff_tu or "", irr))

        # tu (negative) from Negativo '2s' — "não " prefix distinguishes it visually
        neg_tu = neg.get("2s")
        if neg_tu is not None:
            irr = is_irregular(neg_tu, root, verb_ending, SubTense.ImperativoNegativo, Subject.tu)
        else:
            irr = True
        entries.append(ConjugationEntry("tu", neg_tu or "", irr))

        # você/ele/ela, nós, vocês/eles/elas from Afirmativo
        for imp_key, subject in [("3s", Subject.ele), ("1p", Subject.nos), ("3p", Subject.eles)]:
            form = aff.get(imp_key)
            if form is not None:
                irr = is_irregular(form, root, verb_ending, SubTense.ImperativoAfirmativo, subject)
            else:
                irr = True
            entries.append(ConjugationEntry(SUBJECT_LABELS[subject], form or "", irr))

    elif tense in (Tense.GERUNDIO, Tense.PARTICIPIO, Tense.INFINITIVO):
        subtense = TENSE_TO_SUBTENSES[tense][0]
        category = SUBTENSE_TO_CATEGORY[subtense]
        forms = conjug_info[category.value][subtense.value]

        if tense == Tense.GERUNDIO:
            form = forms[0]
        elif tense == Tense.PARTICIPIO:
            form = forms  # string directly
        else:  # INFINITIVO — eu form of Pessoal Presente equals the bare infinitive
            form = forms.get("eu")

        if form is None or verb_ending == VerbEnding.other:
            irr = True
        else:
            expected_suffix = _SINGLE_FORM_SUFFIXES[subtense].get(verb_ending)
            irr = (expected_suffix is None) or (form != root + expected_suffix)

        entries.append(ConjugationEntry("", form or "", irr))

    else:
        # Regular per-subject tenses
        subtense = TENSE_TO_SUBTENSES[tense][0]
        category = SUBTENSE_TO_CATEGORY[subtense]
        forms = conjug_info[category.value][subtense.value]

        for subject in [Subject.eu, Subject.tu, Subject.ele, Subject.nos, Subject.eles]:
            form = forms.get(subject.value)  # keys: 'eu', 'tu', 'ele', 'nós', 'eles'
            if form is None:
                irr = True
            else:
                irr = is_irregular(form, root, verb_ending, subtense, subject)
            entries.append(ConjugationEntry(SUBJECT_LABELS[subject], form or "", irr))

    return ConjugationResult(verb=verb, root=root, tense=tense, entries=entries)


# ---------------------------------------------------------------------------
# Flash-card data structures
# ---------------------------------------------------------------------------

@dataclass
class CardSpan:
    """A styled text fragment.

    Renderers (HTML, plain-text, Anki markup) iterate over spans and apply
    the styling flags as appropriate for their target format.
    """
    text: str
    bold: bool = False
    italic: bool = False
    underline: bool = False


@dataclass
class CardEntry:
    """One conjugation slot on the back of a flash card.

    ``spans`` encodes the visual structure:
    - Regular form: two spans — ``CardSpan(root)`` then ``CardSpan(ending, bold=True)``
    - Regular ImperativoNegativo: three spans — ``CardSpan("não ")``,
      ``CardSpan(root)``, ``CardSpan(ending, bold=True)``
    - Irregular form: one span with ``bold=italic=underline=True``
    """
    subject_label: str          # "eu", "tu+", "tu−", "você/ele/ela", "", …
    spans: list[CardSpan]
    is_irregular: bool


@dataclass
class FlashCard:
    """Data needed to render one Anki flash card.

    ``front``      — quiz prompt, e.g. "Falar — Indicativo Presente"
    ``back_title`` — heading on the answer side, e.g. "Falar"
    ``entries``    — conjugation entries in subject order
    """
    verb: str
    tense: Tense
    front: str
    back_title: str
    entries: list[CardEntry]


# ---------------------------------------------------------------------------
# Flash-card builder
# ---------------------------------------------------------------------------

def _spans_for_entry(entry: ConjugationEntry, split_prefix: str) -> list[CardSpan]:
    """Return styled spans for one ConjugationEntry.

    Irregular → single fully-decorated span (bold + italic + underline).
    Regular   → prefix span (plain) + ending span (bold), with an unstyled
                "não " prefix span prepended when the conjugation starts
                with the negation particle.

    ``split_prefix`` is where the plain/bold boundary falls — normally the
    verb stem (root), but the full infinitive for future and conditional tenses
    (since those endings attach to the infinitive: falar + *ei*, falar + *ia*).
    """
    conj = entry.conjugation
    spans: list[CardSpan] = []

    # "não " is never decorated — strip it as a plain prefix before any
    # irregular/regular styling is applied to the verb form itself.
    if conj.startswith("não "):
        spans.append(CardSpan("não "))
        conj = conj[4:]

    if entry.is_irregular:
        spans.append(CardSpan(conj, bold=True, italic=True, underline=True))
        return spans

    if conj.startswith(split_prefix):
        ending = conj[len(split_prefix):]
        spans.append(CardSpan(split_prefix))
        spans.append(CardSpan(ending, bold=True))
    else:
        # Defensive fallback: treat as a single unsplit bold token
        spans.append(CardSpan(conj, bold=True))

    return spans


def make_flash_card(verb: str, tense: Tense) -> FlashCard:
    """Build a FlashCard for *verb* conjugated in *tense*.

    The returned structure is renderer-agnostic; callers inspect ``entries``
    and ``spans`` to produce HTML, plain text, or Anki markup.

    Example (Fazer, Indicativo Presente) — conceptual back of card::

        Fazer (faço*, faz*es*, faz*, faz*emos*, faz*em*)
              ^irregular^        ^irr^

    where irregular entries carry bold+italic+underline on the full word and
    regular entries split into plain root + bold ending.
    """
    result = conjugate_verb(verb, tense)
    root = result.root

    # Future and conditional endings attach to the full infinitive
    # (falar+*ei*, falar+*ia*) rather than the bare stem (fal+*arei*).
    if tense in (Tense.INDICATIVO_FUTURO, Tense.CONDICIONAL):
        split_prefix = verb
        entries_to_use = result.entries
    elif tense == Tense.CONJUNTIVO_FUTURO:
        # All conjuntivo futuro forms share a common base (the eu form).
        # Personal endings relative to that base are always:
        #   eu/ele → ""   tu → "es"   nós → "mos"   eles → "em"
        # This holds for both regular (andar+es) and irregular (estiver+es) verbs.
        eu_conj = next(
            (e.conjugation for e in result.entries if e.subject_label == "eu"), root
        )
        split_prefix = eu_conj
        _personal = {
            "eu": "", "tu": "es", "você/ele/ela": "", "nós": "mos", "vocês/eles/elas": "em",
        }
        entries_to_use = [
            ConjugationEntry(
                e.subject_label,
                e.conjugation,
                e.conjugation != eu_conj + _personal.get(e.subject_label, ""),
            )
            for e in result.entries
        ]
    else:
        split_prefix = root
        entries_to_use = result.entries

    card_entries = [
        CardEntry(
            subject_label=entry.subject_label,
            spans=_spans_for_entry(entry, split_prefix),
            is_irregular=entry.is_irregular,
        )
        for entry in entries_to_use
    ]

    title = verb.capitalize()
    front = f"{title} — {tense.value}"

    return FlashCard(
        verb=verb,
        tense=tense,
        front=front,
        back_title=title,
        entries=card_entries,
    )
