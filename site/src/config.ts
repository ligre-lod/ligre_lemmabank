/** The base of the LiGre IRIs. */
export const LIGRE = 'https://w3id.org/ligre/';

/** The URL of a file that scripts/build.py site wrote, which is served next to this page. */
export function siteFileUrl(path: string): string {
  return new URL(path, new URL(import.meta.env.BASE_URL.replace(/\/?$/, '/'), window.location.href)).href;
}

/** The whole LiGre Knowledge Base in one file, which the queries read. */
export const RETE_URL = siteFileUrl('ligre.rete');
