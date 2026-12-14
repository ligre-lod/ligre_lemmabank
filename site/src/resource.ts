import { LIGRE, siteUrl } from './config';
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

export function resourcePageUrl(iri: string): string {
  return siteUrl(`?${new URLSearchParams({ iri })}`);
}

export function turtleUrl(iri: string): string {
  const path = iri.slice(LIGRE.length);
  const lemma = /^data\/id\/lemma\/(\d+)$/.exec(path);
  if (lemma) return siteUrl(`lemma/${lemma[1]}.ttl`);
  const text = /^data\/corpora\/([^/]+)\/id\/corpus\/([^/]+)/.exec(path);
  return siteUrl(text ? `corpora/${text[1]}/${text[2]}.ttl` : 'void.ttl');
}

export function isQueryableIri(iri: string): boolean {
  return /^[a-z][a-z0-9+.-]*:[^\s<>"{}|^`\\]*$/i.test(iri);
}

export interface Statement {
  predicate: string;
  value: SparqlTerm;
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

const LABEL_PROPERTIES = [RDFS_LABEL, 'http://purl.org/dc/terms/title', 'http://xmlns.com/foaf/0.1/name'];

async function labelsOf(iris: string[]): Promise<Record<string, string>> {
  if (iris.length === 0) return {};
  const resources = iris.map((iri) => `<${iri}>`).join(' ');
  const properties = LABEL_PROPERTIES.map((iri) => `<${iri}>`).join(' ');
  const response = await query(`SELECT ?resource ?property ?label WHERE {
  VALUES ?resource { ${resources} } VALUES ?property { ${properties} } ?resource ?property ?label
}`);
  const rank = (binding: Record<string, SparqlTerm>) =>
    LABEL_PROPERTIES.indexOf(binding.property.value) * 2 +
    (binding.label['xml:lang'] && binding.label['xml:lang'] !== 'en' ? 1 : 0);
  const best: Record<string, { label: string; rank: number }> = {};
  for (const binding of response.results.bindings) {
    const current = best[binding.resource.value];
    if (!current || rank(binding) < current.rank) {
      best[binding.resource.value] = { label: binding.label.value, rank: rank(binding) };
    }
  }
  return Object.fromEntries(Object.entries(best).map(([iri, { label }]) => [iri, label]));
}

function groupStatements(bindings: Record<string, SparqlTerm>[]): Statement[] {
  const statements = new Map<string, Statement>();
  for (const { predicate, value, nestedPredicate, nestedValue } of bindings) {
    const key = `${predicate.value} ${value.type} ${value.value}`;
    const statement = statements.get(key) ?? { predicate: predicate.value, value, nested: [] };
    statements.set(key, statement);
    if (nestedPredicate && nestedValue) {
      statement.nested.push({ predicate: nestedPredicate.value, value: nestedValue, nested: [] });
    }
  }
  return [...statements.values()];
}

export async function describe(iri: string): Promise<Resource> {
  const [outgoingResponse, incomingResponse, countResponse] = await Promise.all([
    query(`SELECT ?predicate ?value ?nestedPredicate ?nestedValue WHERE {
  <${iri}> ?predicate ?value .
  OPTIONAL { FILTER(isBlank(?value)) ?value ?nestedPredicate ?nestedValue }
} ORDER BY ?predicate ?value ?nestedPredicate ?nestedValue`),
    query(`SELECT ?subject ?predicate WHERE {
  ?subject ?predicate <${iri}>
} ORDER BY ?predicate ?subject LIMIT ${INCOMING_LIMIT}`),
    query(`SELECT (COUNT(*) AS ?count) WHERE { ?subject ?predicate <${iri}> }`),
  ]);

  const outgoing = groupStatements(outgoingResponse.results.bindings);
  const incoming = incomingResponse.results.bindings.map(({ subject, predicate }) => ({
    subject: subject.value,
    predicate: predicate.value,
  }));
  const linkedIris = new Set([
    iri,
    ...outgoing.filter(({ value }) => value.type === 'uri').map(({ value }) => value.value),
    ...incoming.map(({ subject }) => subject),
  ]);
  return {
    outgoing,
    incoming,
    incomingCount: Number(countResponse.results.bindings[0]?.count.value ?? incoming.length),
    labels: await labelsOf([...linkedIris].filter(isQueryableIri)),
  };
}
