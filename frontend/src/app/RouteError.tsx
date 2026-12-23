import { isRouteErrorResponse, useRouteError } from "react-router";
import { ErrorState } from "@/components/common/ErrorState";
import NotFound from "@/pages/NotFound";

/** Erreur imprévue pendant le rendu d'une page : jamais d'écran blanc. */
export function RouteError() {
  const error = useRouteError();
  if (isRouteErrorResponse(error) && error.status === 404) return <NotFound />;
  return (
    <div className="mx-auto max-w-lg px-4 py-16">
      <ErrorState
        error={error}
        title="Cette page a rencontré un problème"
        onRetry={() => window.location.reload()}
      />
    </div>
  );
}
