#!/usr/bin/env python3
"""Build LiGre from data/.

    python scripts/build.py dump   data/ -> ttl/: the lemma bank in Turtle, its links to LSJ and the dataset descriptions
    python scripts/build.py site   ttl/ -> build/: what the website serves next to the interface

build/ holds:
    ligre.rete                     the whole knowledge base (lemma bank, linksets, corpora) as one file that can be
                                   queried with SPARQL in the browser (https://caviri.github.io/rete/)
    void.ttl                       the description of the knowledge base and its datasets
    lemma/<id>.ttl                 a lemma
    corpora/<corpus>/<text>.ttl    a text of a corpus, with its citation units and tokens
"""
import argparse
import gzip
import re
import shutil
import unicodedata
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

import rete_graph as rete
from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCAT, DCTERMS, FOAF, OWL, RDF, RDFS, VOID, XSD

from lemmas import LEMMA, LEMMA_BANK, LILA, ONTOLEX, build_lemma_data, check_ids, lemma_graph

ROOT = Path(__file__).resolve().parent.parent
TTL = ROOT / "ttl"
DUMP = TTL / "ligre_lemmabank.ttl"
LEMMABANK_VOID = TTL / "lemmabank_void.ttl"
LIGRE_VOID = TTL / "ligre_void.ttl"
LSJ_HEADWORDS = ROOT / "data" / "lsj_headwords.txt"
LSJ_LINKS = TTL / "linksets" / "LiGre_LSJ.ttl"
LSJ_DESCRIPTION = TTL / "linksets" / "LiGre_LSJ_description.ttl"
CORPORA = sorted((TTL / "corpora").glob("*.ttl"))
LINKSET_DESCRIPTIONS = sorted((TTL / "linksets").glob("*_description.ttl"))
LINKSETS = [path for path in sorted((TTL / "linksets").glob("*.ttl")) if path not in LINKSET_DESCRIPTIONS]
BUILD = ROOT / "build"
CACHE = ROOT / ".cache"
REPOSITORY = "https://github.com/ligre-lod/ligre_lemmabank"
LOGEION = "https://logeion.uchicago.edu/"
LSJ_LINKSET = URIRef("https://w3id.org/ligre/data/linksets/LSJ/id/linkset")
DCAT_VERSION = URIRef(f"{DCAT}version")
PREFIXES = {
    "dcat": DCAT, "dcterms": DCTERMS, "foaf": FOAF, "lila": LILA, "ontolex": ONTOLEX, "owl": OWL, "rdfs": RDFS,
    "void": VOID, "dc": "http://purl.org/dc/elements/1.1/", "powla": "http://purl.org/powla/powla.owl#",
    "lila_corpus": "http://lila-erc.eu/ontologies/lila_corpora/",
}


def new_graph():
    graph = Graph(bind_namespaces="none")
    for prefix, namespace in PREFIXES.items():
        graph.bind(prefix, Namespace(str(namespace)))
    return graph


