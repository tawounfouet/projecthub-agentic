import { forwardRef, type InputHTMLAttributes, type ReactNode } from "react";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ApiProblemError } from "@/lib/api";
import { RequestId } from "./ErrorState";

interface FieldProps extends InputHTMLAttributes<HTMLInputElement> {
  id: string;
  label: string;
  error?: string;
  hint?: ReactNode;
}

/** Champ de formulaire accessible : libellé, aide et message d'erreur reliés au champ.
 * Repris de LearnHub (AuthField). */
export const Field = forwardRef<HTMLInputElement, FieldProps>(function Field(
  { id, label, error, hint, ...props },
  ref,
) {
  const describedBy = [hint ? `${id}-hint` : null, error ? `${id}-error` : null].filter(Boolean).join(" ");
  return (
    <div>
      <Label htmlFor={id}>{label}</Label>
      <Input
        id={id}
        ref={ref}
        className="mt-1.5"
        aria-invalid={Boolean(error)}
        aria-describedby={describedBy || undefined}
        {...props}
      />
      {hint && (
        <p id={`${id}-hint`} className="mt-1 text-xs text-muted-foreground">
          {hint}
        </p>
      )}
      {error && (
        <p id={`${id}-error`} className="mt-1 text-sm text-destructive-strong">
          {error}
        </p>
      )}
    </div>
  );
});

/** Message d'erreur général d'un formulaire, annoncé par les lecteurs d'écran, avec la référence
 * de la requête quand il y en a une. */
export function FormError({ error }: { error?: unknown }) {
  if (!error) return null;
  const message = error instanceof Error ? error.message : String(error);
  const requestId = error instanceof ApiProblemError ? error.requestId : undefined;
  return (
    <div role="alert" className="rounded-md bg-destructive/10 px-3 py-2 text-sm text-destructive-strong">
      <p>{message}</p>
      {requestId && <RequestId id={requestId} />}
    </div>
  );
}

/** Message d'information d'un formulaire (envoi d'e-mail, succès). */
export function FormNotice({ children }: { children: ReactNode }) {
  return (
    <p role="status" className="rounded-lg bg-accent p-3 text-sm text-foreground">
      {children}
    </p>
  );
}
