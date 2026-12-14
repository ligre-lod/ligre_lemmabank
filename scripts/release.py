#!/usr/bin/env python3
"""Prepare a release, or check that a tag matches what was prepared (see RELEASING.md).

    python scripts/release.py prepare X.Y.Z
    python scripts/release.py check X.Y.Z
"""
import datetime
import re
import sys

from rdflib import Graph, Literal, URIRef
from rdflib.namespace import OWL, RDF

from build import DUMP, LEMMABANK_VOID, LIGRE_VOID, LINKSETS, LSJ_DESCRIPTION, LSJ_LINKS, ROOT, build_dump, citation
from corrections import correction_files, read_releases, write_releases
from lemmas import LEMMA, LILA, build_lemma_data, check_ids, lemma_graph

CHANGELOG = ROOT / "CHANGELOG.md"
CITATION = ROOT / "CITATION.cff"
RELEASES = ROOT / "data" / "corrections" / "RELEASES.tsv"
COMPARE = "https://github.com/ligre-lod/ligre_lemmabank/compare"


def fail(message):
    sys.exit(f"error: {message}")


def changelog_section(version):
    match = re.search(rf"^## \[{re.escape(version)}\] - (\S+)\n(.*?)(?=^## |^\[)", CHANGELOG.read_text(), re.M | re.S)
    return match and (match.group(1), match.group(2).strip())


def data_errors():
    """What is wrong with the dump or the linksets: they must have exactly the lemmas of data/."""
    data = build_lemma_data()
    check_ids(data.final_lemmas, data.active)
    lemmas = lemma_graph(data.variants, data.lv_groups, data.active, data.retired)
    dump = Graph().parse(DUMP)
    in_dump = {triple for triple in dump if str(triple[0]).removeprefix(LEMMA).isdigit()}
    errors = []
    if in_dump != set(lemmas):
        errors.append(f"{DUMP.name} does not have the lemmas of data/: {len(set(lemmas) - in_dump)} statements are "
                      f"missing and {len(in_dump - set(lemmas))} are not in data/; run 'build.py dump'")
    current, deprecated = set(lemmas.subjects(RDF.type, LILA.Lemma)), set(lemmas.subjects(OWL.deprecated, Literal(True)))
    for path in LINKSETS:
        linked = {term for triple in Graph().parse(path) for term in triple
                  if isinstance(term, URIRef) and str(term).removeprefix(LEMMA).isdigit()}
        for problem, found in (("not in LiGre", linked - current - deprecated),
                               ("deprecated; link to the lemmas that replace them", linked & deprecated)):
            if found:
                errors.append(f"{path.name} links to {len(found)} lemmas that are {problem}, e.g. {sorted(found)[:3]}")
    return errors


def mark_corrections(version):
    releases = read_releases()
    new = [path.name for path in correction_files() if path.name not in releases]
    releases.update({name: version for name in new})
    write_releases(releases)
    return len(new)


def prepare(version):
    date = datetime.date.today().isoformat()
    changelog = CHANGELOG.read_text()
    if "## [Unreleased]" not in changelog:
        fail("CHANGELOG.md has no '## [Unreleased]' section")
    if f"## [{version}]" in changelog:
        fail(f"CHANGELOG.md already has a section for {version}")
    link = re.search(rf"^\[Unreleased\]: {re.escape(COMPARE)}/(v\S+)\.\.\.HEAD$", changelog, re.M)
    if not link:
        fail("CHANGELOG.md has no '[Unreleased]: .../compare/vX.Y.Z...HEAD' link")
    changed = [CHANGELOG, CITATION, RELEASES, DUMP, LSJ_LINKS, LSJ_DESCRIPTION, LEMMABANK_VOID, LIGRE_VOID]
    snapshot = {path: path.read_bytes() for path in changed}
    try:
        write_release(version, date, changelog, link)
    except BaseException as error:
        for path, content in snapshot.items():
            path.write_bytes(content)
        fail(f"prepare stopped ({error}); every file is back as it was, so you can run it again")


def write_release(version, date, changelog, link):
    changelog = changelog.replace("## [Unreleased]", f"## [Unreleased]\n\n## [{version}] - {date}", 1)
    changelog = changelog.replace(link.group(0), f"[Unreleased]: {COMPARE}/v{version}...HEAD\n"
                                                 f"[{version}]: {COMPARE}/{link.group(1)}...v{version}")
    CHANGELOG.write_text(changelog)

    citation = CITATION.read_text()
    citation = re.sub(r"^version: .*$", f"version: {version}", citation, flags=re.M)
    citation = re.sub(r"^date-released: .*$", f"date-released: {date}", citation, flags=re.M)
    CITATION.write_text(citation)
    print(f"set version {version} and date {date} in CHANGELOG.md and CITATION.cff")
    print(f"recorded release {version} for {mark_corrections(version)} new correction files in "
          f"data/corrections/RELEASES.tsv")

    build_dump()
    errors = data_errors()
    if errors:
        raise RuntimeError("; ".join(errors))


def check(version):
    errors = []
    fields = citation()
    if fields["version"] != version:
        errors.append(f"CITATION.cff has version {fields['version']}")
    section = changelog_section(version)
    if not section:
        errors.append(f"CHANGELOG.md has no '## [{version}] - <date>' section")
    elif section[0] != fields["date-released"]:
        errors.append(f"CHANGELOG.md date {section[0]} differs from CITATION.cff date {fields['date-released']}")
    for path in (LEMMABANK_VOID, LIGRE_VOID):
        if f'dcat:version "{version}"' not in path.read_text():
            errors.append(f"{path.relative_to(ROOT)} does not describe version {version}; run 'prepare'")
    releases = read_releases()
    for path in correction_files():
        if path.name not in releases:
            errors.append(f"data/corrections/{path.name} is not in data/corrections/RELEASES.tsv; run 'prepare'")
    errors += data_errors()
    if errors:
        fail("release metadata does not match v" + version + ":\n  " + "\n  ".join(errors))
    print(section[1])


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("prepare", "check"):
        fail(__doc__)
    command, version = sys.argv[1], sys.argv[2].removeprefix("v")
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        fail(f"'{version}' is not MAJOR.MINOR.PATCH")
    {"prepare": prepare, "check": check}[command](version)
