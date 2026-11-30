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
| SPARQL | The whole knowledge base as one file, [`ligre.rete`](#the-knowledge-base-as-a-rete-file), attached to every release and queried in the browser by the search interface and the [Rete playground](https://caviri.github.io/rete/docs/playground.html#url=https://ligre-lod.github.io/query-interface/data/ligre.rete&mode=sparql) |
| Search interface | <https://ligre-lod.github.io/query-interface/> |
| Data dump | [`ttl/ligre_lemmabank.ttl`](ttl/ligre_lemmabank.ttl) (Turtle) |
| VoID/DCAT description | [`ttl/lemmabank_void.ttl`](ttl/lemmabank_void.ttl); whole knowledge base: <https://ligre-lod.github.io/.well-known/void> |
| Vocabularies | LiLa ontology, OntoLex-Lemon, Dublin Core terms, RDFS |
| Licence | Data [CC BY-SA 4.0](LICENSE-DATA.md); code [MIT](LICENSE) |
| Archived releases | Zenodo: <https://doi.org/10.5281/zenodo.24085996> (all versions), with a DOI per release (see [Versioning and releases](#versioning-and-releases)) |

The lemma bank is part of the LiGre Knowledge Base
(<https://w3id.org/ligre/data/id/KnowledgeBase>), together with the corpora
linked to its lemmas: so far
[PapyGreek–LiGre](https://github.com/ligre-lod/papygreek), the PapyGreek
Treebanks linked to LiGre (<https://doi.org/10.5281/zenodo.24089052>).
The knowledge base holds the corpus as well, so its tokens can be queried together
with the lemmas they are linked to (see [Corpora in the knowledge base](#corpora-in-the-knowledge-base)).
The knowledge base also holds linksets from other lexical resources to the
lemmas: so far the IGVLL–LiGre linkset, which links the Greek words of the
[Index Graecorum Vocabulorum in Linguam Latinam](https://github.com/CIRCSE/index-graecorum-vocabulorum)
to LiGre lemmas (see [Linksets in the knowledge base](#linksets-in-the-knowledge-base)).

## Data files

| File | Content                                                                                                                                                                                                                         |
|---|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `ttl/ligre_lemmabank.ttl` | The complete lemma bank in Turtle, with its dataset description and VoID statistics. This is the canonical data dump.                                                                                                           |
| `ttl/lemmabank_void.ttl` | The VoID/DCAT description of the lemma bank on its own, with statistics (triples, entities, class and property partitions).                                                                                                     |
| `ttl/ligre_void.ttl` | The VoID/DCAT description of the whole LiGre Knowledge Base (lemma bank and linked corpora), published at <https://ligre-lod.github.io/.well-known/void>.                                                                       |
| `ttl/corpora/` | The dataset descriptions of the released corpora of the knowledge base, copied from their releases, which are included in `ttl/ligre_void.ttl`. |
| `ttl/linksets/` | The released linksets of the knowledge base, copied from their releases: each linkset (`IGVLL_LiGre.ttl`), which is part of the knowledge base, and its description (`IGVLL_LiGre_description.ttl`), which is included in `ttl/ligre_void.ttl`. |
| `ttl/lemmabank_description.ttl`, `ttl/knowledge_base_description.ttl` | Dataset descriptions (Dublin Core, DCAT, VoID) that `scripts/export_ttl.py` merges into the files above.                                                                                                                            |
| `data/ligre_lemmas.tsv` | Source list of lemmas: `lemma`, `pos` (Universal Dependencies tag) and `gender` (`m`, `f`, `n`).                                                                                                                                |
| `data/ligre_wr_lv.csv` | Clusters of lemma entries. Clusters of type WR are spellings of the same lemma and become extra `ontolex:writtenRep` values of one lemma; clusters of type LV are distinct but related lemmas, linked with `lila:lemmaVariant`. |
| `data/lemma_ids.tsv` | The fixed id of every lemma, and so its IRI (see [IRIs](#iris)), including retired ids and the lemma that replaces them.                                                                                                        |
| `data/corrections/` | The corrections to the source list, one file per pull request (see [Corrections](#corrections)). |
| `loader/` | The code that builds the RDF of the knowledge base: `load_lemmas.py` (the lemmas from `data/`, with the corrections), `lemma_rdf.py` (their triples) and `corpora.py` (the corpora in `ttl/corpora/`). |
| `scripts/build_rete.py` | Builds the knowledge base as one `.rete` file (see [The knowledge base as a .rete file](#the-knowledge-base-as-a-rete-file)). |
| `queries/*.rq` | Example SPARQL queries (see [Example queries](#example-queries)).                                                                                                                                                               |

The list of lemmas in `data/ligre_lemmas.tsv` was compiled by Colin Swaelens,
Francesco Mambrini and Marco Passarotti, and is described in Swaelens,
Mambrini & Passarotti (2026) (see [Citation](#citation)). This repository publishes
that list, and its clusters in `data/ligre_wr_lv.csv`, as linked open data as
they are: the build does not correct lemmas, parts of speech or genders (see
[Quality and known limitations](#quality-and-known-limitations)).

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

## Statistics

The statistics of each release are part of its VoID description, which
`scripts/export_ttl.py` counts on the exported lemmas: the number of triples and
lemmas, and the number of triples per property (for example how many lemmas
have a gender, or how many written representations there are). They are in
[`ttl/lemmabank_void.ttl`](ttl/lemmabank_void.ttl), in the data dump, and in
the `.rete` file;
[`06_dataset_statistics.rq`](queries/06_dataset_statistics.rq) reads them.
The other example queries count lemmas per part of speech and per gender,
homographs and spelling variants (see [Example queries](#example-queries)).

## Example queries

The [`queries/`](queries) directory contains example SPARQL queries. They run
on the `.rete` file and on a local copy of the data dump, and they travel inside the
`.rete` file as its example queries, so the Rete playground offers them:

| Query | What it returns |
|---|---|
| [`01_lemma_by_written_form.rq`](queries/01_lemma_by_written_form.rq) | The lemma for a written form (λόγος), with part of speech and gender. |
| [`02_lemmas_per_pos.rq`](queries/02_lemmas_per_pos.rq) | The number of lemmas per part of speech. |
| [`03_nouns_per_gender.rq`](queries/03_nouns_per_gender.rq) | The number of noun lemmas per gender. |
| [`04_homographs.rq`](queries/04_homographs.rq) | Citation forms shared by more than one lemma, with the analyses that tell them apart. |
| [`05_spelling_variants.rq`](queries/05_spelling_variants.rq) | Lemmas with more than one written representation. |
| [`06_dataset_statistics.rq`](queries/06_dataset_statistics.rq) | The VoID statistics of the lemma bank: version, triples, lemmas and triples per property. |

Run a query on the `.rete` file of a release, without downloading all of it
(`pip install rete-graph`):

```python
import rete_graph as rete
graph = rete.open("https://ligre-lod.github.io/query-interface/data/ligre.rete")
for row in graph.query(open("queries/02_lemmas_per_pos.rq").read()):
    print(row)
```

## Quality and known limitations

- The lemma list is based on the Ancient Greek WordNet (AGWN), whose lemmas
  were partly generated automatically. It therefore contains errors, such as
  wrong parts of speech or genders and lemmas that occur more than once.
- This release publishes the list as compiled by Swaelens, Mambrini &
  Passarotti (2026), without corrections.
- Proper nouns are not distinguished from common nouns: personal and place
  names are tagged `lila:noun`.
- Every noun has a gender: the build (`loader/load_lemmas.py`) refuses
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
  each file. The build applies them on top of the source list.
  The folder is the complete history of changes to LiGre (see
  [data/corrections/README.md](data/corrections/README.md)).
- **Checked automatically.** On every pull request,
  `scripts/check_corrections.py` checks that every correction applies, shows
  each change (now → after) and the ids it will get, and validates the
  lemmas it touches against the SHACL shapes in `shapes/lemma.shacl.ttl`.
  Reviewers only judge the content.
- **IRIs stay stable.** A corrected lemma keeps its IRI. A lemma that is
  merged into another one or removed is not deleted: its IRI keeps resolving,
  marked `owl:deprecated true` and, if it was merged, `dcterms:isReplacedBy`
  the lemma that replaces it. Ids are never reused (see [IRIs](#iris)).

## Project components

- **`data/`**: the source data of the lemma bank and its corrections.
- **`loader/`**: the code that builds the RDF of the lemmas straight from
  `data/` (`load_lemmas.py`, `lemma_rdf.py`) and reads the corpus releases
  (`corpora.py`). There is no database: the triples are built from the source
  tables and the corrections in a few seconds.
- **`scripts/`**: the data dump (`export_ttl.py`), the `.rete` file of the
  knowledge base (`build_rete.py`), the checks of corrections and dumps
  (`check_corrections.py`) and the release (`generate_release.py`).
- **`ttl/`**: the data dump, built from `data/`, and the dataset descriptions.
- **[query-interface](https://github.com/ligre-lod/query-interface)**: a
  React frontend, in its own repository, to search and browse the lemma bank,
  deployed at
  [ligre-lod.github.io/query-interface](https://ligre-lod.github.io/query-interface/).
  It queries the `.rete` file of a release in the browser, and shows every
  resource of the knowledge base (a lemma, a token, a dataset) on its own page.
  It was forked from the [Linking Italian](https://github.com/LiITA-LOD/query-interface) project.

### The knowledge base as a .rete file

`scripts/build_rete.py` builds the whole LiGre Knowledge Base as one
[Rete](https://caviri.github.io/rete/) file, `rete/ligre.rete`: an indexed,
compressed RDF file that can be queried with SPARQL where it is hosted,
because a query reads only the parts of the file it needs (with HTTP range
requests). It holds

- the lemmas, built from `data/` as in the dump;
- `ttl/ligre_void.ttl`, the descriptions of the knowledge base, the lemma bank,
  the corpora and the linksets, with their statistics;
- the linksets in `ttl/linksets/`;
- the corpus releases described in `ttl/corpora/`, downloaded from their
  release (and kept in `rete/cache/`).

The example queries in `queries/` are embedded in the file. The release
workflow builds the file and attaches it to the GitHub release; the search
interface publishes the file of a release next to it.

```bash
pip install -r requirements.txt
python scripts/build_rete.py                 # writes rete/ligre.rete
python scripts/build_rete.py --input PapyGreek=path/to/complete_papygreek.ttl.gz   # a local corpus dump
```

## Corpora in the knowledge base

Like the [LiLa Knowledge Base](https://lila-erc.eu/sparql/), the knowledge base
holds the corpora linked to the lemma bank, so a query can combine the
tokens of a corpus with the lemmas they are linked to. A corpus is published
in its own repository, as a Turtle dump; the knowledge base holds one of its
releases. So far this is PapyGreek–LiGre.

### Which releases are included

`ttl/corpora/` holds the description of each corpus release in the knowledge
base, copied from the release (e.g. `PapyGreek_corpus.ttl`). Each
`powla:Corpus` in it needs one `dcat:downloadURL` (the dump, plain or
gzipped Turtle) and a `dcat:version`. The corpus id is the name after
`data/corpora/` in its IRI (`PapyGreek`). The corpus itself, its description
and its `powla:hasSubDocument` links come from `ttl/ligre_void.ttl`, which
includes these descriptions.

### From the dump to the knowledge base

`loader/corpora.py` reads the dump of each release and keeps the triples about
the resources under the corpus IRI: its documents, citation structures,
citation units and tokens. It knows no corpus by name. It refuses

- a dump without resources under the corpus IRI;
- a `lila:hasLemma` that is not a LiGre lemma IRI, or a lemma that is not in
  the lemma bank.

Tokens linked to a retired lemma are kept, with a warning: they resolve as
deprecated until the corpus links to the lemma that replaces it.
To check the corpora without building the `.rete` file, or with a local copy of
a dump:

```bash
python loader/corpora.py --input PapyGreek=path/to/PapyGreek.ttl.gz
```

To include a new release, copy its description into `ttl/corpora/` and build
the `.rete` file again.

### Querying

For example, the most frequent lemmas of PapyGreek–LiGre with their written
form:

```sparql
PREFIX lila: <http://lila-erc.eu/ontologies/lila/>
PREFIX powla: <http://purl.org/powla/powla.owl#>
PREFIX ontolex: <http://www.w3.org/ns/lemon/ontolex#>
SELECT ?lemma ?writtenRep (COUNT(?token) AS ?tokens) WHERE {
  ?token a powla:Terminal ; lila:hasLemma ?lemma .
  ?lemma ontolex:writtenRep ?writtenRep .
} GROUP BY ?lemma ?writtenRep ORDER BY DESC(?tokens) LIMIT 10
```

## Linksets in the knowledge base

A linkset links the entries of another lexical resource to LiGre lemmas. Like a
corpus, it is published in its own repository, and the knowledge base holds one
of its releases. Unlike a corpus, it is small, so the release is kept in this
repository.

- `ttl/linksets/` holds, for each linkset in the knowledge base, the Turtle file
  of its release (e.g. `IGVLL_LiGre.ttl`: the links with their description)
  and its description on its own (`IGVLL_LiGre_description.ttl`), both copied
  from the release.
- `scripts/build_rete.py` adds every linkset in `ttl/linksets/` (not the
  `*_description.ttl` files) to the `.rete` file. The links point to LiGre
  lemmas, so they can be followed to the lemmas and to the corpus tokens linked
  to them.
- `scripts/generate_release.py` adds the description of each linkset to
  `ttl/ligre_void.ttl`, and refuses a release in which a linkset links to a
  lemma that is not in the dump or is deprecated.

The [IGVLL–LiGre linkset](https://github.com/ligre-lod/igvll)
(<https://w3id.org/ligre/data/linksets/IGVLL/id/linkset>) links the Greek
words (`lemonEty:Etymon`) of IGVLL to their LiGre lemma with
`ontolex:canonicalForm`, the property IGVLL uses for the citation form of an
etymon. Like IGVLL, it is licensed under CC BY-NC-SA 4.0. IGVLL itself is not part of the knowledge base. For example, the IGVLL
Greek words that occur in PapyGreek–LiGre, with their number of tokens:

```sparql
PREFIX lila: <http://lila-erc.eu/ontologies/lila/>
PREFIX ontolex: <http://www.w3.org/ns/lemon/ontolex#>
SELECT ?etymon ?writtenRep (COUNT(?token) AS ?tokens) WHERE {
  ?etymon ontolex:canonicalForm ?lemma .
  ?lemma ontolex:writtenRep ?writtenRep .
  ?token lila:hasLemma ?lemma .
} GROUP BY ?etymon ?writtenRep ORDER BY DESC(?tokens) LIMIT 10
```

To include a new release of a linkset, copy its two files into `ttl/linksets/`
and build the `.rete` file again. A new linkset also goes into `dcat:dataset` and
`void:subset` in `ttl/knowledge_base_description.ttl`.

## Dataset description

`ttl/lemmabank_description.ttl` describes the Lemma Bank
(`https://w3id.org/ligre/data/id/lemma/LemmaBank`) in Dublin Core, DCAT and
VoID. `scripts/export_ttl.py` merges it into `ligre_lemmabank.ttl` and adds VoID
statistics (triples, entities, class and property partitions) counted on the
exported lemmas. It also writes the description with those statistics on its
own to `ttl/lemmabank_void.ttl` (or `VOID_OUTPUT`). `VOID_INCLUDE` adds other
descriptions to that file (paths separated by `:`). The VoID file of the whole
knowledge base, published at https://ligre-lod.github.io/.well-known/void,
combines `ttl/knowledge_base_description.ttl` (the LiGre Knowledge Base, with
the lemma bank, the corpora and the linksets as subsets), the description of
each released corpus in `ttl/corpora/` and of each released linkset in
`ttl/linksets/`:

Without `TTL_INPUT`, `scripts/export_ttl.py` builds the lemmas from `data/`.

```bash
TTL_INPUT=ttl/ligre_lemmabank.ttl TTL_OUTPUT=ttl/ligre_lemmabank.ttl VOID_OUTPUT=ttl/ligre_void.ttl \
  VOID_INCLUDE=ttl/knowledge_base_description.ttl:ttl/corpora/PapyGreek_corpus.ttl:ttl/linksets/IGVLL_LiGre_description.ttl \
  python scripts/export_ttl.py
cp ttl/ligre_void.ttl ../ligre-lod/.well-known/void
cp ttl/ligre_void.ttl ../ligre-lod/.well-known/void.ttl
```

To add or refresh the description of an existing dump without building the lemmas again:

```bash
TTL_INPUT=ttl/ligre_lemmabank.ttl TTL_OUTPUT=ttl/ligre_lemmabank.ttl python scripts/export_ttl.py
```

## Local setup

Everything runs with Python and the packages in `requirements.txt`; there is
no database or server to run:

```bash
pip install -r requirements.txt
python loader/load_lemmas.py                 # build the lemmas from data/ and check them against the ids
python scripts/export_ttl.py                 # the dump, ttl/ligre_lemmabank.ttl, and ttl/lemmabank_void.ttl
python scripts/build_rete.py                 # the knowledge base, rete/ligre.rete
python scripts/check_corrections.py          # check the corrections, as on a pull request
```

To search and browse the result, run the
[query-interface](https://github.com/ligre-lod/query-interface) next to this
repository: `pnpm run data` there copies `rete/ligre.rete` into the interface.

## IRIs

Resources are minted under the persistent namespace `https://w3id.org/ligre`.

Lemma IRIs are persistent. The id of every lemma is fixed in
`data/lemma_ids.tsv`, and the build only uses those ids, so lemma IRIs do not
change between releases. After changing the source data, run

```bash
python loader/load_lemmas.py --assign-ids
```

to update the file (the build refuses data that does not match it):

- new lemmas get new ids;
- a lemma that is removed, or merged into another one, is retired: its id is
  never reused, and its IRI stays available with `owl:deprecated true` and,
  if it was merged, `dcterms:isReplacedBy` the lemma that replaces it.

## Versioning and releases

Releases follow [semantic versioning](https://semver.org/) and are tagged
`vMAJOR.MINOR.PATCH`. Each tag

- builds the knowledge base as `ligre.rete` and attaches it to the GitHub
  release (`.github/workflows/release.yaml`), and
- is archived on Zenodo through the GitHub integration, with a DOI for the
  release and a concept DOI for all releases (metadata in `.zenodo.json`).

Changes per release are listed in [CHANGELOG.md](CHANGELOG.md); the release
procedure is in [RELEASING.md](RELEASING.md).

## Sustainability

LiGre is maintained by Paulien Lemay (Ghent Centre for Digital Humanities,
Ghent University) at least until the end of the maintainer's PhD, expected
in 2030. Maintenance is then planned to pass to the Ghent Centre for Digital
Humanities; this plan is not yet final.
LiGre needs no server: the search interface and the `.rete` file of the
knowledge base are static files on GitHub Pages, which are queried in the
browser. The IRIs use the [w3id.org](https://w3id.org/) persistent namespace,
so they can be redirected if hosting changes, and every release is archived on
Zenodo, so the data stays available independently of the live services. Issues and corrections can be
reported through the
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
