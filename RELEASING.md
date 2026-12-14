# Releasing

A release is a `vMAJOR.MINOR.PATCH` tag on `main`. Pushing the tag makes the GitHub release, which Zenodo archives with
a DOI, and publishes the website with the new data.

1. **Changelog.** List the changes under `## [Unreleased]` in `CHANGELOG.md`.
2. **Ids**, if something changed in `data/` (e.g. merged corrections). Check the new, kept and retired ids it prints:

   ```bash
   python scripts/lemmas.py --assign-ids
   ```

3. **Corpora and linksets**, if one has a new release. Copy its files from that release: the description of a corpus
   into `ttl/corpora/`, the Turtle file and the description of a linkset into `ttl/linksets/`. A new corpus or linkset
   also goes into `dcat:dataset` and `void:subset` in `ttl/knowledge_base_description.ttl`.
4. **Prepare.** This sets the version and date in `CHANGELOG.md` and `CITATION.cff`, records the release of the new
   correction files, writes `ttl/`, and checks that the dump has exactly the lemmas of `data/` and that the linksets
   link to existing lemmas. If it fails, every file is put back as it was.

   ```bash
   python scripts/release.py prepare X.Y.Z
   ```

5. **Look at it**: `python scripts/build.py site`, then `cd site && pnpm dev`.
6. **Commit, tag and push:**

   ```bash
   git add -A
   git commit -m "Release X.Y.Z"
   git tag -a vX.Y.Z -m "LiGre Lemma Bank X.Y.Z"
   git push origin main vX.Y.Z
   ```

   The release workflow validates every lemma, checks that the tag matches the files, makes the release, attaches
   `ligre.rete` to it and publishes the website. If the metadata does not match, no release is made: fix it, move the
   tag and push again. If only the website fails, use *Re-run failed jobs*.
7. **Knowledge base description.** Copy `ttl/ligre_void.ttl` to `.well-known/void` and `.well-known/void.ttl` in the
   [ligre-lod.github.io](https://github.com/ligre-lod/ligre-lod.github.io) repository, and add the DOI of the release to the table in
   `README.md`.

To publish a change of the website without a release, start the *Release* workflow by hand on `main`.

`rete-graph` writes `ligre.rete` (`requirements.txt`) and reads it (`site/package.json`). Its file format can still
change, so always change both to the same version; the workflows check this.
