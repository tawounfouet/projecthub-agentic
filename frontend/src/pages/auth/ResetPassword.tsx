import { useState } from "react";
import { useNavigate, useSearchParams } from "react-router";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Field, FormError } from "@/components/common/Form";
import { applyApiError } from "@/components/common/forms";
import { api, unwrap } from "@/lib/api";
import { AuthLayout, PASSWORD_HINT, TextLink } from "./AuthLayout";
import { newPasswordField } from "./schemas";

const schema = z
  .object({ password: newPasswordField, confirm: z.string() })
  .refine((v) => v.password === v.confirm, {
    path: ["confirm"],
    message: "Les deux mots de passe sont différents.",
  });
type Values = z.infer<typeof schema>;

/** Lien de réinitialisation (`/reset-password?token=...`) : nouveau mot de passe ; toutes les sessions
 * ouvertes sont fermées. */
export default function ResetPassword() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const token = params.get("token");
  const [formError, setFormError] = useState<unknown>(null);
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<Values>({ resolver: zodResolver(schema), defaultValues: { password: "", confirm: "" } });

  const onSubmit = handleSubmit(async ({ password }) => {
    setFormError(null);
    try {
      await unwrap(api.POST("/v1/auth/password-reset/confirm", { body: { token: token ?? "", password } }));
      navigate("/login?notice=password-changed", { replace: true });
    } catch (error) {
      setFormError(applyApiError(error, setError, ["password"]));
    }
  });

  return (
    <AuthLayout
      title="Nouveau mot de passe"
      description="Toutes vos sessions ouvertes seront fermées."
      footer={<TextLink to="/login">Retour à la connexion</TextLink>}
    >
      {!token ? (
        <p className="text-sm text-muted-foreground">
          Ce lien est incomplet. Ouvrez celui de l'e-mail, ou{" "}
          <TextLink to="/forgot-password">demandez-en un autre</TextLink>.
        </p>
      ) : (
        <form onSubmit={onSubmit} noValidate className="space-y-4">
          <FormError error={formError} />
          <Field
            id="password"
            label="Nouveau mot de passe"
            type="password"
            autoComplete="new-password"
            hint={PASSWORD_HINT}
            error={errors.password?.message}
            {...register("password")}
          />
          <Field
            id="confirm"
            label="Confirmation"
            type="password"
            autoComplete="new-password"
            error={errors.confirm?.message}
            {...register("confirm")}
          />
          <Button type="submit" className="w-full" disabled={isSubmitting}>
            {isSubmitting && <Loader2 className="animate-spin" aria-hidden="true" />}
            Changer le mot de passe
          </Button>
        </form>
      )}
    </AuthLayout>
  );
}
