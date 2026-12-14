import { RETE_URL } from './config';
import type { SparqlTerm, WorkerRequest, WorkerResponse } from './rete.worker';

export type { SparqlTerm };

export interface SparqlResponse {
  head: { vars: string[] };
  results: { bindings: Record<string, SparqlTerm>[] };
}

let worker: Worker | null = null;
let nextRequestId = 0;
const pendingRequests = new Map<
  number,
  { resolve: (response: SparqlResponse) => void; reject: (error: Error) => void }
>();

function getWorker(): Worker {
  if (!worker) {
    worker = new Worker(new URL('./rete.worker.ts', import.meta.url), { type: 'module' });
    worker.onmessage = (event: MessageEvent<WorkerResponse>) => {
      const response = event.data;
      const request = pendingRequests.get(response.id);
      if (!request) return;
      pendingRequests.delete(response.id);
      if ('error' in response) {
        request.reject(new Error(response.error));
      } else {
        request.resolve({ head: { vars: response.vars }, results: { bindings: response.bindings } });
      }
    };
    worker.onerror = (event) => {
      for (const request of pendingRequests.values()) request.reject(new Error(event.message || 'The query engine failed'));
      pendingRequests.clear();
      worker = null;
    };
  }
  return worker;
}

export function query(sparql: string): Promise<SparqlResponse> {
  return new Promise((resolve, reject) => {
    const id = nextRequestId++;
    pendingRequests.set(id, { resolve, reject });
    getWorker().postMessage({ id, url: RETE_URL, query: sparql } satisfies WorkerRequest);
  });
}

function csvValue(value: string): string {
  return /[",\r\n]/.test(value) ? `"${value.replace(/"/g, '""')}"` : value;
}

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
