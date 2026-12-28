import "server-only";

// Read when a request is made, so the same build can run in any environment.
const apiUrl = () => process.env.API_URL ?? "http://127.0.0.1:8000";

export class ApiError extends Error {
  constructor(
    readonly status: number,
    path: string,
  ) {
    super(`API request to ${path} failed with status ${status}`);
    this.name = "ApiError";
  }
}

/** Fetch JSON from the FastAPI backend, acting as the given demo user. */
export async function getJson<T>(path: string, userId?: string): Promise<T> {
  const response = await fetch(`${apiUrl()}${path}`, {
    headers: userId ? { "X-User-Id": userId } : {},
  });
  if (!response.ok) {
    throw new ApiError(response.status, path);
  }
  return response.json();
}
