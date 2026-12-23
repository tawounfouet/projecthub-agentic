import type { ReactElement } from "react";
import { render } from "@testing-library/react";
import { createMemoryRouter, RouterProvider, type RouteObject } from "react-router";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { TooltipProvider } from "@/components/ui/tooltip";

/** Rend un écran dans un routeur en mémoire, avec un client de requêtes neuf. */
interface RenderOptions {
  path?: string;
  url?: string;
  extra?: RouteObject[];
}

export function renderRoute(element: ReactElement, options: RenderOptions = {}) {
  const { path = "/", extra = [] } = options;
  const url = options.url ?? path;
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  const router = createMemoryRouter([{ path, element }, ...extra], { initialEntries: [url] });
  const view = render(
    <QueryClientProvider client={queryClient}>
      <TooltipProvider>
        <RouterProvider router={router} />
      </TooltipProvider>
    </QueryClientProvider>,
  );
  return { ...view, router, queryClient };
}

/** Réponse JSON, ou problem+json si `status` >= 400. */
export function jsonResponse(body: unknown, status = 200, headers: Record<string, string> = {}): Response {
  const type = status >= 400 ? "application/problem+json" : "application/json";
  return new Response(status === 204 ? null : JSON.stringify(body), {
    status,
    headers: { "Content-Type": type, ...headers },
  });
}

export function problem(status: number, code: string, extra: Record<string, unknown> = {}): Response {
  return jsonResponse({ status, code, title: "Erreur", request_id: "req-123", ...extra }, status);
}
