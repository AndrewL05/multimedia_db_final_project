import type { CompareResponse, Measure, QueryPayload, SearchResponse } from './types'

export class ApiError extends Error {
  code: string
  constructor(code: string, message: string) {
    super(message)
    this.code = code
  }
}

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  let res: Response
  try {
    res = await fetch(url, init)
  } catch (e) {
    if (e instanceof DOMException && e.name === 'AbortError') throw e
    throw new ApiError('network', 'Could not reach the search server. Check your connection and try again.')
  }
  let body: unknown = null
  try {
    body = await res.json()
  } catch {
    /* keep null */
  }
  if (!res.ok) {
    const err = (body as { error?: { code?: string; message?: string } } | null)?.error
    throw new ApiError(err?.code ?? 'server', err?.message ?? `The server answered with an error (${res.status}).`)
  }
  return body as T
}

export function search(
  query: QueryPayload,
  measure: Measure,
  offset: number,
  limit: number,
  signal?: AbortSignal,
): Promise<SearchResponse> {
  return request('/api/search', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query, measure, offset, limit }),
    signal,
  })
}

export function compare(query: QueryPayload, limit: number, signal?: AbortSignal): Promise<CompareResponse> {
  return request('/api/compare', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query, limit }),
    signal,
  })
}

export async function vocab(kind: 'label' | 'predicate', q: string, signal?: AbortSignal): Promise<string[]> {
  const data = await request<{ terms: string[] }>(`/api/vocab?kind=${kind}&q=${encodeURIComponent(q)}`, { signal })
  return data.terms
}

export function stats(): Promise<{ images?: number }> {
  return request('/api/stats')
}
