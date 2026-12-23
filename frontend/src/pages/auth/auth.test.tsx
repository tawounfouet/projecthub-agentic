import { afterEach, describe, expect, it, vi } from "vitest";
import { act, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { jsonResponse, problem, renderRoute } from "@/test/render";
import Login from "./Login";
import Signup from "./Signup";
import VerifyEmail from "./VerifyEmail";

const fetchMock = vi.fn<(request: Request) => Promise<Response>>();
globalThis.fetch = fetchMock as unknown as typeof fetch;
afterEach(() => fetchMock.mockReset());

const lastRequest = () => fetchMock.mock.calls.at(-1)![0];
const posts = () => fetchMock.mock.calls.map(([r]) => r).filter((r) => r.method === "POST");

// SDK factice du contrôle anti-robot (le vrai charge des cadres depuis *.frcapi.com).
const captchaListeners: Record<string, (event: { detail: { response: string } }) => void> = {};
vi.mock("@friendlycaptcha/sdk", () => ({
  FriendlyCaptchaSDK: class {
    createWidget() {
      return {
        addEventListener: (name: string, fn: (event: { detail: { response: string } }) => void) => {
          captchaListeners[name] = fn;
        },
        reset: vi.fn(),
        destroy: vi.fn(),
      };
    }
  },
}));

/** L'API : réglages du contrôle anti-robot (sans clé par défaut), puis la réponse donnée aux envois. */
function serve(post: () => Response, sitekey: string | null = null) {
  fetchMock.mockImplementation(async (request) =>
    request.method === "GET" && new URL(request.url).pathname === "/v1/auth/captcha"
      ? jsonResponse({ sitekey, endpoint: "eu" })
      : post(),
  );
}

describe("Inscription", () => {
  it("affiche les erreurs de saisie à côté des champs, sans appeler l'API", async () => {
    serve(() => jsonResponse({}, 202));
    renderRoute(<Signup />);
    await userEvent.type(screen.getByLabelText("Adresse e-mail"), "pas-une-adresse");
    await userEvent.type(screen.getByLabelText("Mot de passe"), "court");
    await userEvent.click(screen.getByRole("button", { name: "Créer mon compte" }));

    expect(await screen.findByText("Indiquez votre nom.")).toBeInTheDocument();
    expect(screen.getByLabelText("Adresse e-mail")).toHaveAccessibleDescription("Adresse e-mail invalide.");
    expect(screen.getByLabelText("Mot de passe")).toHaveAttribute("aria-invalid", "true");
    expect(posts()).toHaveLength(0);
  });

  it("place l'erreur renvoyée par l'API à côté du champ concerné", async () => {
    serve(() =>
      problem(422, "validation_failed", {
        detail: "« a@b » n'est pas une adresse e-mail valide.",
        errors: [{ field: "email", message: "« a@b » n'est pas une adresse e-mail valide." }],
      }),
    );
    renderRoute(<Signup />);
    await userEvent.type(screen.getByLabelText("Nom"), "Thomas");
    await userEvent.type(screen.getByLabelText("Adresse e-mail"), "a@b.fr");
    await userEvent.type(screen.getByLabelText("Mot de passe"), "une phrase de passe");
    await userEvent.click(screen.getByRole("button", { name: "Créer mon compte" }));

    await waitFor(() =>
      expect(screen.getByLabelText("Adresse e-mail")).toHaveAccessibleDescription(
        "« a@b » n'est pas une adresse e-mail valide.",
      ),
    );
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("annonce l'e-mail de confirmation après l'envoi", async () => {
    serve(() => jsonResponse({ status: "verification_sent", detail: "..." }, 202));
    renderRoute(<Signup />);
    await userEvent.type(screen.getByLabelText("Nom"), "Thomas Awounfouet");
    await userEvent.type(screen.getByLabelText("Adresse e-mail"), "thomas@exemple.fr");
    await userEvent.type(screen.getByLabelText("Mot de passe"), "une phrase de passe");
    await userEvent.click(screen.getByRole("button", { name: "Créer mon compte" }));

    expect(await screen.findByText("Vérifiez votre boîte de réception")).toBeInTheDocument();
    expect(await lastRequest().json()).toEqual({
      display_name: "Thomas Awounfouet",
      email: "thomas@exemple.fr",
      password: "une phrase de passe",
      captcha_token: null,
    });
  });

  it("en recette, exige le contrôle anti-robot puis envoie son jeton", async () => {
    serve(() => jsonResponse({ status: "verification_sent", detail: "..." }, 202), "cle-du-site");
    renderRoute(<Signup />);
    await userEvent.type(screen.getByLabelText("Nom"), "Thomas");
    await userEvent.type(screen.getByLabelText("Adresse e-mail"), "thomas@exemple.fr");
    await userEvent.type(screen.getByLabelText("Mot de passe"), "une phrase de passe");
    await waitFor(() => expect(captchaListeners["frc:widget.complete"]).toBeDefined());

    await userEvent.click(screen.getByRole("button", { name: "Créer mon compte" }));
    expect(await screen.findByText("Merci de valider le contrôle anti-robot.")).toBeInTheDocument();
    expect(posts()).toHaveLength(0);

    act(() => captchaListeners["frc:widget.complete"]({ detail: { response: "jeton-frc" } }));
    await userEvent.click(screen.getByRole("button", { name: "Créer mon compte" }));
    expect(await screen.findByText("Vérifiez votre boîte de réception")).toBeInTheDocument();
    expect(await posts()[0].json()).toMatchObject({ captcha_token: "jeton-frc" });
  });
});

describe("Connexion", () => {
  it("affiche le message neutre de l'API et la référence de la requête", async () => {
    fetchMock.mockResolvedValue(
      problem(401, "invalid_credentials", { detail: "Adresse e-mail ou mot de passe incorrect." }),
    );
    renderRoute(<Login />, { path: "/login" });
    await userEvent.type(screen.getByLabelText("Adresse e-mail"), "thomas@exemple.fr");
    await userEvent.type(screen.getByLabelText("Mot de passe"), "mauvais");
    await userEvent.click(screen.getByRole("button", { name: "Se connecter" }));

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Adresse e-mail ou mot de passe incorrect.");
    expect(alert).toHaveTextContent("req-123");
  });

  it("renvoie vers la page demandée après la connexion", async () => {
    fetchMock.mockResolvedValue(jsonResponse({ user: {}, csrf_token: "x" }));
    const { router } = renderRoute(<Login />, {
      path: "/login",
      url: "/login?next=%2Fw%2Fatelier",
      extra: [{ path: "/w/atelier", element: <p>Atelier</p> }],
    });
    await userEvent.type(screen.getByLabelText("Adresse e-mail"), "thomas@exemple.fr");
    await userEvent.type(screen.getByLabelText("Mot de passe"), "une phrase de passe");
    await userEvent.click(screen.getByRole("button", { name: "Se connecter" }));

    await waitFor(() => expect(router.state.location.pathname).toBe("/w/atelier"));
  });
});

describe("Confirmation de l'adresse", () => {
  it("consomme le jeton une seule fois, puis renvoie vers la connexion", async () => {
    fetchMock.mockResolvedValue(jsonResponse({ status: "verified", detail: "Adresse e-mail confirmée." }));
    const { router } = renderRoute(<VerifyEmail />, {
      path: "/verify-email",
      url: "/verify-email?token=abc",
      extra: [{ path: "/login", element: <p>Connexion</p> }],
    });

    await waitFor(() => expect(router.state.location.search).toBe("?notice=verified"));
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(await fetchMock.mock.calls[0][0].json()).toEqual({ token: "abc" });
  });

  it("affiche l'erreur d'un lien expiré", async () => {
    fetchMock.mockResolvedValue(problem(400, "invalid_token", { detail: "Ce lien n'est plus valable." }));
    renderRoute(<VerifyEmail />, { path: "/verify-email", url: "/verify-email?token=vieux" });
    expect(await screen.findByRole("alert")).toHaveTextContent("Ce lien n'est plus valable.");
  });
});
