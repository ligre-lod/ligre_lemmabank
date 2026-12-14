#!/usr/bin/env python3
import argparse
import csv
import sys
from dataclasses import dataclass
from pathlib import Path

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCTERMS, OWL, RDF, RDFS

from corrections import (CORRECTIONS_DIRECTORY, GENDERED_POS_TAGS, GENDERS, apply_corrections, correction_files,
                         gender_code, read_corrections)

DATA = Path(__file__).resolve().parent.parent / "data"
SOURCE_LEMMAS = DATA / "ligre_lemmas.tsv"
SPELLING_CLUSTERS = DATA / "ligre_wr_lv.csv"
LEMMA_IDS = DATA / "lemma_ids.tsv"
LEMMA_IDS_HEADER = ["id_lemma", "lemma", "pos", "gen", "status", "replaced_by"]
WRITTEN_FORM_TYPE = "WR"
LEMMA_VARIANT_TYPE = "LV"

LILA = Namespace("http://lila-erc.eu/ontologies/lila/")
ONTOLEX = Namespace("http://www.w3.org/ns/lemon/ontolex#")
LEMMA = "https://w3id.org/ligre/data/id/lemma/"
LEMMA_BANK = URIRef(f"{LEMMA}LemmaBank")
POS_IRIS = {
    "ADJ": LILA.adjective, "ADP": LILA.adposition, "ADV": LILA.adverb, "AUX": LILA.auxiliary,
    "CCONJ": LILA.coordinating_conjunction, "DET": LILA.determiner, "INTJ": LILA.interjection, "NOUN": LILA.noun,
    "NUM": LILA.numeral, "PART": LILA.particle, "PRON": LILA.pronoun, "PROPN": LILA.proper_noun,
    "PUNCT": LILA.punctuation, "SCONJ": LILA.subordinating_conjunction, "SYM": LILA.symbol, "VERB": LILA.verb,
    "X": LILA.other,
}
GENDER_IRIS = {"m": LILA.masculine, "f": LILA.feminine, "n": LILA.neuter}


@dataclass
class LemmaData:
    lemma_keys: list
    extra_written_forms: dict
    variant_groups: dict
    replacements: dict
    id_by_key: dict
    retired: dict
    applied_corrections: list


def warn(message):
    print(f"WARNING: {message}", file=sys.stderr)


def read_source_lemmas():
    with SOURCE_LEMMAS.open(newline="", encoding="utf-8") as stream:
        reader = csv.reader(stream, delimiter="\t")
        header = next(reader)
        assert header == ["lemma", "pos", "gender"], f"unexpected header: {header}"
        return [(line, tuple(row)) for line, row in enumerate(reader, start=2)]


def check_noun_genders(source_lemmas):
    allowed_genders = {"NOUN": GENDERS, "PROPN": ("", *GENDERS)}
    wrong = [(line, label, gender) for line, (label, pos, gender) in source_lemmas
             if pos in allowed_genders and gender not in allowed_genders[pos]]
    assert not wrong, f"nouns without gender f, m or n, or proper nouns with another gender: {wrong}"


def split_duplicates(source_lemmas):
    first_line_by_lemma, duplicates = {}, []
    for line, lemma in source_lemmas:
        if lemma in first_line_by_lemma:
            duplicates.append((line, lemma, first_line_by_lemma[lemma]))
        else:
            first_line_by_lemma[lemma] = line
    return list(first_line_by_lemma), duplicates


def print_duplicates(duplicates):
    if duplicates:
        print("duplicate rows skipped (line, lemma, pos, gender, line of the kept row):")
        for line, (label, pos, gender), kept_line in duplicates:
            print(f"  {line}\t{label}\t{pos}\t{gender}\t{kept_line}")
    print(f"exact duplicates skipped: {len(duplicates)}")


