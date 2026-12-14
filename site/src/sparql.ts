import { LIGRE } from './config';
import { query as client, type SparqlResponse } from './rete';

const LILA = 'http://lila-erc.eu/ontologies/lila/';
const HAS_GENDER = `${LILA}hasGender`;
const HAS_POS = `${LILA}hasPOS`;

function uriToLabel(uri: string, mapping: Record<string, string>): string {
  return mapping[uri] || uri.split('/').pop() || uri;
}

const GENDER_URI_TO_LABEL: Record<string, string> = {
  [`${LILA}feminine`]: 'Feminine',
  [`${LILA}masculine`]: 'Masculine',
  [`${LILA}neuter`]: 'Neuter',
};

const POS_URI_TO_LABEL: Record<string, string> = {
  [`${LILA}adjective`]: 'Adjective',
  [`${LILA}adposition`]: 'Adposition',
  [`${LILA}adverb`]: 'Adverb',
  [`${LILA}auxiliary`]: 'Auxiliary',
  [`${LILA}coordinating_conjunction`]: 'Coordinating Conjunction',
  [`${LILA}determiner`]: 'Determiner',
  [`${LILA}interjection`]: 'Interjection',
  [`${LILA}noun`]: 'Noun',
  [`${LILA}numeral`]: 'Numeral',
  [`${LILA}other`]: 'Other',
  [`${LILA}particle`]: 'Particle',
  [`${LILA}pronoun`]: 'Pronoun',
  [`${LILA}proper_noun`]: 'Proper Noun',
  [`${LILA}punctuation`]: 'Punctuation',
  [`${LILA}subordinating_conjunction`]: 'Subordinating Conjunction',
  [`${LILA}symbol`]: 'Symbol',
  [`${LILA}verb`]: 'Verb',
};

export interface FilterOption {
  value: string;
  label: string;
}

async function getFilterOptions(
  predicate: string,
  labels: Record<string, string>,
): Promise<FilterOption[]> {
  const query = `
    SELECT DISTINCT ?object ?label WHERE {
      ?subject <${predicate}> ?object .
      BIND(?object AS ?label)
    } ORDER BY ?label
  `;

  try {
    const data = await client(query);
    return data.results.bindings.map((binding) => ({
      value: binding.object.value,
      label: uriToLabel(binding.object.value, labels),
    }));
  } catch (error) {
    console.error('Failed to fetch filter options:', error);
    return [];
  }
}

export function getPosOptions(): Promise<FilterOption[]> {
  return getFilterOptions(HAS_POS, POS_URI_TO_LABEL);
}

export function getGenderOptions(): Promise<FilterOption[]> {
  return getFilterOptions(HAS_GENDER, GENDER_URI_TO_LABEL);
}

export interface SearchFilters {
  lemma?: string;
  pos?: string;
  gender?: string;
}

export interface SearchResult {
  subject: string;
  wrs: string;
  pos: string;
  lexicons: string;
}

export function hasFilters(filters: SearchFilters): boolean {
  return Object.values(filters).some((value) => value && value.trim() !== '');
}

/** The text of a SPARQL string literal: a \\ or " in the regular expression must be escaped. */
function escapeString(value: string): string {
  return value.replace(/[\\"]/g, '\\$&');
}

export function generateSparqlQuery(filters: SearchFilters): string {
  const lemmaBankIri = `${LIGRE}data/id/lemma/LemmaBank`;
  const conditions: string[] = [];

  if (filters.gender) {
    conditions.push(`?subject <${HAS_GENDER}> <${filters.gender}> .`);
  }

  if (filters.pos) {
    conditions.push(`?subject <${HAS_POS}> <${filters.pos}> .`);
  }

  if (filters.lemma) {
    conditions.push(
      `?subject <http://www.w3.org/ns/lemon/ontolex#writtenRep> ?wrp .`,
    );
    conditions.push(`FILTER regex(?wrp, "${escapeString(filters.lemma)}","i") .`);
  }

  return `
SELECT ?subject ?wrs ?pos ?lexicons where {
  {SELECT ?subject ?poslink ?pos (group_concat(distinct ?wr ; separator=" ") as ?wrs) (group_concat(distinct ?lexicon ; separator=" ") as ?lexicons) WHERE {
      ?subject <http://purl.org/dc/terms/isPartOf> <${lemmaBankIri}> .
      ${conditions.join(' ')}
      ?subject <${HAS_POS}> ?poslink .
      BIND(?poslink AS ?pos) .
      ?subject <http://www.w3.org/ns/lemon/ontolex#writtenRep> ?wr .
      optional {
          ?le <http://www.w3.org/ns/lemon/ontolex#canonicalForm> ?subject.
          ?lexicon <http://www.w3.org/ns/lemon/lime#entry> ?le .
      }
  } GROUP BY ?subject ?poslink ?pos
  }
} order by ?wrs
  `.trim();
}

// SPARQL sorts strings by code point, which puts every lemma with a breathing or an accent on its first letter
// after all the others (ἀ after ω). So the results are sorted here, by the rules of the language.
const collator = new Intl.Collator('el');

function collate(response: SparqlResponse): SparqlResponse {
  const bindings = response.results.bindings.map((binding) => ({
    ...binding,
    wrs: { ...binding.wrs, value: binding.wrs.value.split(' ').sort(collator.compare).join(' ') },
  }));
  bindings.sort((a, b) => collator.compare(a.wrs.value, b.wrs.value));
  return { ...response, results: { bindings } };
}

/** The search results, as the query returns them, in alphabetical order. */
export async function searchBindings(filters: SearchFilters): Promise<SparqlResponse> {
  return collate(await client(generateSparqlQuery(filters)));
}

export async function searchWithFilters(filters: SearchFilters): Promise<SearchResult[]> {
  const data = await searchBindings(filters);
  return data.results.bindings.map((binding) => ({
    subject: binding.subject.value,
    wrs: binding.wrs.value,
    pos: uriToLabel(binding.pos.value, POS_URI_TO_LABEL),
    lexicons: binding.lexicons.value,
  }));
}
