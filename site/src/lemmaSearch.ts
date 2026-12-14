import { LIGRE } from './config';
import { query, type SparqlResponse } from './rete';

const LILA = 'http://lila-erc.eu/ontologies/lila/';
const HAS_GENDER = `${LILA}hasGender`;
const HAS_POS = `${LILA}hasPOS`;
const IS_PART_OF = 'http://purl.org/dc/terms/isPartOf';
const WRITTEN_REP = 'http://www.w3.org/ns/lemon/ontolex#writtenRep';
const LEMMA_BANK = `${LIGRE}data/id/lemma/LemmaBank`;

const GENDER_LABELS: Record<string, string> = {
  [`${LILA}feminine`]: 'Feminine',
  [`${LILA}masculine`]: 'Masculine',
  [`${LILA}neuter`]: 'Neuter',
};

const POS_LABELS: Record<string, string> = {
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

const greekOrder = new Intl.Collator('el');

export interface FilterOption {
  value: string;
  label: string;
}

export interface SearchFilters {
  lemma?: string;
  pos?: string;
  gender?: string;
}

export interface SearchResult {
  iri: string;
  writtenForms: string;
  pos: string;
}

function labelOf(iri: string, labels: Record<string, string>): string {
  return labels[iri] ?? (iri.split('/').pop() || iri);
}

async function getFilterOptions(property: string, labels: Record<string, string>): Promise<FilterOption[]> {
  try {
    const response = await query(`SELECT DISTINCT ?value WHERE { ?lemma <${property}> ?value } ORDER BY ?value`);
    return response.results.bindings.map(({ value }) => ({
      value: value.value,
      label: labelOf(value.value, labels),
    }));
  } catch (error) {
    console.error('Failed to fetch filter options:', error);
    return [];
  }
}

export function getPosOptions(): Promise<FilterOption[]> {
  return getFilterOptions(HAS_POS, POS_LABELS);
}

export function getGenderOptions(): Promise<FilterOption[]> {
  return getFilterOptions(HAS_GENDER, GENDER_LABELS);
}

export function hasFilters(filters: SearchFilters): boolean {
  return Object.values(filters).some((value) => value && value.trim() !== '');
}

function escapeSparqlString(value: string): string {
  return value.replace(/[\\"]/g, '\\$&');
}

export function lemmaSearchQuery(filters: SearchFilters): string {
  const conditions = [`?lemma <${IS_PART_OF}> <${LEMMA_BANK}> .`];
  if (filters.gender) conditions.push(`?lemma <${HAS_GENDER}> <${filters.gender}> .`);
  if (filters.pos) conditions.push(`?lemma <${HAS_POS}> <${filters.pos}> .`);
  if (filters.lemma) {
    conditions.push(`?lemma <${WRITTEN_REP}> ?matchingForm .`);
    conditions.push(`FILTER regex(?matchingForm, "${escapeSparqlString(filters.lemma)}", "i")`);
  }
  conditions.push(`?lemma <${HAS_POS}> ?pos .`, `?lemma <${WRITTEN_REP}> ?writtenForm .`);

  return `SELECT ?lemma ?pos (GROUP_CONCAT(DISTINCT ?writtenForm; separator=" ") AS ?writtenForms) WHERE {
  ${conditions.join('\n  ')}
}
GROUP BY ?lemma ?pos
ORDER BY ?writtenForms`;
}

function sortInGreekOrder(response: SparqlResponse): SparqlResponse {
  const bindings = response.results.bindings.map((binding) => ({
    ...binding,
    writtenForms: {
      ...binding.writtenForms,
      value: binding.writtenForms.value.split(' ').sort(greekOrder.compare).join(' '),
    },
  }));
  bindings.sort((a, b) => greekOrder.compare(a.writtenForms.value, b.writtenForms.value));
  return { ...response, results: { bindings } };
}

export async function findLemmas(filters: SearchFilters): Promise<SparqlResponse> {
  return sortInGreekOrder(await query(lemmaSearchQuery(filters)));
}

export function toSearchResults(response: SparqlResponse): SearchResult[] {
  return response.results.bindings.map(({ lemma, writtenForms, pos }) => ({
    iri: lemma.value,
    writtenForms: writtenForms.value,
    pos: labelOf(pos.value, POS_LABELS),
  }));
}
