import { useState, type ReactNode } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Field, FormError, FormNotice } from "@/components/common/Form";
import { applyApiError } from "@/components/common/forms";
import { AuthLayout, TextLink } from "./AuthLayout";
import { useCaptchaField } from "./captcha";
import { emailField } from "./schemas";

const schema = z.object({ email: emailField });
type Values = z.infer<typeof schema>;

/**
 * Demande d'un e-mail (lien magique, réinitialisation) : l'API répond toujours `202`, que le compte
 * existe ou non ; l'écran dit donc « si un compte correspond ».
 */
export function EmailRequest({
  title,
  description,
  submitLabel,
  send,
}: {
  title: string;
  description: ReactNode;
  submitLabel: string;
  send: (email: string, captchaToken: string | null) => Promise<unknown>;
}) {
  const [sent, setSent] = useState(false);
  const [formError, setFormError] = useState<unknown>(null);
  const captcha = useCaptchaField();
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<Values>({ resolver: zodResolver(schema), defaultValues: { email: "" } });

  const onSubmit = handleSubmit(async ({ email }) => {
    setFormError(null);
    if (!captcha.ready()) return;
    try {
      await send(email, captcha.token);
      captcha.afterSubmit();
      setSent(true);
    } catch (error) {
      if (!captcha.afterSubmit(error)) setFormError(applyApiError(error, setError, ["email"]));
    }
  });

  return (
    <AuthLayout
      title={title}
      description={description}
      footer={<TextLink to="/login">Retour à la connexion</TextLink>}
    >
      <form onSubmit={onSubmit} noValidate className="space-y-4">
        {sent && (
          <FormNotice>
            Si un compte correspond à cette adresse, un e-mail vient d'y être envoyé. Pensez à regarder dans
            les indésirables.
          </FormNotice>
        )}
        <FormError error={formError} />
        <Field
          id="email"
          label="Adresse e-mail"
          type="email"
          autoComplete="email"
          error={errors.email?.message}
          {...register("email")}
        />
        {captcha.widget}
        <Button type="submit" className="w-full" disabled={isSubmitting || captcha.pending}>
          {isSubmitting && <Loader2 className="animate-spin" aria-hidden="true" />}
          {sent ? "Renvoyer" : submitLabel}
        </Button>
      </form>
    </AuthLayout>
  );
}
