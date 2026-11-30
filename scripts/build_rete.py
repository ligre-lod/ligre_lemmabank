#!/usr/bin/env python3
"""Build the LiGre Knowledge Base as one .rete file: the lemmas built from data/, the dataset descriptions
(ttl/ligre_void.ttl), the linksets in ttl/linksets/ and the corpus releases described in ttl/corpora/.

The file holds the triples the SPARQL endpoint served, and can be queried with SPARQL from any static host that
supports HTTP range requests (https://caviri.github.io/rete/).
"""
import argparse
import re
import sys
from pathlib import Path

import rete_graph as rete

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "loader"))
import load_lemmas
from corpora import Refused, corpora_graphs
from lemma_rdf import lemma_graph

VOID = ROOT / "ttl" / "ligre_void.ttl"
LINKSETS = ROOT / "ttl" / "linksets"
QUERIES = ROOT / "queries"
CITATION = ROOT / "CITATION.cff"


def citation_field(name):
    match = re.search(rf"^{name}:\s*\"?([^\s\"]+)\"?\s*$", CITATION.read_text(), re.M)
    return match and match.group(1)


def linkset_files():
    return [path for path in sorted(LINKSETS.glob("*.ttl")) if not path.name.endswith("_description.ttl")]


def example_title(path):
    return path.stem.split("_", 1)[1].replace("_", " ").capitalize()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", type=Path, default=ROOT / "rete" / "ligre.rete")
    parser.add_argument("--cache", type=Path, default=ROOT / "rete" / "cache",
                        help="where downloaded corpus dumps are kept, so that they are downloaded once")
    parser.add_argument("--input", action="append", default=[], metavar="CORPUS=PATH",
                        help="a local copy of a corpus dump instead of downloading it")
    args = parser.parse_args()

    data = load_lemmas.build_lemma_data(ROOT / "data" / "ligre_lemmas.tsv", ROOT / "data" / "ligre_wr_lv.csv",
                                        ROOT / "data" / "lemma_ids.tsv", ROOT / "data" / "corrections",
                                        verbose=False)
    load_lemmas.check_ids(data.final_lemmas, data.active)
    lemmas = lemma_graph(data.variants, data.lv_groups, data.active, data.retired)
    print(f"lemma bank: {len(lemmas)} triples for {len(data.active)} lemmas and {len(data.retired)} retired lemmas")
    try:
        corpora = corpora_graphs(set(data.active.values()), set(data.retired),
                                 dict(item.split("=", 1) for item in args.input), args.cache)
    except Refused as refusal:
        sys.exit(f"error: {refusal}")

    version, doi = citation_field("version"), citation_field("doi")
    builder = rete.Builder().add(lemmas.serialize(format="nt", encoding="utf-8").decode("utf-8"), "nt")
    builder.add_file(VOID, "ttl")
    print(f"added {VOID.relative_to(ROOT)}")
    for path in linkset_files():
        builder.add_file(path, "ttl")
        print(f"added {path.relative_to(ROOT)}")
    for _corpus, triples in corpora:
        builder.add(triples.serialize(format="nt", encoding="utf-8").decode("utf-8"), "nt")
    builder.card(
        title="LiGre Knowledge Base",
        description="The LiGre Lemma Bank for Ancient Greek, with the corpora and linksets linked to its lemmas. "
                    "Lemma bank and corpora: CC BY-SA 4.0; IGVLL-LiGre linkset: CC BY-NC-SA 4.0.",
        license="CC-BY-SA-4.0",
        version=version,
        canonical_url="https://w3id.org/ligre/data/id/KnowledgeBase",
        source="https://github.com/ligre-lod/ligre_lemmabank",
        **({"doi": doi} if doi else {}),
    )
    for path in sorted(QUERIES.glob("*.rq")):
        builder.example(path.read_text(encoding="utf-8"), title=example_title(path), id=path.stem)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    builder.export(args.output)
    graph = rete.open(str(args.output))
    print(f"wrote {args.output} ({args.output.stat().st_size / 1e6:.1f} MB): {graph.info()['quads']} triples, "
          f"version {version}")


if __name__ == "__main__":
    main()
