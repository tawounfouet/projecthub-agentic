import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Loader2, MailCheck } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Field, FormError } from "@/components/common/Form";
import { applyApiError } from "@/components/common/forms";
import { api, unwrap } from "@/lib/api";
import { AuthLayout, PASSWORD_HINT, TextLink } from "./AuthLayout";
import { useCaptchaField } from "./captcha";
import { displayNameField, emailField, newPasswordField } from "./schemas";

const schema = z.object({
  display_name: displayNameField,
  email: emailField,
  password: newPasswordField,
});
type Values = z.infer<typeof schema>;

/** E01 - Inscription. L'API répond toujours de la même façon, que l'adresse soit libre ou non. */
export default function Signup() {
  const [sentTo, setSentTo] = useState<string | null>(null);
  const [formError, setFormError] = useState<unknown>(null);
  const captcha = useCaptchaField();
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<Values>({
    resolver: zodResolver(schema),
    defaultValues: { display_name: "", email: "", password: "" },
  });

  const onSubmit = handleSubmit(async (values) => {
    setFormError(null);
    if (!captcha.ready()) return;
    try {
      await unwrap(api.POST("/v1/auth/signup", { body: { ...values, captcha_token: captcha.token } }));
      setSentTo(values.email);
    } catch (error) {
      if (!captcha.afterSubmit(error)) {
        setFormError(applyApiError(error, setError, ["display_name", "email", "password"]));
      }
    }
  });

  if (sentTo) {
    return (
      <AuthLayout
        title="Vérifiez votre boîte de réception"
        footer={<TextLink to="/login">Retour à la connexion</TextLink>}
      >
        <div role="status" className="flex gap-3 text-sm text-foreground">
          <MailCheck className="mt-0.5 h-5 w-5 shrink-0 text-primary" aria-hidden="true" />
          <p>
            Un e-mail vient d'être envoyé à <strong>{sentTo}</strong>. Ouvrez le lien qu'il contient pour
            confirmer votre adresse, puis connectez-vous. Le lien est valable 2 jours.
          </p>
        </div>
      </AuthLayout>
    );
  }

  return (
    <AuthLayout
      title="Créer un compte"
      description="Un compte pour vous, puis un espace pour votre équipe et vos agents."
      footer={
        <>
          Déjà un compte ? <TextLink to="/login">Se connecter</TextLink>
        </>
      }
    >
      <form onSubmit={onSubmit} noValidate className="space-y-4">
        <FormError error={formError} />
        <Field
          id="display_name"
          label="Nom"
          autoComplete="name"
          error={errors.display_name?.message}
          {...register("display_name")}
        />
        <Field
          id="email"
          label="Adresse e-mail"
          type="email"
          autoComplete="email"
          error={errors.email?.message}
          {...register("email")}
        />
        <Field
          id="password"
          label="Mot de passe"
          type="password"
          autoComplete="new-password"
          hint={PASSWORD_HINT}
          error={errors.password?.message}
          {...register("password")}
        />
        {captcha.widget}
        <Button type="submit" className="w-full" disabled={isSubmitting || captcha.pending}>
          {isSubmitting && <Loader2 className="animate-spin" aria-hidden="true" />}
          Créer mon compte
        </Button>
      </form>
    </AuthLayout>
  );
}
