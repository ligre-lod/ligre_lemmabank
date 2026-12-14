export const LIGRE = 'https://w3id.org/ligre/';

export function siteUrl(path = ''): string {
  return new URL(path, new URL(import.meta.env.BASE_URL.replace(/\/?$/, '/'), window.location.href)).href;
}

export const RETE_URL = siteUrl('ligre.rete');

const SPARQL_ADDRESS = '/sparql/';

const isSparqlAddress = () => window.location.pathname === SPARQL_ADDRESS;

const isLocalSite = window.location.hostname === 'localhost';

export const SPARQL_PAGE = isLocalSite ? siteUrl('?sparql') : SPARQL_ADDRESS;

export function sparqlInAddress(): string | null {
  const parameters = new URLSearchParams(window.location.search);
  return parameters.get('sparql') ?? (isSparqlAddress() ? (parameters.get('query') ?? '') : null);
}

export function setSparqlInAddress(query: string): void {
  const parameters = new URLSearchParams(isSparqlAddress() ? { query } : { sparql: query });
  window.history.replaceState(null, '', `?${parameters}`);
}

export function resourceInAddress(): string | undefined {
  const iri = new URLSearchParams(window.location.search).get('iri');
  return iri?.replace(/\.html$/, '');
}