def read_spelling_clusters():
    with SPELLING_CLUSTERS.open(newline="", encoding="utf-8") as stream:
        reader = csv.reader(stream)
        header = next(reader)
        assert header[1:] == ["lemma", "pos", "gender", "word_cluster", "TYPE"], f"unexpected csv header: {header}"
        clusters = {WRITTEN_FORM_TYPE: {}, LEMMA_VARIANT_TYPE: {}}
        for row_id, label, pos, gender, cluster, cluster_type in reader:
            if cluster_type in clusters:
                clusters[cluster_type].setdefault(cluster, []).append((int(row_id), (label, pos, gender)))
    return {cluster_type: {cluster: [lemma for _row_id, lemma in sorted(members, key=lambda member: member[0])]
                           for cluster, members in clusters_of_type.items() if len(members) >= 2}
            for cluster_type, clusters_of_type in clusters.items()}


def merge_written_forms(clusters, source_lemmas):
    extra_written_forms, absorbed = {}, set()
    for lemmas in clusters.values():
        missing = [lemma for lemma in lemmas if lemma not in source_lemmas]
        kept, *others = lemmas
        if missing:
            warn(f"WR group references rows not in ligre_lemmas.tsv, skipping group: {missing}")
        elif any(lemma[1:] != kept[1:] for lemma in others):
            warn(f"WR group has inconsistent pos/gender, skipping: {lemmas}")
        elif absorbed.intersection(lemmas):
            warn(f"WR group overlaps with another merge, skipping: {lemmas}")
        else:
            extra_written_forms[kept] = [label for label, _pos, _gender in others]
            absorbed.update(others)
    return extra_written_forms, absorbed


def select_variant_groups(clusters, source_lemmas, absorbed):
    variant_groups = {}
    for cluster, lemmas in clusters.items():
        missing = [lemma for lemma in lemmas if lemma not in source_lemmas]
        if missing:
            warn(f"LV group {cluster} references rows not in ligre_lemmas.tsv, skipping group: {missing}")
        elif absorbed.intersection(lemmas):
            warn(f"LV group {cluster} overlaps with a WR merge, skipping group: {lemmas}")
        else:
            variant_groups[cluster] = lemmas
    return variant_groups


def key_of_source_lemma(source_lemma):
    label, pos, gender = source_lemma
    return label, pos, gender_code(pos, gender)


def read_lemma_ids():
    id_by_key, retired, seen = {}, {}, set()
    if not LEMMA_IDS.exists():
        return id_by_key, retired
    with LEMMA_IDS.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        assert reader.fieldnames == LEMMA_IDS_HEADER, f"unexpected header in {LEMMA_IDS}: {reader.fieldnames}"
        for row in reader:
            lemma_id = int(row["id_lemma"])
            key = (row["lemma"], row["pos"], row["gen"] or None)
            assert lemma_id not in seen, f"duplicate id {lemma_id}"
            seen.add(lemma_id)
            if row["status"] == "active":
                assert key not in id_by_key, f"two active ids for {key}"
                id_by_key[key] = lemma_id
            elif row["status"] == "retired":
                retired[lemma_id] = (key, int(row["replaced_by"]) if row["replaced_by"] else None)
            else:
                raise AssertionError(f"unknown status {row['status']!r} for id {lemma_id}")
    return id_by_key, retired


def write_lemma_ids(id_by_key, retired):
    rows = [(lemma_id, key, "active", None) for key, lemma_id in id_by_key.items()]
    rows += [(lemma_id, key, "retired", replaced_by) for lemma_id, (key, replaced_by) in retired.items()]
    with LEMMA_IDS.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(LEMMA_IDS_HEADER)
        for lemma_id, (label, pos, gender), status, replaced_by in sorted(rows):
            writer.writerow([lemma_id, label, pos, gender or "", status, "" if replaced_by is None else replaced_by])


