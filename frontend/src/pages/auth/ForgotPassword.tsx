import { api, unwrap } from "@/lib/api";
import { EmailRequest } from "./EmailRequest";

/** E01 - Mot de passe oublié. */
export default function ForgotPassword() {
  return (
    <EmailRequest
      title="Mot de passe oublié"
      description="Indiquez votre adresse : vous recevrez un lien pour choisir un nouveau mot de passe, valable 1 heure."
      submitLabel="Envoyer le lien"
      send={(email, captcha_token) =>
        unwrap(api.POST("/v1/auth/password-reset", { body: { email, captcha_token } }))
      }
    />
  );
}
