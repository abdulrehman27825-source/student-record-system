import type { ApiErrorPayload } from '../types/api';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1';

export class ApiError extends Error {
  status: number;
  code: string;
  details: unknown;

  constructor(status: number, code: string, message: string, details?: unknown) {
    super(message);
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

let refreshPromise: Promise<boolean> | null = null;
let backendUnavailable = false;

async function attemptSessionRefresh(): Promise<boolean> {
  if (!refreshPromise) {
    refreshPromise = fetch(`${API_BASE}/auth/refresh`, {
      method: 'POST',
      credentials: 'include',
    })
      .then((res) => res.ok)
      .catch(() => false)
      .finally(() => {
        refreshPromise = null;
      });
  }
  return refreshPromise;
}

function isStructuredFastApiError(payload: unknown): payload is { error: { code: string; message?: string; details?: unknown } } {
  if (!payload || typeof payload !== 'object') return false;
  const err = (payload as ApiErrorPayload).error;
  return Boolean(err && typeof err === 'object' && typeof err.code === 'string');
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
  allowRetry = true
): Promise<T> {
  if (backendUnavailable) {
    const { handleLocalFallback } = await import('./localFallback');
    return (await handleLocalFallback(path, options)) as T;
  }

  const isFormData = options.body instanceof FormData;
  const headers: Record<string, string> = {
    ...(isFormData ? {} : { 'Content-Type': 'application/json' }),
    ...((options.headers as Record<string, string>) || {}),
  };

  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers,
      credentials: 'include',
    });
  } catch {
    backendUnavailable = true;
    const { handleLocalFallback } = await import('./localFallback');
    return (await handleLocalFallback(path, options)) as T;
  }

  if (!response.ok) {
    let errCode = `HTTP_${response.status}`;
    let errMsg = response.statusText || 'Request failed';
    let errDetails: unknown = null;
    let hasStructuredApiError = false;
    try {
      const payload = await response.clone().json();
      if (isStructuredFastApiError(payload)) {
        hasStructuredApiError = true;
        errCode = payload.error.code || errCode;
        errMsg = payload.error.message || errMsg;
        errDetails = payload.error.details ?? null;
      }
    } catch {
      // ignore non-JSON error body
    }

    if (
      response.status === 401 &&
      hasStructuredApiError &&
      allowRetry &&
      !path.startsWith('/auth/login') &&
      !path.startsWith('/auth/refresh')
    ) {
      const refreshed = await attemptSessionRefresh();
      if (refreshed) {
        return apiRequest<T>(path, options, false);
      }
    }

    // If FastAPI backend is unavailable (Vite proxy 5xx, 404 HTML, or non-FastAPI 401/403 container proxy),
    // switch seamlessly to the seeded local workspace engine.
    if (!hasStructuredApiError && (response.status === 401 || response.status === 403 || response.status === 404 || response.status >= 500)) {
      backendUnavailable = true;
      const { handleLocalFallback } = await import('./localFallback');
      return (await handleLocalFallback(path, options)) as T;
    }

    throw new ApiError(response.status, errCode, errMsg, errDetails);
  }

  const contentType = response.headers.get('content-type') || '';
  if (response.status === 204) {
    return undefined as T;
  }
  if (!contentType.includes('application/json')) {
    backendUnavailable = true;
    const { handleLocalFallback } = await import('./localFallback');
    return (await handleLocalFallback(path, options)) as T;
  }
  return (await response.json()) as T;
}

export async function apiDownloadBlob(path: string): Promise<Blob> {
  if (backendUnavailable) {
    const { handleLocalBlobFallback } = await import('./localFallback');
    return handleLocalBlobFallback(path);
  }
  try {
    const response = await fetch(`${API_BASE}${path}`, {
      method: 'GET',
      credentials: 'include',
    });
    if (response.ok) {
      return response.blob();
    }
    let hasStructuredApiError = false;
    try {
      const payload = await response.clone().json();
      hasStructuredApiError = isStructuredFastApiError(payload);
    } catch {
      // ignore
    }
    if (!hasStructuredApiError && (response.status === 401 || response.status === 403 || response.status === 404 || response.status >= 500)) {
      backendUnavailable = true;
      const { handleLocalBlobFallback } = await import('./localFallback');
      return handleLocalBlobFallback(path);
    }
    throw new ApiError(response.status, `HTTP_${response.status}`, 'Download failed.');
  } catch (err) {
    if (err instanceof ApiError) throw err;
    backendUnavailable = true;
    const { handleLocalBlobFallback } = await import('./localFallback');
    return handleLocalBlobFallback(path);
  }
}
