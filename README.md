# LiGre Lemma Bank

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24085996.svg)](https://doi.org/10.5281/zenodo.24085996)
[![Data: CC BY-SA 4.0](https://img.shields.io/badge/data-CC%20BY--SA%204.0-lightgrey.svg)](LICENSE-DATA.md)
[![Code: MIT](https://img.shields.io/badge/code-MIT-blue.svg)](LICENSE)

LiGre (Lemma Bank for Ancient Greek) is a linked open data resource that
publishes lemmatized Ancient Greek vocabulary as structured, interlinked
RDF data. Each lemma is modeled using the [OntoLex-Lemon](https://www.w3.org/community/ontolex/)
vocabulary and the [LiLa](https://lila-erc.eu/) `Lemma` class, so that
Ancient Greek lemmas can be published, queried, and linked following the
same conventions as the broader Linked Data knowledge base for the
Latin language built by the [LiLa project](https://lila-erc.eu/).

The design and rationale behind the resource are described in the paper
*"From Lemmas to Links: A Lemma Bank for Ancient Greek"* (see [Citation](#citation)).

## At a glance

| | |
|---|---|
| Dataset IRI | <https://w3id.org/ligre/data/id/lemma/LemmaBank> |
| Lemma IRIs | `https://w3id.org/ligre/data/id/lemma/{id}`, e.g. <https://w3id.org/ligre/data/id/lemma/15308> |
| Search and SPARQL | <https://ligre-lod.github.io/ligre_lemmabank/> |
| Data dump | [`ttl/ligre_lemmabank.ttl`](ttl/ligre_lemmabank.ttl) (Turtle) |
| Rete file | <https://ligre-lod.github.io/ligre_lemmabank/ligre.rete>: the whole knowledge base of the latest release in one file (see [Querying LiGre](#querying-ligre)) |
| VoID/DCAT description | [`ttl/lemmabank_void.ttl`](ttl/lemmabank_void.ttl); whole knowledge base: <https://ligre-lod.github.io/.well-known/void> |
| Vocabularies | LiLa ontology, OntoLex-Lemon, Dublin Core terms, RDFS |
| Licence | Data [CC BY-SA 4.0](LICENSE-DATA.md); code [MIT](LICENSE) |
| Archived releases | Zenodo: <https://doi.org/10.5281/zenodo.24085996> (all versions), with a DOI per release (see [Citation](#citation)) |

The lemma bank is part of the LiGre Knowledge Base
(<https://w3id.org/ligre/data/id/KnowledgeBase>), together with

- a corpus linked to its lemmas: [PapyGreek–LiGre](https://github.com/ligre-lod/papygreek)
  (<https://doi.org/10.5281/zenodo.24089052>);
- linksets from other lexical resources to its lemmas, with `ontolex:canonicalForm`:
  [IGVLL–LiGre](https://github.com/ligre-lod/igvll), for the Greek words of the Index Graecorum Vocabulorum in
  Linguam Latinam (CC BY-NC-SA 4.0), and [Wikidata–LiGre](https://github.com/ligre-lod/wikidata), for the Ancient
  Greek lexemes of Wikidata (CC0 1.0);
- links from its lemmas to the Greek-English Lexicon of Liddell, Scott and Jones (LSJ) (see [Links to LSJ](#links-to-lsj)).

## How it works

There is no database and no server. Everything is made from the files in `data/`, in three steps:

1. `scripts/build.py dump` writes the lemma bank and its descriptions in Turtle to `ttl/`.
2. `scripts/build.py site` makes the website from `ttl/` in `build/`.
3. GitHub Pages publishes `build/` as the website.

| Folder | Content |
|---|---|
| `data/` | The source list of lemmas (`ligre_lemmas.tsv`) and the clusters of spellings (WR) and variants (LV) (`ligre_wr_lv.csv`), as published by their authors; the fixed id of every lemma (`lemma_ids.tsv`); the corrections (`corrections/`); the headwords of LSJ (`lsj_headwords.txt`). |
| `ttl/` | The lemma bank in Turtle and the dataset descriptions, written at each release. `ttl/corpora/` and `ttl/linksets/` hold the descriptions of the released corpora and the released linksets. |
| `queries/` | Example SPARQL queries, also on the website. |
| `scripts/` | `lemmas.py` (reads `data/`, keeps the ids), `corrections.py` (applies the corrections), `build.py` (makes `ttl/` and `build/`), `check.py` (checks corrections, also on every pull request), `release.py`. |
| `shapes/` | The SHACL shape of a lemma. |
| `site/` | The website: search, resource pages and SPARQL, in React. The search (filters, results, navigation) is adapted from the [LiITA Query Interface](https://github.com/LiITA-LOD/query-interface); the resource pages, the SPARQL page and the querying of `ligre.rete` in the browser are LiGre's own. |

To run it on your computer (with Python 3.12 or later, and [pnpm](https://pnpm.io/) for the website):

```bash
python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
python scripts/build.py site                 # ttl/ -> build/
cd site && pnpm install && pnpm dev          # the website, on http://localhost:3000/ligre_lemmabank/
```

`build/` holds what the website serves next to its pages:

| File | Content |
|---|---|
| `ligre.rete` | the whole knowledge base (lemma bank, linksets and corpora) in one file, which the queries read |
| `void.ttl` | the description of the knowledge base and its datasets |
| `lemma/{id}.ttl` | one lemma, with its links to LSJ and the links of the other linksets to it (IGVLL, Wikidata) |
| `corpora/{corpus}/{text}.ttl` | one text of a corpus, with its citation units and tokens |

The website has three pages, all at the same address:

- the search;
- `?iri={IRI}` shows a resource. w3id.org sends browsers there. An IRI that ends in `.html` also works, because the
  resource pages used to have such addresses;
- `?sparql={query}` is the SPARQL page. The [homepage](https://github.com/ligre-lod/ligre-lod.github.io) shows the same
  page at <https://ligre-lod.github.io/sparql/>, where the query is in `?query=`.

Queries run in a web worker, because `rete-graph` reads the parts of `ligre.rete` with synchronous requests.

The list of lemmas in `data/ligre_lemmas.tsv` was compiled by Colin Swaelens,
Francesco Mambrini and Marco Passarotti, and is described in Swaelens,
Mambrini & Passarotti (2026) (see [Citation](#citation)).

## Data model

Every lemma is a `lila:Lemma` with:

| Property | Value | Lemmas |
|---|---|---|
| `rdfs:label` | the citation form, as a plain string | all |
| `ontolex:writtenRep` | the citation form and any spelling variants, tagged `@grc` | all |
| `lila:hasPOS` | a LiLa part-of-speech individual (`lila:noun`, `lila:verb`, …) | all |
| `lila:hasGender` | `lila:masculine`, `lila:feminine` or `lila:neuter` | nouns, and proper nouns with a known gender |
| `lila:lemmaVariant` | another LiGre lemma that is a variant of this one | some |
| `dcterms:isPartOf` | the lemma bank, <https://w3id.org/ligre/data/id/lemma/LemmaBank> | all |

```turtle
<https://w3id.org/ligre/data/id/lemma/15308> a lila:Lemma ;
    rdfs:label "αὐτοκράτωρ" ;
    ontolex:writtenRep "αὐτοκράτωρ"@grc ;
    lila:hasPOS lila:noun ;
    lila:hasGender lila:masculine ;
    dcterms:isPartOf <https://w3id.org/ligre/data/id/lemma/LemmaBank> .
```

## Querying LiGre

`ligre.rete` holds the whole knowledge base in one [Rete](https://caviri.github.io/rete/) file. A query reads only the
parts of the file it needs, so it needs no server:

- in the browser: <https://ligre-lod.github.io/sparql/>;
- in Python or JavaScript, with the `rete-graph` library:

  ```python
  import rete_graph

  graph = rete_graph.open("https://ligre-lod.github.io/ligre_lemmabank/ligre.rete")
  for row in graph.query(open("queries/02_lemmas_per_pos.rq").read()):
      print(row["pos"].value, row["lemmas"].value)
  ```

The GitHub release of each version has its own `ligre.rete`, to query that version. The Rete format is still changing,
so read a file with the version of `rete-graph` in the `requirements.txt` of its release. The Turtle dump is the
canonical form of the data, and the one that Zenodo archives.

### Example queries

| Query | What it returns |
|---|---|
| [`01_lemma_by_written_form.rq`](queries/01_lemma_by_written_form.rq) | The lemma for a written form (λόγος), with part of speech and gender. |
| [`02_lemmas_per_pos.rq`](queries/02_lemmas_per_pos.rq) | The number of lemmas per part of speech. |
| [`03_nouns_per_gender.rq`](queries/03_nouns_per_gender.rq) | The number of noun lemmas per gender. |
| [`04_homographs.rq`](queries/04_homographs.rq) | Citation forms shared by more than one lemma, with the analyses that tell them apart. |
| [`05_spelling_variants.rq`](queries/05_spelling_variants.rq) | Lemmas with more than one written representation. |
| [`06_dataset_statistics.rq`](queries/06_dataset_statistics.rq) | The VoID statistics of the lemma bank: version, triples, lemmas and triples per property. |
| [`07_loanword_coverage.rq`](queries/07_loanword_coverage.rq) | How many Greek loanwords in Latin (IGVLL) have their Greek word in LiGre and in PapyGreek, their Latin word in the CLaSSES corpus, and both. Federated with the LiLa endpoint. |
| [`08_shared_loanwords.rq`](queries/08_shared_loanwords.rq) | The IGVLL loanwords attested in both PapyGreek and CLaSSES, with their LiGre and LiLa lemmas and numbers of tokens. Federated with the LiLa endpoint. |

The corpus and the linksets can be queried together with the lemmas. For example, the Greek words of IGVLL that occur in
PapyGreek, with their number of tokens:

```sparql
PREFIX lila: <http://lila-erc.eu/ontologies/lila/>
PREFIX ontolex: <http://www.w3.org/ns/lemon/ontolex#>
SELECT ?etymon ?writtenRep (COUNT(?token) AS ?tokens) WHERE {
  ?etymon ontolex:canonicalForm ?lemma .
  ?lemma ontolex:writtenRep ?writtenRep .
  ?token lila:hasLemma ?lemma .
} GROUP BY ?etymon ?writtenRep ORDER BY DESC(?tokens) LIMIT 10
```

## Links to LSJ

Every lemma that is spelled like a headword of LSJ (99.8% of the lemmas) has a link to the page of that word in
[Logeion](https://logeion.uchicago.edu/), where it can be looked up:

```turtle
<https://w3id.org/ligre/data/id/lemma/27> rdfs:seeAlso <https://logeion.uchicago.edu/ἄβαξ> .
```

`rdfs:seeAlso` says no more than that the page is about the word. It shows all LSJ entries with that spelling, so the
link does not say which of several homographs the lemma is.

`build.py dump` writes the links to `ttl/linksets/LiGre_LSJ.ttl`, so new lemmas get theirs at the next release. It
compares the label of a lemma with `data/lsj_headwords.txt`, character by character (Unicode NFC). These are the
headwords of one word in the LSJ of Perseus as edited for Logeion by Helma Dik
([LSJLogeion](https://github.com/helmadik/LSJLogeion), commit `5ba260a` of 13 December 2026, CC BY-SA 4.0).

## Quality and known limitations

- The lemma list is based on the Ancient Greek WordNet (AGWN), whose lemmas
  were partly generated automatically. It therefore contains errors, such as
  wrong parts of speech or genders and lemmas that occur more than once.
- The list is published as compiled by Swaelens, Mambrini & Passarotti (2026), with the corrections in
  `data/corrections/` applied on top of it.
- Most proper nouns are not distinguished from common nouns: personal and place
  names are usually tagged `lila:noun`.
- Every noun has a gender: `scripts/lemmas.py` refuses
  nouns without one. Proper nouns have a gender when it can be given;
  indeclinable names, such as the Egyptian months, may have none, as in LiLa.

### Corrections

Anyone can correct LiGre: with a pull request that adds a correction file,
or with the *Correction* form in the
[issue tracker](https://github.com/ligre-lod/ligre_lemmabank/issues) (see
[CONTRIBUTING.md](CONTRIBUTING.md)). Corrections are handled as follows:

- **Only in new releases.** A published release is never changed. Corrections
  are published in a new release and listed in [CHANGELOG.md](CHANGELOG.md),
  and every release stays available on Zenodo with its own DOI.
- **The source list is not edited.** `data/ligre_lemmas.tsv` stays as its
  authors published it. Corrections are files in `data/corrections/`, one per
  merged pull request with one row per change (correct, add, merge or
  retire a lemma, add a written representation or a lemma variant), each with its reason, evidence and author;
  `data/corrections/RELEASES.tsv` records the release that first contains
  each file. They are applied on top of the source list.
  The folder is the complete history of changes to LiGre (see
  [data/corrections/README.md](data/corrections/README.md)).
- **Checked automatically.** On every pull request,
  `scripts/check.py` checks that every correction applies, shows
  each change (now → after) and the ids it will get, and validates the
  lemmas it touches against the SHACL shapes in `shapes/lemma.shacl.ttl`.
  Reviewers only judge the content.
- **IRIs stay stable.** A corrected lemma keeps its IRI. A lemma that is
  merged into another one or removed is not deleted: its IRI keeps resolving,
  marked `owl:deprecated true` and, if it was merged, `dcterms:isReplacedBy`
  the lemma that replaces it. Ids are never reused (see [IRIs](#iris)).

## IRIs

Lemma IRIs are persistent. They use the [w3id.org](https://w3id.org/) namespace, which redirects browsers to a page of
the website and other clients to a Turtle file that describes the resource. The id of every lemma is fixed in
`data/lemma_ids.tsv`. After a change in `data/`, run

```bash
python scripts/lemmas.py --assign-ids
```

to update the file (nothing can be built while it does not match the lemmas):

- new lemmas get new ids;
- a corrected lemma keeps its id;
- a lemma that is removed, or merged into another one, is retired: its id is
  never reused, and its IRI stays available with `owl:deprecated true` and,
  if it was merged, `dcterms:isReplacedBy` the lemma that replaces it.

The check on every pull request refuses a change that removes an id.

## Releases

Releases follow [semantic versioning](https://semver.org/) and are tagged
`vMAJOR.MINOR.PATCH`. Every release is archived on Zenodo with its own DOI, and is never changed. The changes are
listed in [CHANGELOG.md](CHANGELOG.md); the procedure is in [RELEASING.md](RELEASING.md).

## Sustainability

LiGre is maintained by Paulien Lemay (Ghent Centre for Digital Humanities, Ghent University) at least until 2030,
the expected end of the maintainer's PhD; who maintains it after that is not yet decided. LiGre is built so that it
stays available without a maintainer:

- **No server.** The website, the SPARQL page, `ligre.rete` and the Turtle file of every lemma are static files on
  GitHub Pages. Nothing has to run, be updated or be patched for them to keep working, and they can be copied to any
  other web host as they are.
- **Persistent IRIs.** The IRIs use the [w3id.org](https://w3id.org/) persistent namespace, so they can be redirected
  if the hosting changes, without changing any identifier.
- **Archived releases.** Every release is archived on Zenodo with its own DOI, so the data stays available
  independently of the website.

A maintainer is needed for new releases: corrections, new linksets, and updates of the website's dependencies.
Without one, LiGre stays available as it is, but is no longer extended. Federated queries on the SPARQL page also
depend on the endpoints they query, such as that of LiLa. Issues and corrections can be reported through the
[GitHub issue tracker](https://github.com/ligre-lod/ligre_lemmabank/issues).

## Citation

If you use LiGre in your research, please cite the paper:

```bibtex
@inproceedings{swaelens2026lemmas,
  title={From Lemmas to Links: A Lemma Bank for Ancient Greek},
  author={Swaelens, Colin and Mambrini, Francesco and Passarotti, Marco},
  booktitle={Language Technology for Historical and Ancient Languages (LT4HALA)},
  pages={106--111},
  year={2026},
  organization={ELRA Language Resources Association}
}
```

To cite the data, use the Zenodo DOI. The concept DOI always resolves to the
latest release; to cite the exact version you used, take the DOI of that
release from the Zenodo record:

> Lemay, P., Swaelens, C., Mambrini, F., & Passarotti, M. (2026). *LiGre Lemma Bank: a Lemma
> Bank for Ancient Greek as Linked Open Data* [Data set]. Zenodo.
> https://doi.org/10.5281/zenodo.24085996

| Version | DOI                                       |
|---|-------------------------------------------|
| All versions (concept DOI) | <https://doi.org/10.5281/zenodo.24085996> |
| 0.12.0 | <https://doi.org/10.5281/zenodo.25329719> |
| 0.11.0 | <https://doi.org/10.5281/zenodo.25247457> |
| 0.10.1 | <https://doi.org/10.5281/zenodo.25193493> |
| 0.10.0 | <https://doi.org/10.5281/zenodo.25186143> |
| 0.9.1 | <https://doi.org/10.5281/zenodo.25095143> |
| 0.9.0 | <https://doi.org/10.5281/zenodo.25093395> |
| 0.8.2 | <https://doi.org/10.5281/zenodo.24686611> |
| 0.8.1 | <https://doi.org/10.5281/zenodo.24342789> |
| 0.8.0 | <https://doi.org/10.5281/zenodo.24340538> |
| 0.7.1 | <https://doi.org/10.5281/zenodo.24333509> |
| 0.7.0 | <https://doi.org/10.5281/zenodo.24322639> |
| 0.6.2 | <https://doi.org/10.5281/zenodo.24304943> |
| 0.6.1 | <https://doi.org/10.5281/zenodo.24303689> |
| 0.6.0 | <https://doi.org/10.5281/zenodo.24167248> |
| 0.5.0 | <https://doi.org/10.5281/zenodo.24162729> |
| 0.4.0 | <https://doi.org/10.5281/zenodo.24160509> |
| 0.3.0 | <https://doi.org/10.5281/zenodo.24153619> |
| 0.2.0 | <https://doi.org/10.5281/zenodo.24101759> |
| 0.1.1 | <https://doi.org/10.5281/zenodo.24099796> |
| 0.1.0 | <https://doi.org/10.5281/zenodo.24085997> |

Citation metadata is also in [CITATION.cff](CITATION.cff).

## Licence

The data is licensed under [CC BY-SA 4.0](LICENSE-DATA.md); the code under
the [MIT License](LICENSE).
