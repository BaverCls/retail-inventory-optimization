export class ApiError extends Error {
  readonly status?: number;

  constructor(message: string, status?: number) {
    super(message);
    this.status = status;
  }
}

export function apiClient(baseUrl = import.meta.env?.VITE_API_BASE_URL ?? "") {
  const base = baseUrl.trim().replace(/\/+$/, "");
  return async function get<T>(
    path: string,
    signal: AbortSignal,
    query?: Record<string, string | number>,
  ): Promise<T> {
    const params = new URLSearchParams();
    for (const [key, value] of Object.entries(query ?? {})) params.set(key, String(value));
    let response: Response;
    try {
      response = await fetch(base + "/api/v1" + path + (params.size ? "?" + params : ""), {
        signal,
        headers: { Accept: "application/json" },
      });
    } catch (error) {
      if (signal.aborted) throw error;
      throw new ApiError("Could not reach the backend. Check the connection and try again.");
    }
    if (!response.ok) {
      const message = response.status === 503
        ? "The backend cannot access the database right now."
        : response.status === 404
          ? "The requested record is no longer available."
          : "The backend could not load this data.";
      throw new ApiError(message, response.status);
    }
    try {
      return await response.json() as T;
    } catch (error) {
      if (signal.aborted) throw error;
      throw new ApiError("The backend returned an unreadable response.");
    }
  };
}
