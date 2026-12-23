import { useState } from "react";
import { useNavigate, useSearchParams } from "react-router";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { useQueryClient } from "@tanstack/react-query";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Field, FormError, FormNotice } from "@/components/common/Form";
import { applyApiError } from "@/components/common/forms";
import { api, unwrap } from "@/lib/api";
import { ME_KEY, safeNext } from "@/session/session";
import { AuthLayout, TextLink } from "./AuthLayout";
import { emailField } from "./schemas";

const schema = z.object({
  email: emailField,
  password: z.string().min(1, "Indiquez votre mot de passe."),
});
type Values = z.infer<typeof schema>;

const NOTICES: Record<string, string> = {
  verified: "Adresse confirmée. Vous pouvez maintenant vous connecter.",
  "password-changed": "Mot de passe changé. Connectez-vous avec le nouveau.",
};

/** E01 - Connexion. Message neutre en cas d'échec : il ne dit pas si l'adresse existe. */
export default function Login() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [params] = useSearchParams();
  const [formError, setFormError] = useState<unknown>(null);
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<Values>({ resolver: zodResolver(schema), defaultValues: { email: "", password: "" } });

  const onSubmit = handleSubmit(async (values) => {
    setFormError(null);
    try {
      await unwrap(api.POST("/v1/auth/login", { body: values }));
      await queryClient.invalidateQueries({ queryKey: ME_KEY });
      navigate(safeNext(params.get("next")), { replace: true });
    } catch (error) {
      setFormError(applyApiError(error, setError, ["email", "password"]));
    }
  });

  const fromInvitation = safeNext(params.get("next")).startsWith("/invitations/");
  const notice =
    NOTICES[params.get("notice") ?? ""] ??
    (fromInvitation
      ? "Connectez-vous avec l'adresse invitée pour rejoindre l'espace. Pas encore de compte ? Créez-le et confirmez votre adresse : l'invitation vous attendra dans vos espaces."
      : undefined);
  return (
    <AuthLayout
      title="Connexion"
      description="Retrouvez vos espaces, vos projets et vos agents."
      footer={
        <>
          Pas encore de compte ? <TextLink to="/signup">Créer un compte</TextLink>
        </>
      }
    >
      <form onSubmit={onSubmit} noValidate className="space-y-4">
        {notice && <FormNotice>{notice}</FormNotice>}
        <FormError error={formError} />
        <Field
          id="email"
          label="Adresse e-mail"
          type="email"
          autoComplete="email"
          error={errors.email?.message}
          {...register("email")}
        />
        <div>
          <Field
            id="password"
            label="Mot de passe"
            type="password"
            autoComplete="current-password"
            error={errors.password?.message}
            {...register("password")}
          />
          <div className="mt-1.5 flex flex-wrap justify-between gap-2 text-sm">
            <TextLink to="/forgot-password">Mot de passe oublié ?</TextLink>
            <TextLink to="/magic-link">Recevoir un lien de connexion</TextLink>
          </div>
        </div>
        <Button type="submit" className="w-full" disabled={isSubmitting}>
          {isSubmitting && <Loader2 className="animate-spin" aria-hidden="true" />}
          Se connecter
        </Button>
        <p className="text-xs text-muted-foreground">
          Adresse pas encore confirmée ? Inscrivez-vous à nouveau avec la même adresse : un nouveau lien de
          confirmation vous sera envoyé.
        </p>
      </form>
    </AuthLayout>
  );
}
