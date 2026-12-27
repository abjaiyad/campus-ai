import { isHostedDemo } from "../runtime";
import type {
  CategoriesResponse,
  ChatResponse,
  HealthResponse,
} from "../types";

export class ApiError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "ApiError";
  }
}

const API_BASE = "/api/v1";

async function apiFetch<T>(
  path: string,
  options: RequestInit = {},
  timeoutMs = 10_000,
): Promise<T> {
  const controller = new AbortController();
  const externalSignal = options.signal;
  const abortFromExternal = () => controller.abort();
  externalSignal?.addEventListener("abort", abortFromExternal);
  const timeout = window.setTimeout(() => controller.abort(), timeoutMs);
  try {
    const response = await fetch(`${API_BASE}${path}`, {
      ...options,
      signal: controller.signal,
      headers: {
        "Content-Type": "application/json",
        ...options.headers,
      },
    });
    if (!response.ok) {
      throw new ApiError(
        response.status === 0
          ? (isHostedDemo ? "Campus AI could not reach the hosted server." : "Campus AI could not reach the local backend.")
          : `Campus AI request failed (${response.status}).`,
      );
    }
    return (await response.json()) as T;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new ApiError(isHostedDemo ? "The hosted server request timed out. Please retry." : "The local backend request timed out.");
    }
    throw new ApiError(
      isHostedDemo
        ? "Campus AI could not connect to the hosted server. It may be starting up; please retry in a minute."
        : "Campus AI could not connect to the local backend. Make sure the FastAPI server is running.",
    );
  } finally {
    externalSignal?.removeEventListener("abort", abortFromExternal);
    window.clearTimeout(timeout);
  }
}

export function getHealth(): Promise<HealthResponse> {
  return apiFetch<HealthResponse>("/health");
}

export function getCategories(): Promise<CategoriesResponse> {
  return apiFetch<CategoriesResponse>("/categories");
}

export function sendChat(
  message: string,
  conversationId: string,
  signal?: AbortSignal,
): Promise<ChatResponse> {
  return apiFetch<ChatResponse>(
    "/chat",
    {
      method: "POST",
      body: JSON.stringify({ message, conversation_id: conversationId }),
      signal,
    },
    15_000,
  );
}
