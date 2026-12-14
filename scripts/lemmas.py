#!/usr/bin/env python3
"""The lemmas of LiGre: read from data/, with the corrections applied, and turned into triples.

    python scripts/lemmas.py               check that data/lemma_ids.tsv matches the lemmas
    python scripts/lemmas.py --assign-ids  update data/lemma_ids.tsv after a change in data/

An id is never reused and never moves to another lemma: a corrected lemma keeps its id, and a merged or removed
lemma keeps its IRI as a deprecated one.
"""
import argparse
import csv
import sys
from dataclasses import dataclass
from pathlib import Path

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCTERMS, OWL, RDF, RDFS

from corrections import apply_corrections, correction_files, gen_for, read_corrections

DATA = Path(__file__).resolve().parent.parent / "data"

IDS_HEADER = ["id_lemma", "lemma", "pos", "gen", "status", "replaced_by"]


def load_tsv_rows(tsv_path):
    rows = []
    with open(tsv_path, newline="", encoding="utf-8") as f:
        reader = csv.reader(f, delimiter="\t")
        header = next(reader)
        assert header == ["lemma", "pos", "gender"], f"unexpected header: {header}"
        for row_num, row in enumerate(reader, start=2):
            label, pos, gender = row
            rows.append((row_num, label, pos, gender))
    return rows


def check_noun_genders(rows):
    missing = [(row_num, label, gender) for row_num, label, pos, gender in rows
               if (pos == "NOUN" and gender not in ("f", "m", "n"))
               or (pos == "PROPN" and gender not in ("", "f", "m", "n"))]
    assert not missing, f"nouns without gender f, m or n, or proper nouns with another gender: {missing}"


def dedup(rows):
    seen = {}
    kept = []
    skipped = []
    for row_num, label, pos, gender in rows:
        key = (label, pos, gender)
        if key in seen:
            skipped.append((row_num, label, pos, gender, seen[key]))
            continue
        seen[key] = row_num
        kept.append((row_num, label, pos, gender))
    return kept, skipped


def print_duplicates(skipped):
    if skipped:
        print("duplicate rows skipped (row_num, lemma, pos, gender, kept_row_num):")
        for row_num, label, pos, gender, kept_row_num in skipped:
            print(f"  {row_num}\t{label}\t{pos}\t{gender}\t{kept_row_num}")
    print(f"exact duplicates skipped: {len(skipped)}")


def load_clusters(csv_path):
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader)
        assert header[1:] == ["lemma", "pos", "gender", "word_cluster", "TYPE"], (
            f"unexpected csv header: {header}"
        )

        clusters = {}
        for id_, label, pos, gender, cluster, row_type in reader:
            clusters.setdefault(cluster, []).append((int(id_), label, pos, gender, row_type))
    return clusters


def type_groups(clusters, row_type):
    groups = {}
    for cluster_id, members in clusters.items():
        matching = [m for m in members if m[4] == row_type]
        if len(matching) < 2:
            continue
        matching.sort(key=lambda m: m[0])
        groups[cluster_id] = matching
    return groups


def build_wr_variants(wr_groups, lemma_keys):
    variants = {}
    absorbed = set()
    for group in wr_groups:
        keys = [(label, pos, gender) for _id, label, pos, gender, _t in group]
        missing = [k for k in keys if k not in lemma_keys]
        if missing:
            print(f"WARNING: WR group references rows not in ligre_lemmas.tsv, "
                  f"skipping group: {missing}", file=sys.stderr)
            continue
        if any(k[1:] != keys[0][1:] for k in keys):
            print(f"WARNING: WR group has inconsistent pos/gender, skipping: {keys}",
                  file=sys.stderr)
            continue
        canonical_key = keys[0]
        variant_keys = keys[1:]
        if canonical_key in absorbed or any(k in absorbed for k in variant_keys):
            print(f"WARNING: WR group overlaps with another merge, skipping: {keys}",
                  file=sys.stderr)
            continue
        variants[canonical_key] = [k[0] for k in variant_keys]
        absorbed.update(variant_keys)
    return variants, absorbed