def assign_ids(data):
    id_by_key, retired = dict(data.id_by_key), dict(data.retired)
    current = set(data.lemma_keys)
    changes = []

    for old, new in data.replacements.items():
        if old in id_by_key and old not in current and new in current and new not in id_by_key:
            id_by_key[new] = id_by_key.pop(old)
            changes.append(f"kept id {id_by_key[new]}: {old} -> {new}")

    retired_id_by_key = {key: lemma_id for lemma_id, (key, _replaced_by) in retired.items()}
    for key in data.lemma_keys:
        if key not in id_by_key and key in retired_id_by_key:
            lemma_id = retired_id_by_key[key]
            del retired[lemma_id]
            id_by_key[key] = lemma_id
            changes.append(f"restored id {lemma_id}: {key}")

    next_id = max([*id_by_key.values(), *retired, 0]) + 1
    for key in data.lemma_keys:
        if key not in id_by_key:
            id_by_key[key] = next_id
            changes.append(f"new id {next_id}: {key}")
            next_id += 1

    for key in [key for key in id_by_key if key not in current]:
        lemma_id = id_by_key.pop(key)
        replaced_by = id_by_key.get(data.replacements.get(key))
        retired[lemma_id] = (key, replaced_by)
        changes.append(f"retired id {lemma_id}: {key}" + (f", replaced by {replaced_by}" if replaced_by else ""))

    active_ids = set(id_by_key.values())
    for lemma_id, (key, replaced_by) in retired.items():
        if replaced_by in retired:
            final = replaced_by
            while final in retired and retired[final][1] is not None:
                final = retired[final][1]
            retired[lemma_id] = (key, final if final in active_ids else None)
    return id_by_key, retired, changes


def check_ids(data):
    current = set(data.lemma_keys)
    missing = [key for key in data.lemma_keys if key not in data.id_by_key]
    stale = [key for key in data.id_by_key if key not in current]
    if missing or stale:
        sys.exit(
            "the lemmas do not match data/lemma_ids.tsv: "
            f"{len(missing)} lemmas without an id (e.g. {missing[:3]}), "
            f"{len(stale)} active ids without a lemma (e.g. {stale[:3]}). "
            "Run `python scripts/lemmas.py --assign-ids` and commit data/lemma_ids.tsv."
        )


def build_lemma_data(corrections_directory=CORRECTIONS_DIRECTORY, verbose=False):
    source_rows = read_source_lemmas()
    check_noun_genders(source_rows)
    source_lemmas, duplicates = split_duplicates(source_rows)
    known_lemmas = set(source_lemmas)
    clusters = read_spelling_clusters()
    written_forms, absorbed = merge_written_forms(clusters[WRITTEN_FORM_TYPE], known_lemmas)
    variant_groups = select_variant_groups(clusters[LEMMA_VARIANT_TYPE], known_lemmas, absorbed)

    id_by_key, retired = read_lemma_ids()
    corrections, errors = read_corrections(corrections_directory)
    corrected = apply_corrections(
        [key_of_source_lemma(lemma) for lemma in source_lemmas if lemma not in absorbed],
        {key_of_source_lemma(lemma): forms for lemma, forms in written_forms.items()},
        {group: [key_of_source_lemma(lemma) for lemma in lemmas] for group, lemmas in variant_groups.items()},
        id_by_key, corrections)
    errors += corrected.errors
    if errors:
        sys.exit("the corrections in data/corrections/ cannot be applied:\n  " + "\n  ".join(errors))

    if verbose:
        print_duplicates(duplicates)
        print(f"source rows: {len(source_rows)}")
        print(f"WR groups merged: {len(written_forms)} ({len(absorbed)} lemmas became written forms)")
        print(f"LV groups: {len(variant_groups)} ({sum(map(len, variant_groups.values()))} lemmas linked as variants)")
        print(f"corrections applied: {len(corrected.applied)} from "
              f"{len(correction_files(corrections_directory))} files")
        print(f"lemmas: {len(corrected.lemma_keys)}")

    merged_spellings = {key_of_source_lemma((label, *kept[1:])): key_of_source_lemma(kept)
                        for kept, labels in written_forms.items() for label in labels}
    return LemmaData(corrected.lemma_keys, corrected.extra_written_forms, corrected.variant_groups,
                     {**merged_spellings, **corrected.renamed, **corrected.merged}, id_by_key, retired,
                     corrected.applied)


