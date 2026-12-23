import { afterEach, describe, expect, it, vi } from "vitest";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { createMemoryRouter, RouterProvider } from "react-router";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { TooltipProvider } from "@/components/ui/tooltip";
import { jsonResponse, problem } from "@/test/render";
import Workspaces from "@/pages/Workspaces";
import { RequireAuth } from "@/session/session";
import WorkspaceLayout from "./WorkspaceLayout";
import WorkspaceSettings from "./WorkspaceSettings";

type Handler = (request: Request) => Response | undefined;
const fetchMock = vi.fn<(request: Request) => Promise<Response>>();
globalThis.fetch = fetchMock as unknown as typeof fetch;
afterEach(() => fetchMock.mockReset());

/** Réponses de l'API par méthode et chemin ; une requête non prévue fait échouer le test. */
function serve(routes: Record<string, Handler | unknown>) {
  fetchMock.mockImplementation(async (request) => {
    const key = `${request.method} ${new URL(request.url).pathname}`;
    const route = routes[key];
    if (route === undefined) throw new Error(`Requête non prévue : ${key}`);
    return typeof route === "function" ? (route as Handler)(request)! : jsonResponse(route);
  });
}

const ME = {
  id: "u-thomas",
  email: "thomas@exemple.fr",
  display_name: "Thomas Awounfouet",
  locale: "fr",
  timezone: "Europe/Paris",
  email_verified: true,
  workspaces: [] as { id: string; name: string; slug: string; role: string }[],
};

