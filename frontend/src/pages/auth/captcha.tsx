import { useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ApiProblemError, api, unwrap } from "@/lib/api";
import { CaptchaWidget, type CaptchaWidgetHandle } from "./CaptchaWidget";

const REQUIRED = "Merci de valider le contrôle anti-robot.";

/** Réglages du contrôle anti-robot : `sitekey` nul (dev, tests, aperçus) : pas de contrôle. */
export function useCaptchaConfig() {
  return useQuery({
    queryKey: ["auth", "captcha"],
    queryFn: () => unwrap(api.GET("/v1/auth/captcha")),
    staleTime: Infinity,
  });
}

/**
 * Contrôle anti-robot d'un formulaire public (inscription, lien magique, mot de passe oublié),
 * exigé par l'API en recette et en production. Repris de LearnHub.
 */
export function useCaptchaField() {
  const config = useCaptchaConfig();
  const [token, setToken] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const widgetRef = useRef<CaptchaWidgetHandle>(null);
  const sitekey = config.data?.sitekey ?? null;

  const widget =
    sitekey && config.data ? (
      <div>
        <CaptchaWidget
          ref={widgetRef}
          sitekey={sitekey}
          endpoint={config.data.endpoint}
          onToken={(value) => {
            setToken(value);
            if (value) setError(null);
          }}
        />
        {error && (
          <p role="alert" className="mt-1 text-sm text-destructive-strong">
            {error}
          </p>
        )}
      </div>
    ) : null;

  return {
    widget,
    token,
    /** Les réglages ne sont pas encore connus : ne pas envoyer le formulaire. */
    pending: config.isPending,
    /** Faux, avec un message sous le widget, si le contrôle est exigé et pas encore fait. */
    ready(): boolean {
      if (sitekey && !token) {
        setError(REQUIRED);
        return false;
      }
      return true;
    },
    /** Après un envoi : un jeton ne sert qu'une fois. Renvoie vrai si l'erreur concernait le contrôle. */
    afterSubmit(failure?: unknown): boolean {
      widgetRef.current?.reset();
      const message = failure instanceof ApiProblemError ? failure.fieldError("captcha_token") : undefined;
      if (message) setError(message);
      return Boolean(message);
    },
  };
}
