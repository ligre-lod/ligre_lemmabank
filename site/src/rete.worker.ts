/// <reference lib="webworker" />
// Runs SPARQL queries against the LiGre .rete file. The engine reads the file lazily with HTTP range requests,
// which needs synchronous requests, so it runs in a worker rather than on the main thread.
import { type Graph, open, Term } from 'rete-graph';

export interface SparqlTerm {
  type: 'uri' | 'literal' | 'bnode';
  value: string;
  datatype?: string;
  'xml:lang'?: string;
}

export interface WorkerRequest {
  id: number;
  url: string;
  query: string;
}

export type WorkerResponse =
  | ({ id: number } & Table)
  | { id: number; error: string };

// What the engine returns; the terms are N-Triples tokens.
type RawResult =
  | { kind: 'select'; vars: string[]; rows: Record<string, string>[] }
  | { kind: 'ask'; boolean: boolean }
  | { kind: 'construct'; triples: [string, string, string][] };

type Table = { vars: string[]; bindings: Record<string, SparqlTerm>[] };

const XSD_STRING = 'http://www.w3.org/2001/XMLSchema#string';
const RDF_LANG_STRING = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#langString';

let graph: Promise<Graph> | null = null;
let graphUrl = '';

function toSparqlTerm(token: string): SparqlTerm {
  const term = Term.parse(token);
  if (term.kind === 'iri') return { type: 'uri', value: term.value };
  if (term.kind === 'bnode') return { type: 'bnode', value: term.value };
  const literal: SparqlTerm = { type: 'literal', value: term.value };
  if (term.lang) literal['xml:lang'] = term.lang;
  else if (term.datatype && term.datatype !== XSD_STRING && term.datatype !== RDF_LANG_STRING) {
    literal.datatype = term.datatype;
  }
  return literal;
}

function toTable(result: RawResult): Table {
  if (result.kind === 'ask') {
    return { vars: ['result'], bindings: [{ result: { type: 'literal', value: String(result.boolean) } }] };
  }
  if (result.kind === 'construct') {
    return {
      vars: ['subject', 'predicate', 'object'],
      bindings: result.triples.map(([subject, predicate, object]) => ({
        subject: toSparqlTerm(subject),
        predicate: toSparqlTerm(predicate),
        object: toSparqlTerm(object),
      })),
    };
  }
  return {
    vars: result.vars,
    bindings: result.rows.map((row) =>
      Object.fromEntries(Object.entries(row).map(([name, token]) => [name, toSparqlTerm(token)])),
    ),
  };
}

function getGraph(url: string): Promise<Graph> {
  if (!graph || graphUrl !== url) {
    graphUrl = url;
    graph = open(url).catch((error) => {
      graph = null;
      throw error;
    });
  }
  return graph;
}

self.onmessage = async (event: MessageEvent<WorkerRequest>) => {
  const { id, url, query } = event.data;
  let response: WorkerResponse;
  try {
    response = { id, ...toTable((await getGraph(url)).queryRaw(query) as RawResult) };
  } catch (error) {
    response = { id, error: error instanceof Error ? error.message : String(error) };
  }
  self.postMessage(response);
};
