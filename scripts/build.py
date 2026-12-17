#!/usr/bin/env python3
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

from lemmas import DATA, LEMMA, LEMMA_BANK, LILA, ONTOLEX, build_lemma_data, check_ids, lemma_graph

ROOT = Path(__file__).resolve().parent.parent
TTL = ROOT / "ttl"
DUMP = TTL / "ligre_lemmabank.ttl"
LEMMABANK_VOID = TTL / "lemmabank_void.ttl"
LIGRE_VOID = TTL / "ligre_void.ttl"
LSJ_HEADWORDS = DATA / "lsj_headwords.txt"
LSJ_LINKS = TTL / "linksets" / "LiGre_LSJ.ttl"
LSJ_DESCRIPTION = TTL / "linksets" / "LiGre_LSJ_description.ttl"
CORPUS_DESCRIPTIONS = sorted((TTL / "corpora").glob("*.ttl"))
LINKSET_DESCRIPTIONS = sorted((TTL / "linksets").glob("*_description.ttl"))
LINKSETS = [path for path in sorted((TTL / "linksets").glob("*.ttl")) if path not in LINKSET_DESCRIPTIONS]
BUILD = ROOT / "build"
RETE_FILE = BUILD / "ligre.rete"
CACHE = ROOT / ".cache"
REPOSITORY = "https://github.com/ligre-lod/ligre_lemmabank"
RAW_FILES = "https://raw.githubusercontent.com/ligre-lod/ligre_lemmabank"
KNOWLEDGE_BASE = URIRef("https://w3id.org/ligre/data/id/KnowledgeBase")
CC_BY_SA = URIRef("https://creativecommons.org/licenses/by-sa/4.0/")
TURTLE_MEDIA_TYPE = URIRef("https://www.iana.org/assignments/media-types/text/turtle")
POWLA = Namespace("http://purl.org/powla/powla.owl#")
LOGEION = "https://logeion.uchicago.edu/"
LSJ_LINKSET = URIRef("https://w3id.org/ligre/data/linksets/LSJ/id/linkset")
DCAT_VERSION = URIRef(f"{DCAT}version")
PREFIXES = {
    "dcat": DCAT, "dcterms": DCTERMS, "foaf": FOAF, "lila": LILA, "ontolex": ONTOLEX, "owl": OWL, "rdfs": RDFS,
    "void": VOID, "dc": "http://purl.org/dc/elements/1.1/", "powla": POWLA,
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
    text = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    return dict(re.findall(r"^(version|date-released|doi):\s*\"?([^\s\"]+)\"?\s*$", text, re.M))


def download_url(path, version):
    return URIRef(f"{RAW_FILES}/v{version}/{path.relative_to(ROOT).as_posix()}")


def release_triples():
    fields = citation()
    dump = download_url(DUMP, fields["version"])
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
        (distribution, DCTERMS.license, CC_BY_SA),
        (distribution, DCAT.accessURL, URIRef(f"{REPOSITORY}/releases/tag/v{fields['version']}")),
        (distribution, DCAT.downloadURL, dump),
        (distribution, DCAT.mediaType, TURTLE_MEDIA_TYPE),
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
    headwords = set(LSJ_HEADWORDS.read_text(encoding="utf-8").split())
    links = new_graph()
    for lemma, label in lemmas.subject_objects(RDFS.label):
        headword = unicodedata.normalize("NFC", str(label))
        if headword in headwords and (lemma, OWL.deprecated, Literal(True)) not in lemmas:
            links.add((lemma, RDFS.seeAlso, URIRef(LOGEION + headword)))
    return links


def describe_lsj_links(links):
    version = citation()["version"]
    download = download_url(LSJ_LINKS, version)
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
        (LSJ_LINKSET, DCTERMS.license, CC_BY_SA),
        (LSJ_LINKSET, DCTERMS.source, URIRef("https://github.com/helmadik/LSJLogeion")),
        (LSJ_LINKSET, DCTERMS.isPartOf, KNOWLEDGE_BASE),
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
        (distribution, DCTERMS.license, CC_BY_SA),
        (distribution, DCAT.downloadURL, download),
        (distribution, DCAT.mediaType, TURTLE_MEDIA_TYPE),
    ]:
        description.add(triple)
    return description


def build_dump():
    data = build_lemma_data()
    check_ids(data)
    lemmas = lemma_graph(data)

    description = new_graph().parse(TTL / "lemmabank_description.ttl")
    for triple in [*release_triples(), *statistics(lemmas)]:
        description.add(triple)
    dump = new_graph()
    dump += lemmas
    dump += description
    links = lsj_links(lemmas)
    links_description = describe_lsj_links(links)
    knowledge_base_description = new_graph()
    knowledge_base_description += description
    knowledge_base_description += links_description
    for path in [TTL / "knowledge_base_description.ttl", *CORPUS_DESCRIPTIONS, *LINKSET_DESCRIPTIONS]:
        if path != LSJ_DESCRIPTION:
            knowledge_base_description.parse(path)

    outputs = {DUMP: dump, LSJ_LINKS: links, LSJ_DESCRIPTION: links_description, LEMMABANK_VOID: description,
               LIGRE_VOID: knowledge_base_description}
    for path, graph in outputs.items():
        write_turtle(graph, path)
        print(f"wrote {path.relative_to(ROOT)}: {len(graph)} triples")


