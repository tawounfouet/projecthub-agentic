import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiProblemError, api, onUnauthenticated, readCookie, unwrap } from "./api";
import { jsonResponse, problem } from "@/test/render";

const fetchMock = vi.fn<(request: Request) => Promise<Response>>();
globalThis.fetch = fetchMock as unknown as typeof fetch;

afterEach(() => {
  fetchMock.mockReset();
  document.cookie = "ph_csrf=; expires=Thu, 01 Jan 1970 00:00:00 GMT";
});

describe("readCookie", () => {
  it("lit un cookie par son nom", () => {
    expect(readCookie("ph_csrf", "a=1; ph_csrf=abc%3D; b=2")).toBe("abc=");
    expect(readCookie("absent", "a=1")).toBeNull();
  });
});

describe("client d'API", () => {
  it("envoie le jeton CSRF sur les requêtes qui modifient, pas sur les lectures", async () => {
    document.cookie = "ph_csrf=jeton-csrf";
    fetchMock.mockImplementation(async () => jsonResponse({}, 200));

    await api.GET("/v1/me");
    await api.POST("/v1/auth/logout");

    const [read, write] = fetchMock.mock.calls.map(([request]) => request);
    expect(read.headers.get("X-CSRF-Token")).toBeNull();
    expect(write.headers.get("X-CSRF-Token")).toBe("jeton-csrf");
    expect(write.credentials).toBe("include");
  });

  it("transforme une erreur problem+json en ApiProblemError, avec les erreurs par champ", async () => {
    fetchMock.mockResolvedValue(
      problem(422, "validation_failed", {
        detail: "Le mot de passe doit contenir au moins 10 caractères.",
        errors: [{ field: "password", message: "Le mot de passe doit contenir au moins 10 caractères." }],
      }),
    );

    const error = await unwrap(
      api.POST("/v1/auth/signup", { body: { email: "a@b.fr", display_name: "A", password: "court" } }),
    ).catch((e: unknown) => e);

    expect(error).toBeInstanceOf(ApiProblemError);
    const apiError = error as ApiProblemError;
    expect(apiError.code).toBe("validation_failed");
    expect(apiError.requestId).toBe("req-123");
    expect(apiError.fieldError("password")).toMatch(/10 caractères/);
    expect(apiError.message).toMatch(/10 caractères/);
  });

  it("donne un message clair quand le serveur est injoignable", async () => {
    fetchMock.mockRejectedValue(new TypeError("Failed to fetch"));
    const error = (await unwrap(api.GET("/v1/me")).catch((e: unknown) => e)) as ApiProblemError;
    expect(error.code).toBe("network_error");
    expect(error.message).toMatch(/Impossible de joindre le serveur/);
  });

  it("garde le request_id d'une erreur qui n'est pas du problem+json", async () => {
    fetchMock.mockResolvedValue(
      new Response("Bad Gateway", { status: 502, headers: { "X-Request-Id": "req-502" } }),
    );
    const error = (await unwrap(api.GET("/v1/me")).catch((e: unknown) => e)) as ApiProblemError;
    expect(error.status).toBe(502);
    expect(error.requestId).toBe("req-502");
  });

  it("signale une session expirée, sauf sur les routes où un 401 est attendu", async () => {
    const listener = vi.fn();
    const stop = onUnauthenticated(listener);
    fetchMock.mockImplementation(async () => problem(401, "unauthenticated"));

    await api.POST("/v1/auth/login", { body: { email: "a@b.fr", password: "x" } });
    await api.GET("/v1/me");
    expect(listener).not.toHaveBeenCalled();

    await api.GET("/v1/workspaces");
    expect(listener).toHaveBeenCalledTimes(1);
    stop();
  });
});
