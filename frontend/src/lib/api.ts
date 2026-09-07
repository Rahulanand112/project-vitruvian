/**
 * Typed HTTP client for the Vitruvian backend.
 *
 * In development the Vite dev server proxies `/api` to FastAPI, so the
 * default base URL is empty (same origin). Set VITE_API_BASE_URL to point
 * at a backend on another host.
 */

const BASE_URL: string = import.meta.env['VITE_API_BASE_URL'] ?? ''

/** An error carrying the HTTP status so callers can branch on it. */
export class ApiError extends Error {
  readonly status: number
  readonly detail: string

  constructor(status: number, detail: string) {
    super(`API ${status}: ${detail}`)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}

/** Thrown when the backend cannot be reached at all (server down, DNS, offline). */
export class ApiUnreachableError extends Error {
  constructor(cause: unknown) {
    super('Could not reach the Vitruvian backend.')
    this.name = 'ApiUnreachableError'
    this.cause = cause
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(`${BASE_URL}/api${path}`, {
      headers: { 'Content-Type': 'application/json' },
      ...init,
    })
  } catch (cause) {
    throw new ApiUnreachableError(cause)
  }

  if (!response.ok) {
    // FastAPI returns {"detail": ...}; fall back to the status text.
    let detail = response.statusText
    try {
      const body: unknown = await response.json()
      if (body && typeof body === 'object' && 'detail' in body) {
        detail = String((body as { detail: unknown }).detail)
      }
    } catch {
      // Response had no JSON body; keep the status text.
    }
    throw new ApiError(response.status, detail)
  }

  return (await response.json()) as T
}

export const api = {
  get: <T>(path: string): Promise<T> => request<T>(path),
  post: <T>(path: string, body: unknown): Promise<T> =>
    request<T>(path, { method: 'POST', body: JSON.stringify(body) }),
}

// ---- System ----

export interface RuntimeInfo {
  python_version: string
  platform: string
  machine: string
  processor: string
}

export interface HealthResponse {
  status: string
  service: string
  version: string
  environment: string
  runtime: RuntimeInfo
}

export const getHealth = (): Promise<HealthResponse> => api.get<HealthResponse>('/health')