def write_turtle(graph, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    graph.serialize(destination=str(path), format="turtle", encoding="utf-8")


def citation():
    """The version, release date and DOI in CITATION.cff, the one place where they are set."""
    text = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    return dict(re.findall(r"^(version|date-released|doi):\s*\"?([^\s\"]+)\"?\s*$", text, re.M))


# dump: data/ -> ttl/

def release_triples():
    fields = citation()
    tag = f"v{fields['version']}"
    dump = URIRef(f"https://raw.githubusercontent.com/ligre-lod/ligre_lemmabank/{tag}/ttl/ligre_lemmabank.ttl")
    issued = Literal(fields["date-released"], datatype=XSD.date)
    distribution = BNode()
    return [
        (LEMMA_BANK, DCAT_VERSION, Literal(fields["version"])),
        (LEMMA_BANK, DCTERMS.issued, issued),
        (LEMMA_BANK, DCTERMS.identifier, Literal(f"https://doi.org/{fields['doi']}")),
        (LEMMA_BANK, VOID.dataDump, dump),
        (LEMMA_BANK, DCAT.distribution, distribution),
        (distribution, RDF.type, DCAT.Distribution),
        (distribution, DCTERMS.title, Literal("All lemmas in Turtle", lang="en")),
        (distribution, DCTERMS.issued, issued),
        (distribution, DCTERMS.license, URIRef("https://creativecommons.org/licenses/by-sa/4.0/")),
        (distribution, DCAT.accessURL, URIRef(f"{REPOSITORY}/releases/tag/{tag}")),
        (distribution, DCAT.downloadURL, dump),
        (distribution, DCAT.mediaType, URIRef("https://www.iana.org/assignments/media-types/text/turtle")),
    ]


def statistics(lemmas):
    classes = Counter(lemmas.objects(None, RDF.type))
    properties = Counter(lemmas.predicates())
    counts = [(VOID.triples, len(lemmas)), (VOID.entities, len(set(lemmas.subjects()))),
              (VOID.classes, len(classes)), (VOID.properties, len(properties))]
    triples = [(LEMMA_BANK, statistic, Literal(count)) for statistic, count in counts]
    for partition_property, kind, number, counter in (
            (VOID.classPartition, VOID["class"], VOID.entities, classes),
            (VOID.propertyPartition, VOID.property, VOID.triples, properties)):
        for iri, count in sorted(counter.items()):
            partition = BNode()
            triples += [(LEMMA_BANK, partition_property, partition), (partition, kind, iri),
                        (partition, number, Literal(count))]
    return triples


def lsj_links(lemmas):
    """A link from every current lemma that is a headword of LSJ to its page in Logeion."""
    headwords = set(LSJ_HEADWORDS.read_text(encoding="utf-8").split())
    links = new_graph()
    for lemma, label in lemmas.subject_objects(RDFS.label):
        headword = unicodedata.normalize("NFC", str(label))
        if headword in headwords and (lemma, OWL.deprecated, Literal(True)) not in lemmas:
            links.add((lemma, RDFS.seeAlso, URIRef(LOGEION + headword)))
    return links


def describe_lsj_links(links):
    version = citation()["version"]
    download = URIRef(f"https://raw.githubusercontent.com/ligre-lod/ligre_lemmabank/v{version}/"
                      f"{LSJ_LINKS.relative_to(ROOT).as_posix()}")
    licence = URIRef("https://creativecommons.org/licenses/by-sa/4.0/")
    distribution = BNode()
    description = new_graph()
    for triple in [
        (LSJ_LINKSET, RDF.type, VOID.Linkset),
        (LSJ_LINKSET, RDF.type, DCAT.Dataset),
        (LSJ_LINKSET, DCTERMS.title, Literal("LiGre–LSJ links", lang="en")),
        (LSJ_LINKSET, DCTERMS.description, Literal(
            "Links from the lemmas of the LiGre Lemma Bank to the page of the same headword in Logeion, which shows "
            "its entries in the Greek-English Lexicon of Liddell, Scott and Jones (LSJ): one link for every lemma "
            "that is spelled like a headword of LSJ. A page shows all entries with that spelling, so a link does not "
            "identify one entry.", lang="en")),
        (LSJ_LINKSET, DCTERMS.creator, URIRef("https://orcid.org/0009-0004-2388-9233")),
        (LSJ_LINKSET, DCTERMS.publisher, URIRef("https://ror.org/00cv9y106")),
        (LSJ_LINKSET, DCTERMS.language, URIRef("http://lexvo.org/id/iso639-3/grc")),
        (LSJ_LINKSET, DCTERMS.license, licence),
        (LSJ_LINKSET, DCTERMS.source, URIRef("https://github.com/helmadik/LSJLogeion")),
        (LSJ_LINKSET, DCTERMS.isPartOf, URIRef("https://w3id.org/ligre/data/id/KnowledgeBase")),
        (LSJ_LINKSET, DCAT_VERSION, Literal(version)),
        (LSJ_LINKSET, DCAT.landingPage, URIRef(REPOSITORY)),
        (LSJ_LINKSET, VOID.subjectsTarget, LEMMA_BANK),
        (LSJ_LINKSET, VOID.objectsTarget, URIRef(LOGEION)),
        (LSJ_LINKSET, VOID.linkPredicate, RDFS.seeAlso),
        (LSJ_LINKSET, VOID.triples, Literal(len(links))),
        (LSJ_LINKSET, VOID.distinctSubjects, Literal(len(set(links.subjects())))),
        (LSJ_LINKSET, VOID.distinctObjects, Literal(len(set(links.objects())))),
        (LSJ_LINKSET, VOID.dataDump, download),
        (LSJ_LINKSET, DCAT.distribution, distribution),
        (distribution, RDF.type, DCAT.Distribution),
        (distribution, DCTERMS.title, Literal("Links in Turtle", lang="en")),
        (distribution, DCTERMS.license, licence),
        (distribution, DCAT.downloadURL, download),
        (distribution, DCAT.mediaType, URIRef("https://www.iana.org/assignments/media-types/text/turtle")),
    ]:
        description.add(triple)
    return description


def build_dump():
    data = build_lemma_data()
    check_ids(data.final_lemmas, data.active)
    lemmas = lemma_graph(data.variants, data.lv_groups, data.active, data.retired)

    description = new_graph().parse(TTL / "lemmabank_description.ttl")
    for triple in [*release_triples(), *statistics(lemmas)]:
        description.add(triple)
    dump = new_graph()
    dump += lemmas
    dump += description
    links = lsj_links(lemmas)
    links_description = describe_lsj_links(links)
    knowledge_base = new_graph()
    knowledge_base += description
    knowledge_base += links_description
    for path in [TTL / "knowledge_base_description.ttl", *CORPORA, *LINKSET_DESCRIPTIONS]:
        if path != LSJ_DESCRIPTION:
            knowledge_base.parse(path)

    for graph, path in ((dump, DUMP), (links, LSJ_LINKS), (links_description, LSJ_DESCRIPTION),
                        (description, LEMMABANK_VOID), (knowledge_base, LIGRE_VOID)):
        write_turtle(graph, path)
        print(f"wrote {path.relative_to(ROOT)}: {len(graph)} triples")


# site: ttl/ -> build/

def corpus_dumps():
    """The IRI and the Turtle of each corpus release described in ttl/corpora/, downloaded once into .cache/."""
    for path in CORPORA:
        description = Graph().parse(path)
        corpus = description.value(predicate=RDF.type, object=URIRef("http://purl.org/powla/powla.owl#Corpus"))
        urls = [str(url) for url in description.objects(None, DCAT.downloadURL)
                if re.search(r"\.ttl(\.gz)?$", str(url))]
        if corpus is None or len(urls) != 1:
            raise SystemExit(f"{path.name}: expected one powla:Corpus and one Turtle download URL, found {urls}")
        cached = CACHE / "-".join(urls[0].split("/")[-4:])  # e.g. papygreek-v0.5.0-ttl-complete_papygreek.ttl.gz
        if not cached.exists():
            print(f"downloading {urls[0]}...")
            cached.parent.mkdir(parents=True, exist_ok=True)
            with urllib.request.urlopen(urls[0], timeout=600) as response:
                cached.write_bytes(response.read())
        content = cached.read_bytes()
        yield corpus, (gzip.decompress(content) if cached.suffix == ".gz" else content).decode("utf-8")


def write_parts(graph, directory, part_of):
    """Write the statements of the graph to one Turtle file per part; part_of gives the part of an IRI, or None."""
    parts = defaultdict(list)
    for subject, predicate, value in graph:
        part = part_of(str(subject)) if isinstance(subject, URIRef) else None
        if part is not None:
            parts[part].append((subject, predicate, value))
    for part, statements in parts.items():
        part_graph = new_graph()
        for statement in statements:
            part_graph.add(statement)
        write_turtle(part_graph, directory / f"{part}.ttl")
    return len(parts)


def lemma_id(iri):
    number = iri.removeprefix(LEMMA)
    return number if number.isdigit() else None


def build_site():
    shutil.rmtree(BUILD, ignore_errors=True)
    BUILD.mkdir()
    shutil.copy(LIGRE_VOID, BUILD / "void.ttl")
    print(f"wrote {write_parts(Graph().parse(DUMP).parse(LSJ_LINKS), BUILD / 'lemma', lemma_id)} files with a lemma")

    builder = rete.Builder()
    for path in [DUMP, LIGRE_VOID, *LINKSETS]:
        builder.add_file(path, "ttl")
    for corpus, turtle in corpus_dumps():
        builder.add(turtle, "ttl")
        prefix = f"{corpus}/"
        name = re.search(r"/data/corpora/([^/]+)/", corpus).group(1)
        files = write_parts(Graph().parse(data=turtle, format="turtle"), BUILD / "corpora" / name,
                            lambda iri: iri.removeprefix(prefix).split("/")[0] if iri.startswith(prefix) else None)
        print(f"wrote {files} files with a text of {name}")

    fields = citation()
    builder.card(title="LiGre Knowledge Base", version=fields["version"], license="CC-BY-SA-4.0", doi=fields["doi"],
                 description="The LiGre Lemma Bank for Ancient Greek, with the corpora and linksets linked to its "
                             "lemmas. Lemma bank, corpora and LSJ links: CC BY-SA 4.0; IGVLL-LiGre linkset: "
                             "CC BY-NC-SA 4.0; Wikidata-LiGre linkset: CC0 1.0.",
                 canonical_url="https://w3id.org/ligre/data/id/KnowledgeBase", source=REPOSITORY)
    for path in sorted((ROOT / "queries").glob("*.rq")):
        builder.example(path.read_text(encoding="utf-8"), id=path.stem,
                        title=path.stem.split("_", 1)[1].replace("_", " ").capitalize())
    builder.export(BUILD / "ligre.rete")
    print(f"wrote build/ligre.rete: {rete.open(str(BUILD / 'ligre.rete')).info()['quads']} triples, "
          f"version {fields['version']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("what", choices=("dump", "site"))
    {"dump": build_dump, "site": build_site}[parser.parse_args().what]()
