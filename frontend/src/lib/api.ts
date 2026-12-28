import "server-only";

// Read when a request is made, so the same build can run in any environment.
export const apiUrl = () => process.env.API_URL ?? "http://127.0.0.1:8000";

export class ApiError extends Error {
  constructor(
    readonly status: number,
    path: string,
    /** The API's explanation, when it is a sentence that can be shown to the user. */
    readonly detail?: string,
  ) {
    super(`API request to ${path} failed with status ${status}`);
    this.name = "ApiError";
  }
}

/** Call the FastAPI backend, acting as the given demo user. */
async function request<T>(path: string, userId?: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (userId) headers.set("X-User-Id", userId);

  const response = await fetch(`${apiUrl()}${path}`, { ...init, headers });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const detail = typeof body?.detail === "string" ? body.detail : undefined;
    throw new ApiError(response.status, path, detail);
  }
  return response.json();
}

export const getJson = <T>(path: string, userId?: string) => request<T>(path, userId);

export const postJson = <T>(path: string, userId: string, body: object) =>
  request<T>(path, userId, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

export const postForm = <T>(path: string, userId: string, body: FormData) =>
  request<T>(path, userId, { method: "POST", body });
