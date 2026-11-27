/**
 * Typed API client aligned with docs/API_DESIGN.md (/api/v1).
 */

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface ErrorItem {
  field: string;
  code: string;
  message: string;
}

export interface ProblemDetail {
  type: string;
  title: string;
  status: number;
  detail: string;
  errors: ErrorItem[];
  request_id: string;
}

export interface DatabaseCheck {
  status: "ok" | "error";
  latency_ms: number | null;
  detail: string | null;
}

export interface SchedulerCheck {
  status: "ok" | "error" | "unavailable";
  mode: string;
}

export interface AiProviderCheck {
  status: "ok" | "unavailable" | "error";
  provider: string;
}

export interface HealthReadyResponse {
  status: "ready" | "degraded";
  checks: {
    database: DatabaseCheck;
    scheduler: SchedulerCheck;
    ai_provider: AiProviderCheck;
  };
  timestamp: string;
}

export interface AuthSessionResponse {
  authenticated: boolean;
  actor: string | null;
  auth_mode: "cookie" | "bearer" | null;
  expires_at: string | null;
}

export class ApiError extends Error {
  public readonly status: number;
  public readonly problem?: ProblemDetail;
  public readonly isNetworkError: boolean;
  public readonly isUnauthorized: boolean;

  constructor(
    message: string,
    options: {
      status: number;
      problem?: ProblemDetail;
      isNetworkError?: boolean;
    }
  ) {
    super(message);
    this.name = "ApiError";
    this.status = options.status;
    this.problem = options.problem;
    this.isNetworkError = options.isNetworkError ?? false;
    this.isUnauthorized = options.status === 401;
  }
}

let inMemoryAuthToken: string | null = null;
let unauthorizedHandler: (() => void) | null = null;

export function setApiAuthToken(token: string | null): void {
  inMemoryAuthToken = token;
}

export function getApiAuthToken(): string | null {
  return inMemoryAuthToken;
}

export function setUnauthorizedHandler(handler: (() => void) | null): void {
  unauthorizedHandler = handler;
}

export function getApiBaseUrl(): string {
  const configured = import.meta.env.VITE_API_BASE_URL;
  if (typeof configured === "string" && configured.trim().length > 0) {
    return configured.trim().replace(/\/+$/, "");
  }
  return "/api/v1";
}

function buildUrl(path: string): string {
  const base = getApiBaseUrl();
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  return `${base}${normalizedPath}`;
}

async function tryParseJson<T>(response: Response): Promise<T | null> {
  try {
    return (await response.json()) as T;
  } catch {
    return null;
  }
}

function isProblemDetail(payload: unknown): payload is ProblemDetail {
  if (!payload || typeof payload !== "object") {
    return false;
  }
  const candidate = payload as Record<string, unknown>;
  return (
    typeof candidate.title === "string" &&
    typeof candidate.status === "number" &&
    typeof candidate.detail === "string"
  );
}

export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (!headers.has("Accept")) {
    headers.set("Accept", "application/json");
  }
  if (init.body && !(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (inMemoryAuthToken && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${inMemoryAuthToken}`);
  }

  let response: Response;
  try {
    response = await fetch(buildUrl(path), {
      ...init,
      headers,
      credentials: init.credentials ?? "include",
    });
  } catch {
    throw new ApiError("Unable to reach the CareerPilot backend service.", {
      status: 0,
      isNetworkError: true,
    });
  }

  if (response.status === 401) {
    unauthorizedHandler?.();
  }

  if (!response.ok) {
    const body = await tryParseJson<unknown>(response);
    const problem = isProblemDetail(body) ? body : undefined;
    const message =
      problem?.detail ??
      problem?.title ??
      `Request failed with status ${response.status}`;
    throw new ApiError(message, {
      status: response.status,
      problem,
    });
  }

  if (response.status === 204) {
    return undefined as T;
  }

  const data = await tryParseJson<T>(response);
  if (data === null) {
    throw new ApiError("Received an unexpected empty or non-JSON response.", {
      status: response.status,
    });
  }
  return data;
}

/**
 * Fetch /api/v1/health/ready.
 * Both 200 ("ready") and 503 ("degraded" with JSON checks) return HealthReadyResponse
 * so the header status indicator can distinguish DB degradation from offline backend.
 */
export async function fetchHealthReady(): Promise<HealthReadyResponse> {
  let response: Response;
  try {
    response = await fetch(buildUrl("/health/ready"), {
      method: "GET",
      headers: { Accept: "application/json" },
      credentials: "include",
    });
  } catch {
    throw new ApiError("Backend service is unreachable.", {
      status: 0,
      isNetworkError: true,
    });
  }

  const payload = await tryParseJson<unknown>(response);

  if (
    (response.status === 200 || response.status === 503) &&
    payload &&
    typeof payload === "object" &&
    "checks" in payload &&
    "status" in payload
  ) {
    return payload as HealthReadyResponse;
  }

  const problem = isProblemDetail(payload) ? payload : undefined;
  throw new ApiError(
    problem?.detail ?? `Health check returned status ${response.status}`,
    {
      status: response.status,
      problem,
    }
  );
}
