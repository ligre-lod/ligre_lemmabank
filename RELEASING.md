# Releasing

Each release is a `vMAJOR.MINOR.PATCH` tag on `main`. Pushing the tag creates
the GitHub release, with the knowledge base as `ligre.rete`, which is archived
on Zenodo with a DOI.

The version and release date are set in one place, `CITATION.cff`, by
`scripts/generate_release.py`; the dataset descriptions take them from there.

## Release steps

1. **Changelog.** List the changes under `## [Unreleased]` in `CHANGELOG.md`.
2. **Ids** (only if the source data changed or corrections were merged in
   `data/corrections/`). The source tables in `data/` stay as published; the
   build applies the corrections on top of them. Update the lemma ids
   (`python loader/load_lemmas.py --assign-ids`) and check the new, kept and
   retired ids it prints, which `scripts/check_corrections.py` also previews.
3. **Prepare the release:**

   ```bash
   uv run --with rdflib --with pyshacl python scripts/generate_release.py prepare 0.1.0
   ```

   This moves the unreleased changes in `CHANGELOG.md` under the new version
   and today's date, sets both in `CITATION.cff`, records the release of the
   new correction files in `data/corrections/RELEASES.tsv`, builds the dump
   from `data/`, regenerates `ttl/lemmabank_void.ttl` and `ttl/ligre_void.ttl`
   with the new metadata and statistics, and validates the dump: its lemmas
   must be exactly those that `loader/load_lemmas.py` builds from `data/`, and
   the lemmas that changed since
   the previous release must conform to `shapes/lemma.shacl.ttl`. It then
   writes `ttl/ligre_lemmabank.hashes.tsv` (a hash per lemma), which is
   committed with the release and tells the next release which lemmas
   changed; the release workflow checks the dump the same way. If any step
   fails, `prepare` puts every file back as it was, so it can simply be run
   again. `ttl/ligre_void.ttl` also includes the descriptions of the
   released corpora in `ttl/corpora/`. When a corpus is released, copy its
   description from that release into `ttl/corpora/` (for PapyGreek–LiGre,
   `ttl/corpora/PapyGreek_corpus.ttl`); a new corpus also goes into `dcat:dataset`
   and `void:subset` in `ttl/knowledge_base_description.ttl`. It includes the
   descriptions of the released linksets in `ttl/linksets/` too, and `prepare`
   refuses a linkset that links to a lemma that is not in the dump or is
   deprecated. When a linkset is released, copy its Turtle file and its
   description from that release into `ttl/linksets/` (for IGVLL–LiGre,
   `IGVLL_LiGre.ttl` and `IGVLL_LiGre_description.ttl`); a new linkset also
   goes into `dcat:dataset` and `void:subset` in
   `ttl/knowledge_base_description.ttl`.
4. **Check** that the knowledge base builds and that the example queries in
   `queries/` still run on it:

   ```bash
   python scripts/build_rete.py
   python -c "import rete_graph as r, pathlib; g = r.open('rete/ligre.rete'); [print(p.name, len(g.query(p.read_text()))) for p in sorted(pathlib.Path('queries').glob('*.rq'))]"
   ```
5. **Commit, tag and push:**

   ```bash
   git commit -am "Release 0.1.0"
   git tag -a v0.1.0 -m "LiGre Lemma Bank 0.1.0"
   git push origin main v0.1.0
   ```

   The release workflow (`.github/workflows/release.yaml`) checks that
   `CHANGELOG.md`, `CITATION.cff` and the VoID files all describe the tagged
   version, and creates the GitHub release with the changelog entry as notes.
   If they do not match, no release is made: fix the metadata, move the tag,
   and push again.
6. **Publish.** The release workflow builds `ligre.rete` and attaches it to the
   GitHub release. Deploy the
   [query-interface](https://github.com/ligre-lod/query-interface) again (run
   its *Deploy Pages* workflow): it publishes the `ligre.rete` of the latest
   release, or of the release in its `LIGRE_RELEASE` variable. Check that the
   search works and that a lemma page, e.g.
   <https://ligre-lod.github.io/query-interface/?iri=https://w3id.org/ligre/data/id/lemma/15308>,
   loads. Copy `ttl/ligre_void.ttl` of the release to `.well-known/void` and
   `.well-known/void.ttl` in the
   [ligre-lod](https://github.com/ligre-lod/ligre-lod) repository.
