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

export function useResource<T>(key: string | null, load: (signal: AbortSignal) => Promise<T>): Resource<T> {
  const [attempt, setAttempt] = useState(0);
  const [settled, setSettled] = useState<{ key: string; state: ResourceState<T> }>();
  const loadResource = useEffectEvent(load);
  const request = key === null ? null : `${attempt}:${key}`;

  useEffect(() => {
    if (request === null) return;
    const controller = new AbortController();
    void loadResource(controller.signal).then(
      (data) => {
        if (!controller.signal.aborted) setSettled({ key: request, state: { status: "ready", data } });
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
  }, [request]);

  const state: ResourceState<T> = request === null
    ? { status: "idle" }
    : settled?.key === request ? settled.state : { status: "loading" };
  return { state, retry: () => setAttempt((previous) => previous + 1) };
}
