/** The base of the LiGre IRIs. */
export const LIGRE = 'https://w3id.org/ligre/';

/** The URL of the website itself (path '') or of a file that scripts/build.py site wrote. */
export function siteFileUrl(path: string): string {
  return new URL(path, new URL(import.meta.env.BASE_URL.replace(/\/?$/, '/'), window.location.href)).href;
}

// The homepage (ligre-lod/ligre-lod.github.io) shows the SPARQL page at its own address, /sparql/?query=<query>, by
// loading this website there. The address ?sparql=<query> of this website keeps working.
const SPARQL_ADDRESS = '/sparql/';

const isSparqlAddress = () => window.location.pathname === SPARQL_ADDRESS;

/** The query in the address if this is the SPARQL page ('' if it has none), otherwise null. */
export function sparqlInAddress(): string | null {
  const parameters = new URLSearchParams(window.location.search);
  return parameters.get('sparql') ?? (isSparqlAddress() ? (parameters.get('query') ?? '') : null);
}

/** Put a query in the address, so that the address is a link to the query. */
export function setSparqlInAddress(query: string): void {
  const parameters = new URLSearchParams(isSparqlAddress() ? { query } : { sparql: query });
  window.history.replaceState(null, '', `?${parameters}`);
}

/** The SPARQL page; pnpm dev and pnpm preview have no homepage, so there it is ?sparql. */
export const SPARQL_PAGE =
  window.location.hostname === 'localhost' ? siteFileUrl('?sparql') : SPARQL_ADDRESS;

/** The whole LiGre Knowledge Base in one file, which the queries read. */
export const RETE_URL = siteFileUrl('ligre.rete');
