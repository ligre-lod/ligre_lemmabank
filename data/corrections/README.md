# Corrections

Every change to the lemmas of LiGre is a row in a file in this folder. The source list
(`data/ligre_lemmas.tsv`) stays as its authors published it; the corrections are applied on top of it, in
the order of the file names and then of the rows.

- **One file per pull request**, named `YYYY-MM-DD_short-description.tsv` (lowercase, words joined by hyphens),
  e.g. `2026-11-20_papygreek-pos.tsv`. Corrections apply in the order of the file names, so a new file must sort
  after every merged one: if another correction was merged in the meantime, rename yours with today's date.
- **One row per change.**
- **A merged file is never changed.** To undo or change a correction, add a new file with a new row.
- **`RELEASES.tsv`** records, for every file, the LiGre release that first contains it. It is written at the
  release (`scripts/release.py prepare`), never in a pull request.

Together, the files and `RELEASES.tsv` are the history of every change to LiGre: who changed what, when, why, and
in which release.

## Columns

Tab-separated, with this header:

```
action	ligre_id	lemma	pos	gender	new_lemma	new_pos	new_gender	replaced_by	reason	evidence	submitted_by
```

| Column | Content |
|---|---|
| `action` | `correct`, `add`, `merge`, `retire`, `add-wr`, `add-variant` or `remove-variant` (see below) |
| `ligre_id` | the id of the lemma: the number in its IRI, e.g. `61173` for <https://w3id.org/ligre/data/id/lemma/61173>; empty for `add` |
| `lemma`, `pos`, `gender` | the lemma as it is in LiGre now (after earlier corrections); empty for `add` |
| `new_lemma`, `new_pos`, `new_gender` | the lemma as it should be (`correct`, `add`); for `add-wr` only `new_lemma`, the written form to add; for `add-variant` and `remove-variant` the other lemma |
| `replaced_by` | only for `merge`: the id of the lemma that replaces this one |
| `reason` | why: one sentence |
| `evidence` | where this can be checked: a URL (an issue, a dictionary entry such as LSJ, a corpus passage) or a reference |
| `submitted_by` | your name, ORCID or GitHub handle |

`pos` and `new_pos` are Universal Dependencies tags (`ADJ`, `ADP`, `ADV`, `AUX`, `CCONJ`, `DET`, `INTJ`, `NOUN`,
`NUM`, `PART`, `PRON`, `PROPN`, `PUNCT`, `SCONJ`, `SYM`, `VERB`, `X`). `gender` and `new_gender` are `m`, `f` or `n`
for `NOUN`; for `PROPN` they are `m`, `f` or `n`, or empty when the name has no gender that can be given (an
indeclinable name such as an Egyptian month, Θώθ); for every other part of speech they are empty.

## Actions

- **`correct`**: change the written form, part of speech or gender of a lemma. It keeps its id and IRI. If the
  corrected lemma would be identical to another one, use `merge`.
- **`add`**: a lemma that is missing from LiGre. It gets a new id at the next release.
- **`merge`**: two lemmas are the same; this one is merged into `replaced_by`. Its IRI keeps resolving, with its
  label, as `owl:deprecated` with `dcterms:isReplacedBy`, and its written forms become written forms of
  `replaced_by`.
- **`retire`**: a lemma that should not be in LiGre. Its IRI keeps resolving, with its label, as `owl:deprecated`.
- **`add-wr`**: the lemma gets another written representation (`ontolex:writtenRep`), `new_lemma`: a spelling
  that differs only in orthography and leaves the inflection unchanged (θάλασσα, θάλαττα). It keeps its id, label,
  part of speech and gender.
- **`add-variant`**: the lemma and the lemma in `new_lemma`, `new_pos`, `new_gender` become lemma variants
  (`lila:lemmaVariant`): different inflected forms of the same word that resources use as lemma (γράφω,
  γράφομαι). The other lemma must exist: add it in an earlier row if it is new. If either lemma already has lemma
  variants, they all become variants of each other.
- **`remove-variant`**: the lemma in `new_lemma`, `new_pos`, `new_gender` is no longer a lemma variant of the
  lemma: it leaves the group of lemma variants they share, and the other lemmas of that group stay variants of each
  other. Both lemmas keep their ids and IRIs.

The definitions of written representations and lemma variants follow Swaelens, Mambrini & Passarotti (2026),
*From Lemmas to Links: A Lemma Bank for Ancient Greek* (LT4HALA).

Ids are never reused and IRIs never disappear.

## Which action to use

These decisions follow LiLa wherever Latin has the same case; the Latin examples are lemmas of the LiLa Lemma Bank.