def build_lv_variant_groups(lv_groups, lemma_keys, absorbed):
    variant_groups = {}
    for cluster_id, members in lv_groups.items():
        keys = [(label, pos, gender) for _id, label, pos, gender, _t in members]
        missing = [k for k in keys if k not in lemma_keys]
        if missing:
            print(f"WARNING: LV group {cluster_id} references rows not in "
                  f"ligre_lemmas.tsv, skipping group: {missing}", file=sys.stderr)
            continue
        overlapping = [k for k in keys if k in absorbed]
        if overlapping:
            print(f"WARNING: LV group {cluster_id} overlaps with a WR merge, "
                  f"skipping group: {keys}", file=sys.stderr)
            continue
        variant_groups[cluster_id] = keys
    return variant_groups


def final_key(key):
    label, pos, gender = key
    return label, pos, gen_for(pos, gender)


def load_ids(ids_path):
    active, retired, seen = {}, {}, set()
    if not ids_path.exists():
        return active, retired
    with open(ids_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f, delimiter="\t")
        assert reader.fieldnames == IDS_HEADER, f"unexpected header in {ids_path}: {reader.fieldnames}"
        for row in reader:
            id_lemma = int(row["id_lemma"])
            key = (row["lemma"], row["pos"], row["gen"] or None)
            assert id_lemma not in seen, f"duplicate id {id_lemma}"
            seen.add(id_lemma)
            if row["status"] == "active":
                assert key not in active, f"two active ids for {key}"
                active[key] = id_lemma
            elif row["status"] == "retired":
                retired[id_lemma] = (key, int(row["replaced_by"]) if row["replaced_by"] else None)
            else:
                raise AssertionError(f"unknown status {row['status']!r} for id {id_lemma}")
    return active, retired


