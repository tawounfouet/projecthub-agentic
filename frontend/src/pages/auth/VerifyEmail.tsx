import { useCallback } from "react";
import { useNavigate, useSearchParams } from "react-router";
import { api, unwrap } from "@/lib/api";
import { TokenLanding } from "./TokenLanding";

/** Lien de confirmation reçu après l'inscription (`/verify-email?token=...`). */
export default function VerifyEmail() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const consume = useCallback(
    async (token: string) => {
      await unwrap(api.POST("/v1/auth/verify-email", { body: { token } }));
      navigate("/login?notice=verified", { replace: true });
    },
    [navigate],
  );
  return (
    <TokenLanding
      title="Confirmation de l'adresse"
      token={params.get("token")}
      consume={consume}
      missing="Ce lien est incomplet. Ouvrez celui de l'e-mail de confirmation, ou inscrivez-vous à nouveau pour en recevoir un autre."
    />
  );
}
