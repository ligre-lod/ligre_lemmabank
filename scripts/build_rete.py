#!/usr/bin/env python3
"""Pack the released Turtle files of the LiGre Knowledge Base into one .rete file: the lemma bank dump, the
dataset descriptions, the linksets and the corpus dumps described in ttl/corpora/ (downloaded once, into rete/cache/).

The file holds the same data as the SPARQL endpoint and can be queried with SPARQL from any static host that
supports HTTP range requests (https://caviri.github.io/rete/).
"""
import argparse
import gzip
import re
import urllib.request
from pathlib import Path

import rete_graph as rete
from rdflib import Graph
from rdflib.namespace import DCAT

ROOT = Path(__file__).resolve().parent.parent
TURTLE = [ROOT / "ttl" / "ligre_lemmabank.ttl", ROOT / "ttl" / "ligre_void.ttl",
          *(p for p in sorted((ROOT / "ttl" / "linksets").glob("*.ttl")) if not p.name.endswith("_description.ttl"))]


def corpus_dumps(cache):
    """The Turtle dump of every corpus release in ttl/corpora/, downloaded once into the cache."""
    for description in sorted((ROOT / "ttl" / "corpora").glob("*.ttl")):
        urls = [str(u) for u in Graph().parse(description).objects(None, DCAT.downloadURL)
                if re.search(r"\.ttl(\.gz)?$", str(u))]
        if len(urls) != 1:
            raise SystemExit(f"{description.name}: expected one Turtle download URL, found {urls}")
        path = cache / "-".join(urls[0].split("/")[-4:])  # e.g. papygreek-v0.5.0-ttl-complete_papygreek.ttl.gz
        if not path.exists():
            print(f"downloading {urls[0]}...")
            cache.mkdir(parents=True, exist_ok=True)
            with urllib.request.urlopen(urls[0], timeout=600) as response:
                path.write_bytes(response.read())
        yield path


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", type=Path, default=ROOT / "rete" / "ligre.rete")
    args = parser.parse_args()

    builder = rete.Builder()
    for path in TURTLE:
        builder.add_file(path, "ttl")
        print(f"added {path.relative_to(ROOT)}")
    for path in corpus_dumps(ROOT / "rete" / "cache"):
        data = path.read_bytes()
        builder.add((gzip.decompress(data) if data[:2] == b"\x1f\x8b" else data).decode("utf-8"), "ttl")
        print(f"added {path.relative_to(ROOT)}")

    citation = (ROOT / "CITATION.cff").read_text()
    version, doi = (re.search(rf"^{field}: \"?([^\s\"]+)\"?$", citation, re.M) for field in ("version", "doi"))
    version = version.group(1)
    builder.card(title="LiGre Knowledge Base", version=version, license="CC-BY-SA-4.0",
                 description="The LiGre Lemma Bank for Ancient Greek, with the corpora and linksets linked to its "
                             "lemmas. Lemma bank and corpora: CC BY-SA 4.0; IGVLL-LiGre linkset: CC BY-NC-SA 4.0.",
                 canonical_url="https://w3id.org/ligre/data/id/KnowledgeBase",
                 source="https://github.com/ligre-lod/ligre_lemmabank", **({"doi": doi.group(1)} if doi else {}))
    for path in sorted((ROOT / "queries").glob("*.rq")):
        builder.example(path.read_text(encoding="utf-8"), id=path.stem,
                        title=path.stem.split("_", 1)[1].replace("_", " ").capitalize())

    args.output.parent.mkdir(parents=True, exist_ok=True)
    builder.export(args.output)
    print(f"wrote {args.output} ({args.output.stat().st_size / 1e6:.1f} MB): "
          f"{rete.open(str(args.output)).info()['quads']} triples, version {version}")


if __name__ == "__main__":
    main()