def download_corpus(url):
    cached = CACHE / "-".join(url.split("/")[-4:])
    if not cached.exists():
        print(f"downloading {url}...")
        cached.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(url, timeout=600) as response:
            cached.write_bytes(response.read())
    content = cached.read_bytes()
    return (gzip.decompress(content) if cached.suffix == ".gz" else content).decode("utf-8")


def released_corpora():
    for path in CORPUS_DESCRIPTIONS:
        description = Graph().parse(path)
        corpus = description.value(predicate=RDF.type, object=POWLA.Corpus)
        urls = [str(url) for url in description.objects(None, DCAT.downloadURL)
                if re.search(r"\.ttl(\.gz)?$", str(url))]
        if corpus is None or len(urls) != 1:
            raise SystemExit(f"{path.name}: expected one powla:Corpus and one Turtle download URL, found {urls}")
        yield corpus, download_corpus(urls[0])


def write_file_per_resource(graph, directory, file_name_of, incoming=()):
    statements_by_file = defaultdict(list)
    for subject, predicate, value in graph:
        file_name = file_name_of(str(subject)) if isinstance(subject, URIRef) else None
        if file_name is not None:
            statements_by_file[file_name].append((subject, predicate, value))
    for subject, predicate, value in incoming:
        file_name = file_name_of(str(value)) if isinstance(value, URIRef) else None
        if file_name is not None:
            statements_by_file[file_name].append((subject, predicate, value))
    for file_name, statements in statements_by_file.items():
        file_graph = new_graph()
        for statement in statements:
            file_graph.add(statement)
        write_turtle(file_graph, directory / f"{file_name}.ttl")
    return len(statements_by_file)


def lemma_id(iri):
    number = iri.removeprefix(LEMMA)
    return number if number.isdigit() else None


def write_lemma_files():
    incoming = Graph()
    for path in LINKSETS:
        if path != LSJ_LINKS:
            incoming.parse(path)
    count = write_file_per_resource(Graph().parse(DUMP).parse(LSJ_LINKS), BUILD / "lemma", lemma_id, incoming)
    print(f"wrote {count} files with a lemma")


def write_corpus_files(corpus, turtle):
    prefix = f"{corpus}/"

    def text_id(iri):
        return iri.removeprefix(prefix).split("/")[0] if iri.startswith(prefix) else None

    corpus_name = re.search(r"/data/corpora/([^/]+)/", corpus).group(1)
    count = write_file_per_resource(Graph().parse(data=turtle, format="turtle"), BUILD / "corpora" / corpus_name,
                                    text_id)
    print(f"wrote {count} files with a text of {corpus_name}")


def write_rete_file(corpora):
    builder = rete.Builder()
    for path in [DUMP, LIGRE_VOID, *LINKSETS]:
        builder.add_file(path, "ttl")
    for _corpus, turtle in corpora:
        builder.add(turtle, "ttl")
    fields = citation()
    builder.card(title="LiGre Knowledge Base", version=fields["version"], license="CC-BY-SA-4.0", doi=fields["doi"],
                 description="The LiGre Lemma Bank for Ancient Greek, with the corpora and linksets linked to its "
                             "lemmas. Lemma bank, corpora and LSJ links: CC BY-SA 4.0; IGVLL-LiGre linkset: "
                             "CC BY-NC-SA 4.0; Wikidata-LiGre linkset: CC0 1.0.",
                 canonical_url=str(KNOWLEDGE_BASE), source=REPOSITORY)
    for path in sorted((ROOT / "queries").glob("*.rq")):
        builder.example(path.read_text(encoding="utf-8"), id=path.stem,
                        title=path.stem.split("_", 1)[1].replace("_", " ").capitalize())
    builder.export(RETE_FILE)
    print(f"wrote {RETE_FILE.relative_to(ROOT)}: {rete.open(str(RETE_FILE)).info()['quads']} triples, "
          f"version {fields['version']}")


def build_site():
    shutil.rmtree(BUILD, ignore_errors=True)
    BUILD.mkdir()
    shutil.copy(LIGRE_VOID, BUILD / "void.ttl")
    write_lemma_files()
    corpora = list(released_corpora())
    for corpus, turtle in corpora:
        write_corpus_files(corpus, turtle)
    write_rete_file(corpora)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build LiGre from data/.")
    parser.add_argument("target", choices=("dump", "site"),
                        help="dump: the Turtle files in ttl/, from data/; site: the files of the website in build/, "
                             "from ttl/")
    {"dump": build_dump, "site": build_site}[parser.parse_args().target]()
