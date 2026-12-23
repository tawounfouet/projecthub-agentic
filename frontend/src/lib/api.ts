/**
 * Client de l'API REST v1, typé à partir du contrat OpenAPI (`npm run api:generate`).
 *
 * - Les erreurs arrivent en `application/problem+json` (RFC 9457) : elles deviennent des
 *   `ApiProblemError`, qui portent le `code` stable, le message par champ et le `request_id`.
 * - Les requêtes qui modifient (POST, PUT, PATCH, DELETE) envoient le jeton CSRF, lu dans le
 *   cookie `ph_csrf` posé à la connexion.
 *
 * Repris du client de LearnHub (ADR-003), adapté au format d'erreur de ProjectHub.
 */
import createClient, { type Middleware } from "openapi-fetch";
import type { components, paths } from "@/api/schema";

export type Schemas = components["schemas"];

/** Erreur de champ : `field` est le nom du champ du corps de la requête (`email`, `password`...). */
export interface FieldProblem {
  field: string | null;
  message: string;
}

/** Corps d'erreur RFC 9457 renvoyé par l'API (interfaces, section 8). */
export interface Problem {
  code: string;
  status: number;
  title?: string;
  detail?: string;
  request_id?: string;
  errors?: FieldProblem[];
  [extra: string]: unknown;
}

export class ApiProblemError extends Error {
  constructor(readonly problem: Problem) {
    super(problem.detail ?? problem.title ?? "La requête a échoué.");
    this.name = "ApiProblemError";
  }

  get code(): string {
    return this.problem.code;
  }

  get status(): number {
    return this.problem.status;
  }

  get requestId(): string | undefined {
    return this.problem.request_id;
  }

  /** Message à afficher à côté du champ `field`, s'il y en a un. */
  fieldError(field: string): string | undefined {
    return this.problem.errors?.find((e) => e.field === field)?.message;
  }
}

// ---------- Jeton CSRF ----------

export const CSRF_COOKIE = "ph_csrf";
export const CSRF_HEADER = "X-CSRF-Token";
const SAFE_METHODS = new Set(["GET", "HEAD", "OPTIONS"]);

export function readCookie(name: string, source: string = globalThis.document?.cookie ?? ""): string | null {
  for (const part of source.split(";")) {
    const [key, ...rest] = part.trim().split("=");
    if (key === name) return decodeURIComponent(rest.join("="));
  }
  return null;
}

const csrf: Middleware = {
  onRequest({ request }) {
    const token = readCookie(CSRF_COOKIE);
    if (token && !SAFE_METHODS.has(request.method)) request.headers.set(CSRF_HEADER, token);
    return request;
  },
};

// ---------- Session expirée ----------

const unauthenticatedListeners = new Set<() => void>();

/** Appelé à chaque 401 inattendu : la session a expiré ou a été révoquée. */
export function onUnauthenticated(listener: () => void) {
  unauthenticatedListeners.add(listener);
  return () => {
    unauthenticatedListeners.delete(listener);
  };
}

/** Un 401 est normal sur ces routes : identifiants incorrects, ou visiteur pas encore connecté. */
function isExpected401(request: Request) {
  const path = new URL(request.url).pathname;
  return path.startsWith("/v1/auth/") || (request.method === "GET" && path === "/v1/me");
}

const sessionWatcher: Middleware = {
  onResponse({ request, response }) {
    if (response.status === 401 && !isExpected401(request)) {
      unauthenticatedListeners.forEach((listener) => listener());
    }
    return response;
  },
};

const API_TIMEOUT_MS = 15_000;

async function fetchWithTimeout(request: Request): Promise<Response> {
  const controller = new AbortController();
  const abortFromRequest = () => controller.abort(request.signal.reason);
  if (request.signal.aborted) abortFromRequest();
  else request.signal.addEventListener("abort", abortFromRequest, { once: true });
  const timeout = globalThis.setTimeout(
    () => controller.abort(new DOMException("API request timed out", "TimeoutError")),
    API_TIMEOUT_MS,
  );
  try {
    // Résolu à chaque appel : les tests peuvent remplacer `fetch`.
    return await globalThis.fetch(new Request(request, { signal: controller.signal }));
  } finally {
    globalThis.clearTimeout(timeout);
    request.signal.removeEventListener("abort", abortFromRequest);
  }
}

export const api = createClient<paths>({
  // Même origine que le front par défaut (relais /v1 de Vite, ou reverse proxy en production).
  baseUrl: import.meta.env.VITE_API_URL ?? globalThis.location?.origin ?? "",
  credentials: "include",
  fetch: fetchWithTimeout,
});
api.use(csrf, sessionWatcher);

// ---------- Erreurs ----------

function asProblem(error: unknown, response: Response): Problem {
  if (error && typeof error === "object" && "code" in error && "status" in error) {
    return error as Problem;
  }
  return {
    code: "internal_error",
    status: response.status,
    request_id: response.headers.get("X-Request-Id") ?? undefined,
    detail: "Le serveur est momentanément indisponible. Réessayez dans quelques instants.",
  };
}

/** Déballe une réponse openapi-fetch : renvoie les données, ou lève une `ApiProblemError`. */
export async function unwrap<T>(
  call: Promise<{ data?: T; error?: unknown; response: Response }>,
): Promise<T> {
  let result: { data?: T; error?: unknown; response: Response };
  try {
    result = await call;
  } catch (error) {
    if (error instanceof DOMException && error.name === "TimeoutError") {
      throw new ApiProblemError({
        code: "timeout",
        status: 0,
        detail: "Le serveur met trop de temps à répondre. Réessayez dans quelques instants.",
      });
    }
    throw new ApiProblemError({
      code: "network_error",
      status: 0,
      detail: "Impossible de joindre le serveur. Vérifiez votre connexion.",
    });
  }
  if (result.error !== undefined || !result.response.ok) {
    throw new ApiProblemError(asProblem(result.error, result.response));
  }
  return result.data as T;
}

/** Message lisible pour l'utilisateur, quelle que soit l'erreur reçue. */
export function errorMessage(error: unknown): string {
  if (error instanceof Error && error.message) return error.message;
  return "Une erreur inattendue s'est produite.";
}
