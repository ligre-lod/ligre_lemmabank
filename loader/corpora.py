#!/usr/bin/env python3
"""The corpora of the knowledge base: the releases described in ttl/corpora/, read from their dumps.

Of a dump, the knowledge base serves the triples about the resources under the corpus IRI (documents, citation
structures, citation units and tokens). The corpus itself and its description come from ttl/ligre_void.ttl.
"""
import argparse
import gzip
import hashlib
import re
import sys
import urllib.request
from pathlib import Path

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCAT, RDF, XSD

POWLA = Namespace("http://purl.org/powla/powla.owl#")
LILA = Namespace("http://lila-erc.eu/ontologies/lila/")
DCAT_VERSION = URIRef(str(DCAT) + "version")
BASE = "https://w3id.org/ligre/"
LEMMA = BASE + "data/id/lemma/"
REPO_ROOT = Path(__file__).resolve().parent.parent
DESCRIPTIONS = REPO_ROOT / "ttl" / "corpora"


class Refused(Exception):
    pass


def normalized(term):
    if isinstance(term, Literal) and term.datatype == XSD.string:
        return Literal(str(term))
    return term


def described_corpora(directory=DESCRIPTIONS):
    corpora = []
    for description_path in sorted(Path(directory).glob("*.ttl")):
        description = Graph().parse(description_path, format="turtle")
        for corpus in description.subjects(RDF.type, POWLA.Corpus):
            urls = sorted({str(u) for d in description.objects(corpus, DCAT.distribution)
                           for u in description.objects(d, DCAT.downloadURL)})
            release = description.value(corpus, DCAT_VERSION)
            if len(urls) != 1 or release is None:
                raise Refused(f"{description_path.name}: {corpus} needs one dcat:downloadURL and a dcat:version")
            match = re.search(r"data/corpora/([^/]+)/", str(corpus))
            corpus_id = match.group(1) if match else description_path.stem
            corpora.append({"id": corpus_id, "iri": corpus, "url": urls[0], "release": str(release)})
    return corpora


def read_dump(corpus, local_path=None, cache_directory=None):
    """The dump of a corpus release: a local copy, a cached download, or downloaded (and cached)."""
    cached = None
    if cache_directory is not None:
        cached = Path(cache_directory) / f"{corpus['id']}-{corpus['release']}-{Path(corpus['url']).name}"
    if local_path is not None:
        data = Path(local_path).read_bytes()
    elif cached is not None and cached.exists():
        data = cached.read_bytes()
        print(f"{corpus['id']} {corpus['release']}: using the download in {cached}", flush=True)
    else:
        print(f"{corpus['id']} {corpus['release']}: downloading {corpus['url']}...", flush=True)
        with urllib.request.urlopen(corpus["url"], timeout=600) as response:
            data = response.read()
        if cached is not None:
            cached.parent.mkdir(parents=True, exist_ok=True)
            cached.write_bytes(data)
    text = gzip.decompress(data).decode("utf-8") if data[:2] == b"\x1f\x8b" else data.decode("utf-8")
    corpus["sha256"] = hashlib.sha256(data).hexdigest()
    graph = Graph().parse(data=text, format="turtle")
    print(f"{corpus['id']}: parsed {len(graph)} triples", flush=True)
    return graph


def corpus_graph(graph, corpus):
    """The triples of the dump about the resources under the corpus IRI."""
    prefix = str(corpus["iri"]) + "/"
    triples = Graph()
    for s, p, o in graph:
        if isinstance(s, URIRef) and str(s).startswith(prefix):
            triples.add((s, p, normalized(o)))
    if not len(triples):
        raise Refused(f"{corpus['id']}: the dump has no resources under {prefix}")
    return triples


def check_lemma_links(triples, corpus, lemma_ids, retired_ids):
    """Refuse tokens linked to lemmas that are not in the lemma bank; warn about tokens linked to retired lemmas."""
    unknown, retired = {}, {}
    for _token, lemma in triples.subject_objects(LILA.hasLemma):
        number = str(lemma)[len(LEMMA):] if str(lemma).startswith(LEMMA) else ""
        if not number.isdigit():
            raise Refused(f"{corpus['id']}: {lemma} is not a LiGre lemma")
        id_lemma = int(number)
        if id_lemma in retired_ids:
            retired[id_lemma] = retired.get(id_lemma, 0) + 1
        elif id_lemma not in lemma_ids:
            unknown[id_lemma] = unknown.get(id_lemma, 0) + 1
    if unknown:
        raise Refused(f"{corpus['id']}: {len(unknown)} linked lemmas are not in the lemma bank, "
                      f"e.g. {sorted(unknown)[:5]}")
    if retired:
        print(f"warning: {corpus['id']} links {sum(retired.values())} tokens to retired lemmas "
              f"{sorted(retired)[:5]}; they resolve as deprecated until the corpus links to the lemmas that replace "
              f"them", flush=True)


def corpora_graphs(lemma_ids, retired_ids, inputs=None, cache_directory=None):
    corpora = described_corpora()
    if not corpora:
        raise Refused(f"no corpus is described in {DESCRIPTIONS}")
    graphs = []
    for corpus in corpora:
        triples = corpus_graph(read_dump(corpus, (inputs or {}).get(corpus["id"]), cache_directory), corpus)
        check_lemma_links(triples, corpus, lemma_ids, retired_ids)
        print(f"{corpus['id']} {corpus['release']}: {len(triples)} triples", flush=True)
        graphs.append((corpus, triples))
    return graphs


def main():
    sys.path.insert(0, str(REPO_ROOT / "loader"))
    import load_lemmas

    parser = argparse.ArgumentParser(description="Check the corpus releases described in ttl/corpora/.")
    parser.add_argument("--input", action="append", default=[], metavar="CORPUS=PATH",
                        help="a local copy of a corpus dump instead of downloading it")
    args = parser.parse_args()
    data = load_lemmas.build_lemma_data(REPO_ROOT / "data" / "ligre_lemmas.tsv", REPO_ROOT / "data" / "ligre_wr_lv.csv",
                                        REPO_ROOT / "data" / "lemma_ids.tsv", REPO_ROOT / "data" / "corrections",
                                        verbose=False)
    try:
        corpora_graphs(set(data.active.values()), set(data.retired), dict(i.split("=", 1) for i in args.input))
    except Refused as refusal:
        sys.exit(f"error: {refusal}")


if __name__ == "__main__":
    main()
