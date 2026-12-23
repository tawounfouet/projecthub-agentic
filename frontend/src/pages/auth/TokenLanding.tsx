import { useEffect, useRef, useState, type ReactNode } from "react";
import { Loader2 } from "lucide-react";
import { FormError } from "@/components/common/Form";
import { AuthLayout, TextLink } from "./AuthLayout";

/**
 * Page d'arrivée d'un lien reçu par e-mail : consomme le jeton une seule fois (le double rendu de
 * React en développement ne doit pas l'envoyer deux fois, le second appel serait refusé).
 */
export function TokenLanding({
  title,
  token,
  consume,
  missing,
}: {
  title: string;
  token: string | null;
  consume: (token: string) => Promise<unknown>;
  missing: ReactNode;
}) {
  const [error, setError] = useState<unknown>(null);
  const started = useRef(false);

  useEffect(() => {
    if (!token || started.current) return;
    started.current = true;
    consume(token).catch(setError);
  }, [token, consume]);

  return (
    <AuthLayout title={title} footer={<TextLink to="/login">Retour à la connexion</TextLink>}>
      {!token ? (
        <p className="text-sm text-muted-foreground">{missing}</p>
      ) : error ? (
        <FormError error={error} />
      ) : (
        <p role="status" className="flex items-center gap-2 text-sm text-muted-foreground">
          <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
          Vérification du lien…
        </p>
      )}
    </AuthLayout>
  );
}