| Case | Action | Example | LiLa |
|---|---|---|---|
| A spelling that differs only in orthography, with the same inflection: dialectal or older spellings, ξυν- for συν-, Ionic -η for -α, a diaeresis | `add-wr` | συγγράφω + ξυγγράφω; ἀφραδία + ἀφραδίη; κλείς + κληΐς; ἀγαθοποιία + ἀγαθοποιΐα | *ceterus* + *caeterus*, *quantus* + *quamtus* |
| Different inflected forms of the same word that resources use as lemma | `add` + `add-variant` | ὄμνυμι, ὀμνύω; ἀσφαλίζω, ἀσφαλίζομαι | |
| The same word as an adjective and as a noun (LSJ gives the substantive use, e.g. ὕπατος, ὁ) | `add` + `add-variant` | ὕπατος (`NOUN`) and ὕπατος (`ADJ`) | *leporarius*, noun and adjective |
| The name of a people and its adjective | two lemmas, `add`, never `add-variant` | Αἰγύπτιος (`NOUN` m, *an Egyptian*) and Αἰγύπτιος (`ADJ`, *Egyptian*) | *graecus*, *romanus*: noun and adjective, not lemma variants |
| Pronominal adjectives (interrogative, indefinite, demonstrative, relative quantity and quality) | one lemma, `DET`; no second lemma as `ADJ` for a resource that calls them adjectives | πόσος, ποῖος, ὅσος, τοσοῦτος | *quantus*, *qualis*, *tantus* are determiners |
| Two words that differ in their accent | two lemmas, never a written representation | πόσος (*how much?*) and ποσός (*of some quantity*) | |
| The same lemma with and without a capital (LSJ capitalises many words derived from names) | `add-wr` | Βακχεία + βακχεία (*revelry*); Μάγος + μάγος (*Magian, wizard*) | lemmas are lowercase |
| A capitalised and a lowercase word of different parts of speech | two lemmas, as `add` + `add-variant` when one is the substantive use of the other | Φασιανός (`ADJ`, *Phasian*) and φασιανός (`NOUN`, *pheasant*) | *phasianus*, adjective and noun |
| A capitalised and a lowercase word with a different inflection or meaning | two lemmas, never a written representation | Δελφίς, -ίδος (*Delphian*, fem. of Δελφός) and δελφίς, -ῖνος (*dolphin*) | |

**Capitals never decide whether two forms are one lemma:** the part of speech and the inflection do (check the
genitive and the gender in LSJ). LiGre keeps the capitals of LSJ in its written forms, where LiLa writes every lemma
in lowercase, but like LiLa it separates a name from a common noun by its part of speech: once names are added, a
name is a `PROPN` lemma next to the `NOUN` with the same letters (Αἰδώς and αἰδώς, Χριστός and χριστός, as LiLa has
*christus* as a proper noun and as an adjective). Names of peoples (Μάγος as *Magian*, Βαστάρναι) are `NOUN`, as
Universal Dependencies treats words for nationalities and as LiLa has *graecus* and *romanus* as nouns; their
adjective is a lemma of its own, not a lemma variant of the noun, as in LiLa. LiLa is not consistent in linking a noun
and an adjective as lemma variants (*leporarius* and *cellarius* are linked, *librarius* is not; *germanus* is
linked, *graecus* and *romanus* are not): LiGre links the substantive use of an adjective, but not the name of a
people. A people known
by its plural has the plural as lemma (LiLa: *bastarnae*, *garamantes*); where the singular is used as well, the
singular and the plural are lemma variants (LiLa: *persa* and *persae*, *suebus* and *suebi*).

Proper names (persons, places, peoples) are not added one by one when a linked resource lacks them: they are to be
added systematically, from one source, as `PROPN` (see the gender rule above), as LiLa has its proper nouns.
Participles used as lemmas (ἐρώμενος) are not yet modelled: `lila:Hypolemma` is not used in LiGre so far.

## Example

```
action	ligre_id	lemma	pos	gender	new_lemma	new_pos	new_gender	replaced_by	reason	evidence	submitted_by
correct	61173	ὁ	NOUN	m	ὁ	DET			the article is a determiner	https://github.com/ligre-lod/ligre_lemmabank/issues/1	Paulien Lemay
add					α	NUM			letter numeral α (1), distinct from the letter name	PapyGreek–LiGre review	Paulien Lemay
add-wr	9747	ἀπαλλάσσω	VERB		ἀπαλλάττω				Attic spelling, attested in the papyri	https://lsj.gr/wiki/ἀπαλλάσσω	Paulien Lemay
add					ἀσφαλίζομαι	VERB			PapyGreek lemmatises the verb under the middle	https://lsj.gr/wiki/ἀσφαλίζω	Paulien Lemay
add-variant	14541	ἀσφαλίζω	VERB		ἀσφαλίζομαι	VERB			active and middle of the same verb	https://lsj.gr/wiki/ἀσφαλίζω	Paulien Lemay
```

## Checks

Every pull request is checked automatically (`scripts/check.py`, also to run locally): every row must
apply to the current lemmas, the lemmas it changes must conform to `shapes/lemma.shacl.ttl`, merged files must be
unchanged and new files must sort after them. At every release, the whole exported lemma bank is validated against
the same shapes. The check posts a summary with every change (now → after) and the ids at the next release, so that
the reviewer only has to judge the content.
