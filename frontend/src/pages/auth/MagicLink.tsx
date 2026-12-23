import { useCallback } from "react";
import { useNavigate, useSearchParams } from "react-router";
import { useQueryClient } from "@tanstack/react-query";
import { api, unwrap } from "@/lib/api";
import { ME_KEY } from "@/session/session";
import { EmailRequest } from "./EmailRequest";
import { TokenLanding } from "./TokenLanding";

/**
 * Lien magique (E01). Sans jeton : demande d'un lien. Avec `?token=` (lien reçu par e-mail) :
 * connexion, valable 15 minutes et une seule fois.
 */
export default function MagicLink() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const token = params.get("token");
  const consume = useCallback(
    async (value: string) => {
      await unwrap(api.POST("/v1/auth/magic-link/confirm", { body: { token: value } }));
      await queryClient.invalidateQueries({ queryKey: ME_KEY });
      navigate("/", { replace: true });
    },
    [navigate, queryClient],
  );

  if (token)
    return <TokenLanding title="Connexion par lien" token={token} consume={consume} missing={null} />;
  return (
    <EmailRequest
      title="Recevoir un lien de connexion"
      description="Sans mot de passe : un lien valable 15 minutes, utilisable une seule fois, pour un compte dont l'adresse est confirmée."
      submitLabel="Envoyer le lien"
      send={(email, captcha_token) =>
        unwrap(api.POST("/v1/auth/magic-link", { body: { email, captcha_token } }))
      }
    />
  );
}
