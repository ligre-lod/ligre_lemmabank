import { RETE_URL } from './config';
import type { SparqlTerm, WorkerRequest, WorkerResponse } from './rete.worker';

export type { SparqlTerm };

export interface SparqlResponse {
  head: { vars: string[] };
  results: { bindings: Record<string, SparqlTerm>[] };
}

let worker: Worker | null = null;
let nextId = 0;
const pending = new Map<
  number,
  { resolve: (response: SparqlResponse) => void; reject: (error: Error) => void }
>();

function getWorker(): Worker {
  if (!worker) {
    worker = new Worker(new URL('./rete.worker.ts', import.meta.url), { type: 'module' });
    worker.onmessage = (event: MessageEvent<WorkerResponse>) => {
      const response = event.data;
      const request = pending.get(response.id);
      if (!request) return;
      pending.delete(response.id);
      if ('error' in response) {
        request.reject(new Error(response.error));
      } else {
        request.resolve({ head: { vars: response.vars }, results: { bindings: response.bindings } });
      }
    };
    worker.onerror = (event) => {
      for (const request of pending.values()) request.reject(new Error(event.message || 'The query engine failed'));
      pending.clear();
      worker = null;
    };
  }
  return worker;
}

/**
 * Run a SPARQL query against the LiGre .rete file. Every answer is a table: an ASK query gives one column, result, and
 * a CONSTRUCT or DESCRIBE query gives the triples as subject, predicate and object.
 */
export function query(sparql: string): Promise<SparqlResponse> {
  return new Promise((resolve, reject) => {
    const id = nextId++;
    pending.set(id, { resolve, reject });
    getWorker().postMessage({ id, url: RETE_URL, query: sparql } satisfies WorkerRequest);
  });
}

function csvValue(value: string): string {
  return /[",\r\n]/.test(value) ? `"${value.replace(/"/g, '""')}"` : value;
}

/** The result as SPARQL 1.1 CSV. */
function toCsv(response: SparqlResponse): string {
  const { vars } = response.head;
  const lines = [vars.map(csvValue).join(',')];
  for (const binding of response.results.bindings) {
    lines.push(vars.map((name) => csvValue(binding[name]?.value ?? '')).join(','));
  }
  return `${lines.join('\r\n')}\r\n`;
}

export function downloadCsv(response: SparqlResponse, fileName: string): void {
  const link = document.createElement('a');
  link.href = URL.createObjectURL(new Blob([toCsv(response)], { type: 'text/csv;charset=utf-8' }));
  link.download = fileName;
  link.click();
  URL.revokeObjectURL(link.href);
}