def lemma_iri(lemma_id):
    return URIRef(f"{LEMMA}{lemma_id}")


def variant_ids_by_id(variant_groups, id_by_key):
    variant_ids = {}
    for keys in variant_groups.values():
        ids = {id_by_key[key] for key in keys}
        for lemma_id in ids:
            variant_ids.setdefault(lemma_id, set()).update(ids - {lemma_id})
    return variant_ids


def with_replacements(lemma_ids, retired):
    found, waiting = set(), list(lemma_ids)
    while waiting:
        lemma_id = waiting.pop()
        if lemma_id in found:
            continue
        found.add(lemma_id)
        if lemma_id in retired and retired[lemma_id][1] is not None:
            waiting.append(retired[lemma_id][1])
    return found


def add_current_lemma(graph, lemma_id, key, extra_written_forms, variant_ids):
    label, pos, gender = key
    if pos not in POS_IRIS:
        raise ValueError(f"lemma {lemma_id} {label} has the part of speech {pos!r}, which has no LiLa IRI")
    lemma = lemma_iri(lemma_id)
    graph.add((lemma, RDF.type, LILA.Lemma))
    graph.add((lemma, RDFS.label, Literal(label)))
    for written_form in [label, *extra_written_forms]:
        graph.add((lemma, ONTOLEX.writtenRep, Literal(written_form, lang="grc")))
    graph.add((lemma, LILA.hasPOS, POS_IRIS[pos]))
    if pos in GENDERED_POS_TAGS and gender:
        graph.add((lemma, LILA.hasGender, GENDER_IRIS[gender]))
    graph.add((lemma, DCTERMS.isPartOf, LEMMA_BANK))
    for variant_id in variant_ids:
        graph.add((lemma, LILA.lemmaVariant, lemma_iri(variant_id)))


def add_retired_lemma(graph, lemma_id, label, replaced_by):
    lemma = lemma_iri(lemma_id)
    graph.add((lemma, OWL.deprecated, Literal(True)))
    graph.add((lemma, RDFS.label, Literal(label)))
    if replaced_by is not None:
        graph.add((lemma, DCTERMS.isReplacedBy, lemma_iri(replaced_by)))


def lemma_graph(data, lemma_ids=None):
    graph = Graph()
    for prefix, namespace in (("lila", LILA), ("ontolex", ONTOLEX), ("dcterms", DCTERMS), ("owl", OWL)):
        graph.bind(prefix, namespace)
    key_by_id = {lemma_id: key for key, lemma_id in data.id_by_key.items()}
    variant_ids = variant_ids_by_id(data.variant_groups, data.id_by_key)
    if lemma_ids is None:
        lemma_ids = {*key_by_id, *data.retired}
    for lemma_id in with_replacements(lemma_ids, data.retired):
        if lemma_id in key_by_id:
            key = key_by_id[lemma_id]
            add_current_lemma(graph, lemma_id, key, data.extra_written_forms.get(key, ()),
                              variant_ids.get(lemma_id, ()))
        elif lemma_id in data.retired:
            (label, _pos, _gender), replaced_by = data.retired[lemma_id]
            add_retired_lemma(graph, lemma_id, label, replaced_by)
    return graph


def main():
    parser = argparse.ArgumentParser(description="Check that data/lemma_ids.tsv matches the lemmas in data/.")
    parser.add_argument("--assign-ids", action="store_true",
                        help="update data/lemma_ids.tsv after a change in data/ instead")
    arguments = parser.parse_args()

    data = build_lemma_data(verbose=True)
    if arguments.assign_ids:
        id_by_key, retired, changes = assign_ids(data)
        for change in changes:
            print(change)
        write_lemma_ids(id_by_key, retired)
        print(f"wrote data/lemma_ids.tsv: {len(id_by_key)} active and {len(retired)} retired ids, "
              f"{len(changes)} changes")
        return
    check_ids(data)
    print(f"data/lemma_ids.tsv matches: {len(data.id_by_key)} active and {len(data.retired)} retired ids")


if __name__ == "__main__":
    main()
