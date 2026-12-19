export type ApiErrorCode = "errorNetwork" | "errorDatabase" | "errorNotFound" | "errorHttp" | "errorInvalid";

export class ApiError extends Error {
  readonly code: ApiErrorCode;
  readonly status?: number;

  constructor(code: ApiErrorCode, status?: number) {
    super(code);
    this.code = code;
    this.status = status;
  }
}

export function apiClient(baseUrl = import.meta.env?.VITE_API_BASE_URL ?? "") {
  const base = baseUrl.trim().replace(/\/+$/, "");
  return async function get<T>(
    path: string,
    signal: AbortSignal,
    query?: Record<string, string | number>,
    body?: object,
  ): Promise<T> {
    const params = new URLSearchParams();
    for (const [key, value] of Object.entries(query ?? {})) params.set(key, String(value));
    let response: Response;
    try {
      response = await fetch(base + "/api/v1" + path + (params.size ? "?" + params : ""), {
        signal,
        method: body ? "POST" : "GET",
        headers: body ? { Accept: "application/json", "Content-Type": "application/json" } : { Accept: "application/json" },
        body: body ? JSON.stringify(body) : undefined,
      });
    } catch (error) {
      if (signal.aborted) throw error;
      throw new ApiError("errorNetwork");
    }
    if (!response.ok) {
      const code = response.status === 503
        ? "errorDatabase"
        : response.status === 404
          ? "errorNotFound"
          : "errorHttp";
      throw new ApiError(code, response.status);
    }
    try {
      return await response.json() as T;
    } catch (error) {
      if (signal.aborted) throw error;
      throw new ApiError("errorInvalid");
    }
  };
}