function renderApp(url: string) {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  const router = createMemoryRouter(
    [
      {
        element: <RequireAuth />,
        children: [
          { path: "/", element: <Workspaces /> },
          {
            path: "/w/:ws",
            element: <WorkspaceLayout />,
            children: [
              { index: true, element: <p>Accueil de l'espace</p> },
              { path: "settings", element: <WorkspaceSettings /> },
            ],
          },
        ],
      },
    ],
    { initialEntries: [url] },
  );
  render(
    <QueryClientProvider client={queryClient}>
      <TooltipProvider>
        <RouterProvider router={router} />
      </TooltipProvider>
    </QueryClientProvider>,
  );
  return router;
}

describe("E02 - Choix ou création de l'espace", () => {
  it("sans espace, propose la création d'office, avec l'identifiant tiré du nom", async () => {
    const created = {
      id: "ws1",
      name: "WebTech Solutions",
      slug: "webtech-solutions",
      role: "owner",
      version: 1,
    };
    serve({
      "GET /v1/me": ME,
      "GET /v1/me/invitations": [],
      "POST /v1/workspaces": () => jsonResponse(created, 201),
      "GET /v1/workspaces/webtech-solutions": created,
    });
    const router = renderApp("/");

    const name = await screen.findByLabelText("Nom de l'espace");
    await userEvent.type(name, "WebTech Solutions");
    expect(screen.getByLabelText("Identifiant")).toHaveValue("webtech-solutions");
    await userEvent.click(screen.getByRole("button", { name: "Créer l'espace" }));

    await waitFor(() => expect(router.state.location.pathname).toBe("/w/webtech-solutions"));
    const post = fetchMock.mock.calls.find(([r]) => r.method === "POST")![0];
    expect(await post.json()).toEqual({ name: "WebTech Solutions", slug: "webtech-solutions" });
  });

  it("place sous le champ l'erreur d'un identifiant déjà pris", async () => {
    serve({
      "GET /v1/me": ME,
      "GET /v1/me/invitations": [],
      "POST /v1/workspaces": () =>
        problem(409, "slug_already_used", { detail: "« seqens » est déjà utilisé." }),
    });
    renderApp("/");
    await userEvent.type(await screen.findByLabelText("Nom de l'espace"), "Seqens");
    await userEvent.click(screen.getByRole("button", { name: "Créer l'espace" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("« seqens » est déjà utilisé.");
  });

  it("liste les invitations reçues et rejoint l'espace en un clic", async () => {
    const joined = { id: "ws2", name: "Atelier", slug: "atelier", role: "guest", version: 1 };
    serve({
      "GET /v1/me": ME,
      "GET /v1/me/invitations": [
        {
          id: "inv1",
          workspace_name: "Atelier",
          workspace_slug: "atelier",
          role: "guest",
          invited_by_name: "Grace",
          created_at: "2027-01-12T09:00:00Z",
          expires_at: "2027-01-19T09:00:00Z",
        },
      ],
      "POST /v1/me/invitations/inv1/accept": joined,
      "GET /v1/workspaces/atelier": joined,
    });
    const router = renderApp("/");

    expect(await screen.findByText(/Grace vous invite comme invité/)).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Rejoindre Atelier" }));
    await waitFor(() => expect(router.state.location.pathname).toBe("/w/atelier"));
  });
});

const WS = { id: "ws1", name: "WebTech Solutions", slug: "webtech", role: "owner", version: 1 };
const MEMBERS = [
  {
    user_id: "u-thomas",
    display_name: "Thomas Awounfouet",
    email: "thomas@exemple.fr",
    role: "owner",
    version: 1,
  },
  { user_id: "u-grace", display_name: "Grace", email: "grace@exemple.fr", role: "member", version: 1 },
];

describe("E03 - Paramètres de l'espace", () => {
  it("désactive, avec l'explication, le changement de rôle et le départ du dernier propriétaire", async () => {
    serve({
      "GET /v1/me": ME,
      "GET /v1/workspaces/webtech": WS,
      "GET /v1/workspaces/webtech/members": { data: MEMBERS, next_cursor: null },
    });
    renderApp("/w/webtech/settings?tab=members");

    const row = (await screen.findByText("Thomas Awounfouet")).closest("tr")!;
    expect(within(row).queryByRole("combobox")).not.toBeInTheDocument();
    expect(within(row).getByRole("button", { name: "Quitter l'espace" })).toBeDisabled();
    expect(within(row).getAllByLabelText(/Dernier propriétaire de l'espace/)).toHaveLength(2);

    const other = screen.getByText("Grace").closest("tr")!;
    expect(within(other).getByRole("combobox", { name: "Rôle de Grace" })).toBeEnabled();
    expect(within(other).getByRole("button", { name: "Retirer Grace" })).toBeEnabled();
  });

  it("un invité ne voit ni les membres ni les invitations, et sait pourquoi", async () => {
    serve({ "GET /v1/me": ME, "GET /v1/workspaces/webtech": { ...WS, role: "guest" } });
    renderApp("/w/webtech/settings?tab=members");

    expect(await screen.findByRole("tab", { name: "Général" })).toHaveAttribute("aria-selected", "true");
    expect(screen.getByRole("tab", { name: "Membres" })).toBeDisabled();
    expect(screen.getByLabelText("Réservé aux membres de l'espace.")).toBeInTheDocument();
    expect(screen.getByLabelText("Nom de l'espace")).toBeDisabled();
  });

  it("envoie une invitation avec le rôle choisi", async () => {
    let invitations: unknown[] = [];
    serve({
      "GET /v1/me": ME,
      "GET /v1/workspaces/webtech": WS,
      "GET /v1/workspaces/webtech/invitations": () => jsonResponse({ data: invitations, next_cursor: null }),
      "POST /v1/workspaces/webtech/invitations": async (request: Request) => {
        const body = await request.json();
        invitations = [
          { id: "i1", ...body, created_at: "2027-01-12T09:00:00Z", expires_at: "2027-01-19T09:00:00Z" },
        ];
        return jsonResponse(invitations[0], 201);
      },
    });
    renderApp("/w/webtech/settings?tab=invitations");

    await userEvent.type(await screen.findByLabelText("Adresse e-mail"), "grace@exemple.fr");
    await userEvent.click(screen.getByRole("button", { name: "Envoyer l'invitation" }));
    expect(await screen.findByText(/Membre · valable jusqu'au 19 janvier 2027/)).toBeInTheDocument();
  });

  it("un espace dont on n'est pas membre est introuvable", async () => {
    serve({ "GET /v1/me": ME, "GET /v1/workspaces/secret": () => problem(404, "not_found") });
    renderApp("/w/secret/settings");
    expect(await screen.findByText("Espace introuvable")).toBeInTheDocument();
  });
});
