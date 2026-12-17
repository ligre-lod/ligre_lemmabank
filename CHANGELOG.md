# Changelog

All notable changes to the LiGre Lemma Bank are listed here. Releases follow
[semantic versioning](https://semver.org/).

The tags v0.0.1 to v0.0.6 were development versions, not published releases:
they have no GitHub release and no DOI. Since v0.0.5 the deployed endpoint has
minted lemma IRIs under `https://w3id.org/ligre`.

## [Unreleased]

## [0.12.0] - 2026-12-17

### Added
- 18 corrections from the review of the 56 linked nouns whose gender differs
  between LiGre and Wikidata (`data/corrections/2026-12-17_wikidata-gender-review.tsv`):
  - 7 genders corrected (γύψ, θρίψ, σμάραγδος, ἄκατος, ἄκυλος, ῥίψ, φῶς).
  - Αἰγύπτιος, Θεσσαλός and Μολοσσός become masculine nouns (the people),
    with the adjective as a lemma of its own.
  - Ἱσπανός becomes an adjective.
  - στοιχάς becomes a feminine noun (a plant), with the adjective as lemma
    variant.
- The correction action `remove-variant`, to take a lemma out of a group of
  lemma variants.
- The Turtle file of a lemma, which w3id.org serves to RDF clients, also holds the links of the IGVLL–LiGre and
  Wikidata–LiGre linksets to that lemma, so a client that looks up a lemma finds the IGVLL etymons and Wikidata
  lexemes linked to it.

### Changed
- The Wikidata–LiGre linkset 0.2.0, made from this release: 9,931 links
  instead of 9,884. When several lexemes match one lemma, the lexeme whose
  lemma is the label of that lemma is now linked.
- The name of a people and its adjective are separate lemmas, not lemma
  variants, as LiLa has *graecus* and *romanus*: the link between Μάγος
  (*Magian*) and the adjective μάγος, added in 0.11.0, is removed.
- The page of a lemma calls the resources that refer to it *Linked resources*
  instead of *Linked from*: links such as those of the Wikidata–LiGre linkset
  are stated by LiGre, not by the resource they come from.

## [0.11.0] - 2026-12-15

### Added
- 80 corrections from the review of a sample of Wikidata lexemes that LiGre
  could not link (`data/corrections/2026-12-15_wikidata-review.tsv`):
  - 23 spellings become written representations of an existing lemma:
    older Attic ξυν- for συν- (ξυγγράφω), Ionic, Doric and Epic spellings
    (κληΐς, νεότας, ἄεθλος), a diaeresis (ἀγαθοποιΐα), and the lowercase form
    of a lemma that LSJ capitalises (βακχεία, μάγος).
  - 14 lemmas are added as lemma variants of an existing lemma: other lemma
    forms of 3 verbs (ὀμνύω next to ὄμνυμι), 10 nouns that are the substantive
    use of an adjective (ποτόν, ἔντομον), and the adjective μάγος.
  - 29 lemmas that were missing (δέκα, ποσός, κοχλίας, γλωχίς).
- *Which action to use* in `data/corrections/README.md`: how LiGre models
  spelling variants, alternative lemmas, pronominal adjectives, accents and
  capitals, following LiLa.

### Removed
- The column `lexicons` in the CSV file of the search on the website: it was
  always empty. The columns are now `lemma`, `pos` and `writtenForms`.

## [0.10.1] - 2026-12-14

### Removed
- The SPARQL endpoint `https://ligre.ugent.be/sparql`, from the documentation
  and the dataset descriptions: the server is turned off. Query `ligre.rete`
  instead, in the browser or with `rete-graph` (see the README). The lemmas,
  their ids and their triples are the same.

## [0.10.0] - 2026-12-14

### Changed
- LiGre no longer needs a database or a server: Postgres, Ontop, LodView and
  Docker are gone. `scripts/build.py` makes the Turtle dump and `ligre.rete`
  directly from `data/`. The lemmas, their ids and their triples are the same.
- The search interface is now part of this repository (`site/`) and reads
  `ligre.rete` in the browser.
- `ttl/ligre_lemmabank.hashes.tsv` is gone: a release validates every lemma.

### Added
- Links to LSJ: 100,282 of the 100,489 lemmas (99.8%) are spelled like a
  headword of LSJ and have an `rdfs:seeAlso` link to its page in Logeion
  (`ttl/linksets/LiGre_LSJ.ttl`), also as a button on the page of the lemma.
- A page to query the knowledge base with SPARQL in the browser.
- A static Turtle file for every lemma and every text of a corpus.
- The check on pull requests refuses a change that removes a lemma id.

## [0.9.1] - 2026-12-11

### Added
- The Wikidata–LiGre linkset 0.1.0 in `ttl/linksets/`: 9,884 of the 11,628
  Ancient Greek lexemes of Wikidata (85%) linked to their LiGre lemma with
  `ontolex:canonicalForm`, matched against this lemma bank 0.9.0, and listed in
  the description of the knowledge base. Like Wikidata, it is CC0 1.0.

## [0.9.0] - 2026-12-11

### Changed
- Parts of speech corrected with the LSJ
  (`data/corrections/2026-12-11_lsj-corrections.tsv`). The source list tagged a
  lemma as a noun, with a gender, when its LSJ entry had a definite article
  anywhere; in these entries the article belongs to another word printed inside
  the entry. 158 verbs tagged as nouns become verbs (παρυλίζω: the article is
  that of παρυλισμός, ὁ), and 870 adjectives tagged as nouns become adjectives
  (διάστυλος: διάστυλον, τό; γραφικός: -κή, ἡ, the art of painting). They keep
  their ids. Every row quotes the LSJ head line and the article.

### Added
- 289 adjectives that LiGre had only as nouns, in the same file: where LSJ uses
  the adjective itself as a noun (ὕπατος, ὁ, consul; γεώλοφος, ὁ, hill), the
  noun stays and the adjective is added as its lemma variant, as LiLa does for
  socius and aureus.
- No database schema change: load the lemmas and deploy the new image.

## [0.8.2] - 2026-11-30

### Added
- The whole LiGre Knowledge Base as one [Rete](https://caviri.github.io/rete/)
  file, `ligre.rete`: `scripts/build_rete.py` packs the released Turtle files
  (the lemma bank dump, the dataset descriptions, the linksets and the corpus
  dumps) into it, with the example queries. It holds the same data as the
  endpoint and can be queried with SPARQL without a server. The release
  workflow attaches it to every release and publishes the latest at
  <https://ligre-lod.github.io/ligre_lemmabank/ligre.rete>, which the
  description of the knowledge base lists as a distribution.

## [0.8.1] - 2026-11-18

### Changed
- The description of PapyGreek–LiGre 0.5.0 in `ttl/corpora/`, which links to
  LiGre 0.8.0: 48,315 of 54,969 tokens are linked (87.9%).
- The DOI of 0.8.0 in the README.
- No data or schema change: the lemmas are unchanged. Load the corpora and
  deploy the new image.

## [0.8.0] - 2026-11-18

### Added
- Lemmas that PapyGreek showed to be missing from LiGre
  (`data/corrections/2026-11-18_papygreek-missing-lemmas.tsv`): the pronouns σύ
  and σεαυτοῦ, the nouns ὄνομα and Σαραπιεῖον, the adjective δίδυμος and 24
  personal and place names (Ζήνων, Σαραπίων, Ἀθηνόδωρος, Ὀξύρυγχος, …).

### Changed
- Proper nouns may be without a gender, for indeclinable names whose gender
  cannot be given, such as the Egyptian months (Θώθ). Common nouns still need
  exactly one. The SHACL shape (`shapes/lemma.shacl.ttl`), the loader and the
  check of correction files accept a `PROPN` with an empty gender. As in LiLa,
  where a gender is optional.
- No database schema change: load the lemmas and deploy the new image.

## [0.7.1] - 2026-11-17

### Changed
- The description of PapyGreek–LiGre 0.4.0 in `ttl/corpora/`, which links to
  LiGre 0.7.0: 46,070 of 54,969 tokens are linked (83.8%).
- The DOI of 0.7.0 in the README.
- No data or schema change: the lemmas are unchanged. Load the corpora and
  deploy the new image.

## [0.7.0] - 2026-11-17

### Added
- Corrections from the review of the spelling variants in PapyGreek
  (`data/corrections/2026-11-17_papygreek-spelling-variants.tsv`): 51
  personal names that LiGre only had as an adjective, as new proper nouns
  (Ἀλέξανδρος, Φίλιππος, Ὀνήσιμος, …); 6 middle verbs that LSJ treats as the
  usual form of the verb, as new lemmas and lemma variants of their active
  (δέομαι of δέω, χαρίζομαι of χαρίζω, …); and 3 spelling variants as written
  representations (συμμίγνυμι, ἀρσενικός, ἀπαλλάττω). 57 new lemmas
  (100118–100174); no lemma is changed, merged or retired.
- The IGVLL–LiGre linkset 0.2.0: 1,456 links, of which 75 were added after
  manual review.
- No database change: load the lemmas and deploy the new image.

## [0.6.2] - 2026-11-17

### Fixed
- Authors of the dataset: Francesco Mambrini, co-author of the lemma list and
  of Swaelens, Mambrini & Passarotti (2026), is added as creator in
  `CITATION.cff`, `.zenodo.json` and the dataset description
  (`dcterms:creator`). Marco Passarotti's ORCID was wrong: the descriptions
  gave Francesco Mambrini's iD (0000-0003-0834-7562) for him; his own is
  0000-0002-9806-7187. The Zenodo metadata no longer lists Francesco Mambrini
  as data collector.
- No data or schema change: the lemmas are unchanged. Deploy the new image.

## [0.6.1] - 2026-11-17

### Changed
- The endpoint serves PapyGreek–LiGre 0.3.0: `ttl/corpora/PapyGreek_corpus.ttl`
  is copied from that release, so `ttl/ligre_void.ttl` describes it. Its
  tokens and links are the same as in 0.2.0. The lemmas are unchanged.
- No schema change. Reload the corpora (`loader/load_corpora.py`) and deploy
  the new image.

## [0.6.0] - 2026-11-12

### Added
- Linksets from other lexical resources to the lemmas, served by the endpoint
  as static facts next to `ttl/ligre_void.ttl` (see *Linksets in the endpoint*
  in the README): `ttl/linksets/` holds each released linkset and its
  description, `ontop/entrypoint.sh` joins them into the facts of Ontop, and
  `scripts/generate_release.py` adds their descriptions to
  `ttl/ligre_void.ttl` and refuses links to lemmas that are not in the dump or
  are deprecated.
- The IGVLL–LiGre linkset 0.1.0: the Greek words of the Index Graecorum
  Vocabulorum in Linguam Latinam linked to their LiGre lemma
  (`ontolex:canonicalForm`), 1,381 links, a subset of the LiGre Knowledge Base,
  licensed under CC BY-NC-SA 4.0 like IGVLL.
- No database change: deploying the new image is enough.

## [0.5.0] - 2026-11-12

### Changed
- A corpus token can link to several lemmas, as a crasis does in
  PapyGreek–LiGre 0.2.0 (κοὐκ: καί and οὐ): the links are in the new table
  `corpus.token_lemma` (one row per token and lemma) instead of the column
  `corpus.token.id_lemma`, and the loader and the Ontop mapping use it. The
  loader names the columns it copies.
- Schema change for existing databases, in two steps, so that the endpoint
  keeps working in between:
  1. **before** deploying the new Ontop image:
     ```sql
     BEGIN;
     CREATE TABLE IF NOT EXISTS corpus.token_lemma (
       token_iri text NOT NULL REFERENCES corpus.token (iri) ON DELETE CASCADE,
       id_lemma int NOT NULL,
       PRIMARY KEY (token_iri, id_lemma)
     );
     CREATE INDEX IF NOT EXISTS ix_token_lemma_lemma ON corpus.token_lemma (id_lemma);
     INSERT INTO corpus.token_lemma (token_iri, id_lemma)
       SELECT iri, id_lemma FROM corpus.token WHERE id_lemma IS NOT NULL
       ON CONFLICT DO NOTHING;
     COMMIT;
     ```
     (grant `SELECT` on `corpus.token_lemma` if Ontop connects as another user);
  2. deploy the new image, load the corpora (`loader/load_corpora.py`), and
     then drop the old column: `ALTER TABLE corpus.token DROP COLUMN IF EXISTS id_lemma;`

## [0.4.0] - 2026-11-12
### Added
- Two correction actions: `add-wr` gives a lemma another written
  representation, `add-variant` links two lemmas as lemma variants
  (`lila:lemmaVariant`), following the definitions of Swaelens, Mambrini &
  Passarotti (2026). See `data/corrections/README.md`.
- The initial set of correction based upon PapyGreek linking

## [0.3.0] - 2026-11-12

### Added
- Corrections: anyone can correct the lemmas with a pull request that adds a
  file to `data/corrections/` (one row per change: correct, add, merge or
  retire), with its reason, evidence and author. The loader applies them on
  top of the unchanged source list; corrected lemmas keep their id, merged
  and retired lemmas stay as deprecated. See `CONTRIBUTING.md` and
  `data/corrections/README.md`.
- `scripts/check_corrections.py` and the *Check corrections* workflow check
  every correction pull request, with SHACL shapes for the lemmas
  (`shapes/lemma.shacl.ttl`). An issue form for corrections and a pull
  request template.
- `generate_release.py prepare` records the release of every new correction
  file in `data/corrections/RELEASES.tsv`.
- Retired and merged lemmas keep their `rdfs:label`, so that their IRI still
  shows which lemma it was.

### Changed
- Corpora are loaded generically: `loader/load_corpora.py` loads every corpus
  described in `ttl/corpora/` into one `corpus` schema
  (`database/schema_corpora.sql`), and one part of the mapping serves them
  all, so a new corpus needs no code. It replaces `data/load_papygreek.py` and
  the `papygreek` schema. The endpoint serves the same PapyGreek–LiGre triples.
- The repository is organised by role: `data/` holds only data, `database/`
  the Postgres schema and `loader/` the loaders with their Docker image
  (`data/generate_lemma_data.py` is now `loader/load_lemmas.py`). The Compose
  service `papygreek-loader` is now `corpus-loader`.
- The release check compares the dump with the data in `data/` (lemmas,
  ids, retired lemmas), and validates with SHACL only the lemmas that changed
  since the previous release, using a hash per lemma in
  `ttl/ligre_lemmabank.hashes.tsv`. `prepare` restores every file when a step
  fails.
- The loaders load in one transaction with `COPY`; reading `lemma_ids.tsv` is
  no longer quadratic (43 s to 0.3 s for 100,000 lemmas). The corpus loader
  skips corpora whose release is already loaded, records the SHA-256 of each
  dump, and refuses to run without corpus descriptions.
- Database changes for existing databases, **before** deploying the new Ontop
  image (without them Ontop does not start):
  `ALTER TABLE lemma_replaced ADD COLUMN IF NOT EXISTS label varchar(64);`,
  then `psql -f database/schema_corpora.sql` and `python loader/load_corpora.py`.
  Afterwards the old schema can be dropped: `DROP SCHEMA papygreek CASCADE;`

## [0.2.0] - 2026-11-10

### Added
- The PapyGreek–LiGre corpus in the SPARQL endpoint: its documents, citation
  structures, parts, lines, sentences and tokens, with their links to the
  lemmas, are stored in Postgres (schema `papygreek`, `data/schema_papygreek.sql`)
  and mapped to RDF by Ontop, so the corpus can be queried together with the
  lemma bank and its IRIs resolve. `data/load_papygreek.py` loads the release
  described in `ttl/corpora/PapyGreek_corpus.ttl`; the endpoint serves the same
  triples as that release's dump.

### Changed
- `scripts/export_ttl.py` exports only the lemma bank from the endpoint
  (subjects under `/data/id/lemma/`), now that the endpoint also serves the
  corpus.
- Schema change for existing databases: run `data/schema_papygreek.sql` and
  load the corpus (`data/load_papygreek.py`) **before** deploying the new
  Ontop image; without the `papygreek` tables Ontop does not start.

## [0.1.1] - 2026-11-09

### Added
- The Zenodo concept DOI (10.5281/zenodo.24085996) in the README, `CITATION.cff` and, from this
  release on, as `dcterms:identifier` of the lemma bank in the VoID
  description.
- The PapyGreek–LiGre corpus (release 0.1.1) in the description of the LiGre
  Knowledge Base (`ttl/ligre_void.ttl`), from its release description in
  `ttl/corpora/PapyGreek_corpus.ttl`.

## [0.1.0] - 2026-11-09

This release publishes the lemma list of Swaelens, Mambrini & Passarotti
(2026) as it is, without corrections: the lemmas, parts of speech and genders
are the same as served by the deployed endpoint since v0.0.5. Known errors are
listed in the README.

### Added
- Persistent lemma ids: the id of every lemma, and so its IRI, is fixed in
  `data/lemma_ids.tsv` instead of depending on the order of the source data.
  The ids used by the deployed endpoint since v0.0.5 are kept. Retired
  lemmas keep their IRI, with `owl:deprecated` and `dcterms:isReplacedBy`
  (new table `lemma_replaced`).
- Dataset descriptions in Dublin Core, DCAT and VoID for the lemma bank
  (`ttl/lemmabank_description.ttl`) and for the LiGre Knowledge Base
  (`ttl/knowledge_base_description.ttl`), with VoID statistics written by
  `scripts/export_ttl.py` to `ttl/lemmabank_void.ttl` and `ttl/ligre_void.ttl`.
- Example SPARQL queries in `queries/`.
- Licences (data CC BY-SA 4.0, code MIT), `CITATION.cff` and `.zenodo.json`
  for archiving releases on Zenodo.

### Changed
- The endpoint serves `ttl/ligre_void.ttl` as static facts, so the IRIs of the
  knowledge base, the lemma bank and the corpora resolve to their descriptions.
  The Ontop image is now built from the repository root.
- Schema change for existing databases: create the table `lemma_replaced`
  (see `data/schema.sql`).
- The data dump is renamed from `ttl/ligreTTLRDF.ttl` to
  `ttl/ligre_lemmabank.ttl`.

### Removed
- The tables and columns of `data/schema.sql` that were never loaded or
  mapped to RDF (bases, hypolemmas, prefixes, suffixes, phonetic
  representations, `ligre_lu`, and the `lemma` columns `infl_cat`, `p` and
  `grad`). Existing databases keep working; the tables can be dropped.

[Unreleased]: https://github.com/ligre-lod/ligre_lemmabank/compare/v0.12.0...HEAD
[0.12.0]: https://github.com/ligre-lod/ligre_lemmabank/compare/v0.11.0...v0.12.0
[0.11.0]: https://github.com/ligre-lod/ligre_lemmabank/compare/v0.10.1...v0.11.0
[0.10.1]: https://github.com/ligre-lod/ligre_lemmabank/compare/v0.10.0...v0.10.1
[0.10.0]: https://github.com/ligre-lod/ligre_lemmabank/compare/v0.9.1...v0.10.0
[0.9.1]: https://github.com/ligre-lod/ligre_lemmabank/compare/v0.9.0...v0.9.1
[0.9.0]: https://github.com/ligre-lod/ligre_lemmabank/compare/v0.8.2...v0.9.0
[0.8.2]: https://github.com/ligre-lod/ligre_lemmabank/compare/v0.8.1...v0.8.2
[0.8.1]: https://github.com/ligre-lod/ligre_lemmabank/compare/v0.8.0...v0.8.1
[0.8.0]: https://github.com/ligre-lod/ligre_lemmabank/compare/v0.7.1...v0.8.0
[0.7.1]: https://github.com/ligre-lod/ligre_lemmabank/compare/v0.7.0...v0.7.1
[0.7.0]: https://github.com/ligre-lod/ligre_lemmabank/compare/v0.6.2...v0.7.0
[0.6.2]: https://github.com/ligre-lod/ligre_lemmabank/compare/v0.6.1...v0.6.2
[0.6.1]: https://github.com/ligre-lod/ligre_lemmabank/compare/v0.6.0...v0.6.1
[0.6.0]: https://github.com/ligre-lod/ligre_lemmabank/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/ligre-lod/ligre_lemmabank/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/ligre-lod/ligre_lemmabank/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/ligre-lod/ligre_lemmabank/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/ligre-lod/ligre_lemmabank/compare/v0.1.1...v0.2.0
[0.1.1]: https://github.com/ligre-lod/ligre_lemmabank/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/ligre-lod/ligre_lemmabank/compare/v0.0.6...v0.1.0
