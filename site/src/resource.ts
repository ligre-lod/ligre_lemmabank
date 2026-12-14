import { LIGRE, siteFileUrl } from './config';
import { query, type SparqlTerm } from './rete';

const PREFIXES: [string, string][] = [
  ['rdf', 'http://www.w3.org/1999/02/22-rdf-syntax-ns#'],
  ['rdfs', 'http://www.w3.org/2000/01/rdf-schema#'],
  ['owl', 'http://www.w3.org/2002/07/owl#'],
  ['xsd', 'http://www.w3.org/2001/XMLSchema#'],
  ['dc', 'http://purl.org/dc/elements/1.1/'],
  ['dcterms', 'http://purl.org/dc/terms/'],
  ['dcat', 'http://www.w3.org/ns/dcat#'],
  ['void', 'http://rdfs.org/ns/void#'],
  ['foaf', 'http://xmlns.com/foaf/0.1/'],
  ['ontolex', 'http://www.w3.org/ns/lemon/ontolex#'],
  ['lime', 'http://www.w3.org/ns/lemon/lime#'],
  ['lemonEty', 'http://lari-datasets.ilc.cnr.it/lemonEty#'],
  ['lila', 'http://lila-erc.eu/ontologies/lila/'],
  ['lila_corpus', 'http://lila-erc.eu/ontologies/lila_corpora/'],
  ['powla', 'http://purl.org/powla/powla.owl#'],
];
const RDFS_LABEL = 'http://www.w3.org/2000/01/rdf-schema#label';
const RDFS_SEE_ALSO = 'http://www.w3.org/2000/01/rdf-schema#seeAlso';
const LOGEION = 'https://logeion.uchicago.edu/';
export const INCOMING_LIMIT = 100;

export function compact(iri: string): string {
  for (const [prefix, namespace] of PREFIXES) {
    if (iri.startsWith(namespace) && iri.length > namespace.length) {
      return `${prefix}:${iri.slice(namespace.length)}`;
    }
  }
  return iri;
}

/** The page of this interface that shows a resource. */
export function resourcePageUrl(iri: string): string {
  return siteFileUrl(`?${new URLSearchParams({ iri })}`);
}

/** The Turtle file that describes a LiGre resource: the same files as in the w3id.org redirects. */
export function turtleUrl(iri: string): string {
  const path = iri.slice(LIGRE.length);
  const lemma = /^data\/id\/lemma\/(\d+)$/.exec(path);
  if (lemma) return siteFileUrl(`lemma/${lemma[1]}.ttl`);
  const text = /^data\/corpora\/([^/]+)\/id\/corpus\/([^/]+)/.exec(path);
  return siteFileUrl(text ? `corpora/${text[1]}/${text[2]}.ttl` : 'void.ttl');
}

/** Whether the string can be written as <iri> in a query. */
export function isQueryableIri(iri: string): boolean {
  return /^[a-z][a-z0-9+.-]*:[^\s<>"{}|^`\\]*$/i.test(iri);
}

export interface Statement {
  predicate: string;
  value: SparqlTerm;
  /** For a blank node value, its own statements. */
  nested: Statement[];
}

export interface Resource {
  outgoing: Statement[];
  incoming: { subject: string; predicate: string }[];
  incomingCount: number;
  labels: Record<string, string>;
}

export function lsjUrl(resource: Resource): string | undefined {
  return resource.outgoing.find(
    ({ predicate, value }) => predicate === RDFS_SEE_ALSO && value.value.startsWith(LOGEION),
  )?.value.value;
}

// The properties that name a resource, in order of preference.
const LABEL_PROPERTIES = [RDFS_LABEL, 'http://purl.org/dc/terms/title', 'http://xmlns.com/foaf/0.1/name'];

async function labelsOf(iris: string[]): Promise<Record<string, string>> {
  if (iris.length === 0) return {};
  const values = iris.map((iri) => `<${iri}>`).join(' ');
  const properties = LABEL_PROPERTIES.map((iri) => `<${iri}>`).join(' ');
  const data = await query(
    `SELECT ?resource ?property ?label WHERE {
  VALUES ?resource { ${values} } VALUES ?property { ${properties} } ?resource ?property ?label
}`,
  );
  const rank = (binding: Record<string, SparqlTerm>) =>
    LABEL_PROPERTIES.indexOf(binding.property.value) * 2 +
    (binding.label['xml:lang'] && binding.label['xml:lang'] !== 'en' ? 1 : 0);
  const best: Record<string, { label: string; rank: number }> = {};
  for (const binding of data.results.bindings) {
    const current = best[binding.resource.value];
    if (!current || rank(binding) < current.rank) {
      best[binding.resource.value] = { label: binding.label.value, rank: rank(binding) };
    }
  }
  return Object.fromEntries(Object.entries(best).map(([iri, { label }]) => [iri, label]));
}

export async function describe(iri: string): Promise<Resource> {
  const [outgoingData, incomingData, countData] = await Promise.all([
    query(`SELECT ?p ?o ?np ?no WHERE {
  <${iri}> ?p ?o .
  OPTIONAL { FILTER(isBlank(?o)) ?o ?np ?no }
} ORDER BY ?p ?o ?np ?no`),
    query(`SELECT ?s ?p WHERE { ?s ?p <${iri}> } ORDER BY ?p ?s LIMIT ${INCOMING_LIMIT}`),
    query(`SELECT (COUNT(*) AS ?n) WHERE { ?s ?p <${iri}> }`),
  ]);

  const outgoing: Statement[] = [];
  const byNode = new Map<string, Statement>();
  for (const binding of outgoingData.results.bindings) {
    const { p, o, np, no } = binding;
    const key = `${p.value} ${o.type} ${o.value}`;
    let statement = byNode.get(key);
    if (!statement) {
      statement = { predicate: p.value, value: o, nested: [] };
      byNode.set(key, statement);
      outgoing.push(statement);
    }
    if (np && no) statement.nested.push({ predicate: np.value, value: no, nested: [] });
  }
  const incoming = incomingData.results.bindings.map((binding) => ({
    subject: binding.s.value,
    predicate: binding.p.value,
  }));

  const linked = new Set<string>();
  for (const statement of outgoing) {
    if (statement.value.type === 'uri') linked.add(statement.value.value);
  }
  for (const { subject } of incoming) linked.add(subject);
  linked.add(iri);
  return {
    outgoing,
    incoming,
    incomingCount: Number(countData.results.bindings[0]?.n.value ?? incoming.length),
    labels: await labelsOf([...linked].filter(isQueryableIri)),
  };
}
