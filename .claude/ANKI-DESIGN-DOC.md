# Portuguese Flashcard Maker

## Problem statement

The user is using Anki to learn Portuguese, but finds it difficult to arduously check conjugations and create flash cards. 

You will implement a tool to auto-fill a flash card based on a verb, language, and tense.

## Specification

Introduce a text entry (verb), a drop down (tense), and a button (add conjugation) to card creation. When pressed, it will use the mlconjug3 API to look up the conjugation for the verb (for eu, tu, voce/ele/ela, nos, and voces/eles/elas in that order). It will format the flash card with the following format, with falar in presente as an example:

Back of card: Falar (fal*o*, fal*as*, fal*a*, fal*amos*, fal*am*)

Note that `*...*` indicates bold. 

When a specific conjugation is irregular, the word in the list is bolded, italicized, and underlined in full (but only that specific conjugation).

E.g., letting `**...**` represent bold AND italics, and `_` underline, suppose user chooses verb=Fazer and tense=Presente:

Back of card: Fazer (**_faço_**, faz*es*, **_faz_**, faz*emos*, faz*em*) 


## Use of library

### Conjugating a verb

You can conjugate a verb as follows

```python
import mlconjug3

# make the conjugator
pt_conj = mlconjug3.mlconjug.Conjugator(language='pt')

# retrieve verb conjugations
example_verb = "falar"
verb_conj = pt_conj.conjugate(example_verb)

# retrieve specific tense 
verb_conj_subtense = v[CATEGORY][SUBTENSE]

# e.g., for presente tense, output i
print(verb_conj_subtense)
# example output for present indicative: OrderedDict([('eu', 'posso'), ('tu', 'podes'), ('ele', 'pode'), ('nós', 'podemos'), ('vós', 'podeis'), ('eles', 'podem')])
```

#### Available tenses/sub-tenses

```python
#  Category    |       Subtense
{'Condicional': {'Condicional Futuro do Pretérito Composto',
                 'Condicional Futuro do Pretérito Simples'},
 'Conjuntivo': {'Conjuntivo  Subjuntivo Futuro Simples',
                'Conjuntivo  Subjuntivo Presente',
                'Conjuntivo  Subjuntivo Pretérito Imperfeito'},
 'Gerúndio': {'Gerúndio Gerúndio'},
 'Imperativo': {'Imperativo Negativo', 'Imperativo Afirmativo'}, # only present "imperativo" to user
 'Indicativo': {'Indicativo Futuro do Presente Simples',
                'Indicativo Pretérito Mais que Perfeito Simples',
                'Indicativo presente',
                'Indicativo pretérito imperfeito',
                'Indicativo pretérito perfeito simples'},
 'Infinitivo': {'Infinitivo Pessoal Presente'},
 'Particípio': {'Particípio Particípio'}}
```


## Determining root of verb

You remove the last two letters.

```
poder   --> pod
falar   --> fal
colorir --> color
```

## Determining if a verb conjugation is irregular. 

You should have a primitive conjugator that you write yourself as well that takes in a verb, a tense, and a subject (eu, tu, etc.) and looks up an ending to add. If the primitive conjugation (root + ending) doesn't match the actual conjugation for subject, the verb is irregular. 

```
REGULAR:   falar, Indicativo presente, tu: `fal + as` = `falas`
IRREGULAR: poder, Indicativo presente, eu: `pod + o` != `posso`
```

```python 

class Category(str, enum.Enum):
   ...

class SubTense(str, enum.Enum):
   ...

class Subject(str, enum.Enum):
   eu = 'eu'
   tu = 'tu'
   ...


def is_irregular(conjugation: str, root: str, ending: str, category: Category, subtense: Subtense, subject: Subject) -> bool:
   """
   returns whether a conjugation is irregular
   
   is_irregular("posso", "pod", "er", Category.Indicativo, Subtense.IndicativoPresente, Subject.eu)
   >>> True

   is_irregular("falas", "fal", "ar", Category.Indicativo, Subtense.IndicativoPresent, Subject.tu)
   >>> False
   """
   # for this primitive check, it is OK to have a fat dictionary mapping (ending, category, subtense) ==> ending
   # e.g., 
   # primitive_conjugations['ar'][Category.Indicativo][Subtense.IndicativoPresente]
   # >>> 'as' 
   
   # root = e.g., fal (for falar), pod (for poder) etc.
   # ending = ar, er, or ir

   # look up expected co

   # separate logic for ar, ir, er verbs
   # include handling for unexpected (e.g., or for por) so we retain a sane answer (e.g., everything is irregular) 
```

## vos

DO NOT INCLUDE VOS

## Steps

0) Create the groundwork for an anki plugin. First, create a setup.py/install/whatever Anki needs to eventually be able to install the plugin. Distill the required modules from the environment (I have them install).
1) Create a module having a function which takes in a verb (str) and an enum (str/enum mix-in) representing tense, and returns a dataclass with information. 
2) Make this file command-line executable and do some tests to check it works. 
3) Make the anki plugin (ui, etc.).

## Notes

- If a tense doesn't have a conjugation, it isn't necessary to include it. E.g., for imperative, there is no 'eu' conjugation.
- For imperative, present with conjugations: (tu positivo, tu negativo, voce/ela/ele, nos, voces/elas/eles)
