import { useEffect, useEffectEvent, useState } from "react";
import { ApiError, type ApiErrorCode } from "../api/client";

type ResourceState<T> =
  | { status: "idle" | "loading" }
  | { status: "ready"; data: T }
  | { status: "error"; message: ApiErrorCode | "errorUnknown"; notFound: boolean };

export interface Resource<T> {
  state: ResourceState<T>;
  retry: () => void;
}

// The API serves saved historical results, so a loaded response stays valid until the page is reloaded.
// Every key must name its resource as well as its identifier.
const loaded = new Map<string, unknown>();

export function useResource<T>(key: string | null, load: (signal: AbortSignal) => Promise<T>): Resource<T> {
  const [attempt, setAttempt] = useState(0);
  const [settled, setSettled] = useState<{ key: string; state: ResourceState<T> }>();
  const loadResource = useEffectEvent(load);
  const request = key === null ? null : `${attempt}:${key}`;

  useEffect(() => {
    if (request === null || key === null || loaded.has(key)) return;
    const controller = new AbortController();
    void loadResource(controller.signal).then(
      (data) => {
        if (controller.signal.aborted) return;
        loaded.set(key, data);
        setSettled({ key: request, state: { status: "ready", data } });
      },
      (error: unknown) => {
        if (controller.signal.aborted) return;
        setSettled({
          key: request,
          state: {
            status: "error",
            message: error instanceof ApiError ? error.code : "errorUnknown",
            notFound: error instanceof ApiError && error.status === 404,
          },
        });
      },
    );
    return () => controller.abort();
  }, [request, key]);

  const state: ResourceState<T> = key === null ? { status: "idle" }
    : loaded.has(key) ? { status: "ready", data: loaded.get(key) as T }
    : settled?.key === request ? settled.state : { status: "loading" };
  return { state, retry: () => setAttempt((previous) => previous + 1) };
}
