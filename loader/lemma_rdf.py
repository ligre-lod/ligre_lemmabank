"""The RDF of the lemma bank, built directly from the lemma data of load_lemmas.build_lemma_data.

This replaces the Postgres tables and the Ontop mapping: the triples are the ones the mapping minted from the tables.
"""
from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCTERMS, OWL, RDF, RDFS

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
    """The triples of the lemmas with the given ids (all lemmas by default), as the endpoint served them.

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