def write_ids(ids_path, active, retired):
    rows = [(id_lemma, key, "active", None) for key, id_lemma in active.items()]
    rows += [(id_lemma, key, "retired", replaced_by) for id_lemma, (key, replaced_by) in retired.items()]
    with open(ids_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow(IDS_HEADER)
        for id_lemma, (label, pos, gen), status, replaced_by in sorted(rows):
            writer.writerow([id_lemma, label, pos, gen or "", status, "" if replaced_by is None else replaced_by])


def assign_ids(final_lemmas, active, retired, moves):
    active, retired = dict(active), dict(retired)
    current = set(final_lemmas)
    changes = []

    for old, new in moves.items():
        if old in active and old not in current and new in current and new not in active:
            active[new] = active.pop(old)
            changes.append(f"kept id {active[new]}: {old} -> {new}")

    retired_by_key = {key: id_lemma for id_lemma, (key, _replaced_by) in retired.items()}
    for key in final_lemmas:
        if key not in active and key in retired_by_key:
            id_lemma = retired_by_key[key]
            del retired[id_lemma]
            active[key] = id_lemma
            changes.append(f"restored id {id_lemma}: {key}")

    next_id = max([*active.values(), *retired, 0]) + 1
    for key in final_lemmas:
        if key not in active:
            active[key] = next_id
            changes.append(f"new id {next_id}: {key}")
            next_id += 1

    for key in [key for key in active if key not in current]:
        id_lemma = active.pop(key)
        replacement = moves.get(key)
        replaced_by = active.get(replacement)
        retired[id_lemma] = (key, replaced_by)
        changes.append(f"retired id {id_lemma}: {key}" + (f", replaced by {replaced_by}" if replaced_by else ""))

    for id_lemma, (key, replaced_by) in retired.items():
        if replaced_by in retired:
            final = replaced_by
            while final in retired and retired[final][1] is not None:
                final = retired[final][1]
            retired[id_lemma] = (key, final if final in active.values() else None)
    return active, retired, changes


def check_ids(final_lemmas, active):
    current = set(final_lemmas)
    missing = [key for key in final_lemmas if key not in active]
    stale = [key for key in active if key not in current]
    if missing or stale:
        sys.exit(
            "the lemmas do not match data/lemma_ids.tsv: "
            f"{len(missing)} lemmas without an id (e.g. {missing[:3]}), "
            f"{len(stale)} active ids without a lemma (e.g. {stale[:3]}). "
            "Run `python scripts/lemmas.py --assign-ids` and commit data/lemma_ids.tsv."
        )


@dataclass
class LemmaData:
    final_lemmas: list
    variants: dict
    lv_groups: dict
    pos_tags: list
    id_moves: dict
    active: dict
    retired: dict
    applied: list


def build_lemma_data(corrections_directory=DATA / "corrections", verbose=False):
    say = print if verbose else lambda message: None
    raw_rows = load_tsv_rows(DATA / "ligre_lemmas.tsv")
    check_noun_genders(raw_rows)
    pos_tags = sorted({pos for _rn, _label, pos, _gender in raw_rows})
    lemma_entries, skipped = dedup(raw_rows)
    if verbose:
        print_duplicates(skipped)
    lemma_keys = {(label, pos, gender) for _rn, label, pos, gender in lemma_entries}

    clusters = load_clusters(DATA / "ligre_wr_lv.csv")
    wr_groups = list(type_groups(clusters, "WR").values())
    variants, absorbed = build_wr_variants(wr_groups, lemma_keys)

    lv_groups = type_groups(clusters, "LV")
    lv_variant_groups = build_lv_variant_groups(lv_groups, lemma_keys, absorbed)

    final_lemmas = [final_key(key) for _row_num, *key in lemma_entries if tuple(key) not in absorbed]
    variants_by_final_key = {final_key(key): labels for key, labels in variants.items()}
    lv_variant_groups_final = {cluster_id: [final_key(key) for key in keys]
                               for cluster_id, keys in lv_variant_groups.items()}

    say(f"tsv data rows: {len(raw_rows)}")
    say(f"distinct POS tags found: {len(pos_tags)} -> {pos_tags}")
    say(f"WR merge groups applied: {len(variants)} "
        f"({sum(len(v) for v in variants.values())} lemmas absorbed as wr variants)")
    say(f"LV variant groups found: {len(lv_variant_groups_final)} "
        f"({sum(len(v) for v in lv_variant_groups_final.values())} lemmas linked as lemma variants)")

    active, retired = load_ids(DATA / "lemma_ids.tsv")
    corrections, errors = read_corrections(corrections_directory)
    corrected = apply_corrections(final_lemmas, variants_by_final_key, lv_variant_groups_final, active, corrections)
    errors += corrected.errors
    if errors:
        sys.exit("the corrections in data/corrections/ cannot be applied:\n  " + "\n  ".join(errors))
    say(f"corrections applied: {len(corrected.applied)} from {len(correction_files(corrections_directory))} files")
    say(f"final lemma rows: {len(corrected.final_lemmas)}")

    id_moves = {}
    for canonical, variant_labels in variants.items():
        for label in variant_labels:
            id_moves[final_key((label, *canonical[1:]))] = final_key(canonical)
    id_moves.update(corrected.moves)
    id_moves.update(corrected.merges)
    return LemmaData(corrected.final_lemmas, corrected.variants, corrected.lv_groups,
                     sorted(set(pos_tags) | corrected.pos_tags), id_moves, active, retired, corrected.applied)


LILA = Namespace("http://lila-erc.eu/ontologies/lila/")
ONTOLEX = Namespace("http://www.w3.org/ns/lemon/ontolex#")
LEMMA = "https://w3id.org/ligre/data/id/lemma/"
LEMMA_BANK = URIRef(f"{LEMMA}LemmaBank")

POS_IRIS = {tag: LILA[name] for tag, name in {
    "ADJ": "adjective", "ADP": "adposition", "ADV": "adverb", "AUX": "auxiliary",
    "CCONJ": "coordinating_conjunction", "DET": "determiner", "INTJ": "interjection", "NOUN": "noun",
    "NUM": "numeral", "PART": "particle", "PRON": "pronoun", "PROPN": "proper_noun", "PUNCT": "punctuation",
    "SCONJ": "subordinating_conjunction", "SYM": "symbol", "VERB": "verb", "X": "other",
}.items()}
GENDER_IRIS = {"m": LILA.masculine, "f": LILA.feminine, "n": LILA.neuter}
# The gender codes that give each gender; '1', '2' and '*' are codes for more than one gender.
GENDER_CODES = {LILA.masculine: {"m", "1", "2", "*"}, LILA.feminine: {"f", "2", "*"},
                LILA.neuter: {"n", "1", "*"}}
GENDERED_POS = ("NOUN", "PROPN")


def lemma_iri(id_lemma):
    return URIRef(f"{LEMMA}{id_lemma}")


def genders(pos, gen):
    if pos not in GENDERED_POS:
        return []
    return [gender for gender, codes in GENDER_CODES.items() if gen in codes]


def lemma_variants(lv_groups, active):
    variants = {}
    for keys in lv_groups.values():
        ids = [active[key] for key in keys]
        for id_lemma in ids:
            variants.setdefault(id_lemma, set()).update(other for other in ids if other != id_lemma)
    return variants


def with_replacements(ids, retired):
    """The ids and, for retired ids, the lemmas that replace them, so that dcterms:isReplacedBy has a target."""
    wanted, todo = set(), list(ids)
    while todo:
        id_lemma = todo.pop()
        if id_lemma in wanted:
            continue
        wanted.add(id_lemma)
        if id_lemma in retired and retired[id_lemma][1] is not None:
            todo.append(retired[id_lemma][1])
    return wanted


def lemma_graph(variants, lv_groups, active, retired, ids=None):
    """The triples of the lemmas with the given ids (all lemmas by default).

    variants maps a lemma key to its extra written representations, lv_groups maps a cluster to the keys of the
    lemmas that are variants of each other, active maps a key (label, pos, gen) to its id and retired maps an id to
    (key, replaced_by).
    """
    key_of = {id_lemma: key for key, id_lemma in active.items()}
    variant_ids = lemma_variants(lv_groups, active)
    wanted = set(key_of) | set(retired) if ids is None else with_replacements(ids, retired)
    graph = Graph()
    for prefix, namespace in (("lila", LILA), ("ontolex", ONTOLEX), ("dcterms", DCTERMS), ("owl", OWL)):
        graph.bind(prefix, namespace)
    for id_lemma in sorted(wanted):
        lemma = lemma_iri(id_lemma)
        if id_lemma in key_of:
            key = key_of[id_lemma]
            label, pos, gen = key
            if pos not in POS_IRIS:
                raise ValueError(f"lemma {id_lemma} {label} has the part of speech {pos!r}, which has no LiLa IRI")
            graph.add((lemma, RDF.type, LILA.Lemma))
            graph.add((lemma, RDFS.label, Literal(label)))
            for form in [label, *variants.get(key, [])]:
                graph.add((lemma, ONTOLEX.writtenRep, Literal(form, lang="grc")))
            graph.add((lemma, LILA.hasPOS, POS_IRIS[pos]))
            for gender in genders(pos, gen):
                graph.add((lemma, LILA.hasGender, gender))
            graph.add((lemma, DCTERMS.isPartOf, LEMMA_BANK))
            for other in sorted(variant_ids.get(id_lemma, ())):
                graph.add((lemma, LILA.lemmaVariant, lemma_iri(other)))
        elif id_lemma in retired:
            (label, _pos, _gen), replaced_by = retired[id_lemma]
            graph.add((lemma, OWL.deprecated, Literal(True)))
            graph.add((lemma, RDFS.label, Literal(label)))
            if replaced_by is not None:
                graph.add((lemma, DCTERMS.isReplacedBy, lemma_iri(replaced_by)))
    return graph


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--assign-ids", action="store_true", help="update the ids file for the current data")
    args = parser.parse_args()

    data = build_lemma_data(verbose=True)
    if args.assign_ids:
        active, retired, changes = assign_ids(data.final_lemmas, data.active, data.retired, data.id_moves)
        for change in changes:
            print(change)
        write_ids(DATA / "lemma_ids.tsv", active, retired)
        print(f"wrote data/lemma_ids.tsv: {len(active)} active and {len(retired)} retired ids, {len(changes)} changes")
        return
    check_ids(data.final_lemmas, data.active)
    print(f"data/lemma_ids.tsv matches: {len(data.active)} active and {len(data.retired)} retired ids")


if __name__ == "__main__":
    main()
