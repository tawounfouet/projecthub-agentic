import { useState } from "react";
import { AlertTriangle, Check, Copy, RotateCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { ApiProblemError, errorMessage } from "@/lib/api";
import { cn } from "@/lib/utils";

/** Identifiant de la requête, copiable : c'est ce qu'il faut donner pour retrouver l'erreur dans les
 * journaux du serveur (écrans, section 9). */
export function RequestId({ id }: { id: string }) {
  const [copied, setCopied] = useState(false);
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(id);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      // Presse-papiers indisponible : l'identifiant reste lisible et sélectionnable.
    }
  };
  return (
    <span className="inline-flex max-w-full flex-wrap items-center gap-1 text-xs text-muted-foreground">
      <span className="whitespace-nowrap">Référence :</span>
      <code className="select-all break-all rounded bg-muted px-1 py-0.5 font-mono">{id}</code>
      <button
        type="button"
        onClick={() => void copy()}
        className="rounded p-1 hover:bg-accent focus-ring"
        aria-label={copied ? "Référence copiée" : "Copier la référence"}
      >
        {copied ? (
          <Check className="h-3.5 w-3.5" aria-hidden="true" />
        ) : (
          <Copy className="h-3.5 w-3.5" aria-hidden="true" />
        )}
      </button>
    </span>
  );
}

interface Props {
  error: unknown;
  onRetry?: () => void;
  title?: string;
  className?: string;
}

export function ErrorState({
  error,
  onRetry,
  title = "Impossible de charger ces données",
  className,
}: Props) {
  const requestId = error instanceof ApiProblemError ? error.requestId : undefined;
  return (
    <div
      role="alert"
      className={cn("card-flat flex flex-col items-center justify-center px-4 py-10 text-center", className)}
    >
      <div
        className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-destructive/10"
        aria-hidden="true"
      >
        <AlertTriangle className="h-6 w-6 text-destructive-strong" />
      </div>
      <h2 className="text-base font-semibold text-foreground">{title}</h2>
      <p className="mt-1 max-w-sm text-sm text-muted-foreground">{errorMessage(error)}</p>
      {requestId && (
        <div className="mt-2">
          <RequestId id={requestId} />
        </div>
      )}
      {onRetry && (
        <Button variant="outline" className="mt-4" onClick={onRetry}>
          <RotateCw aria-hidden="true" />
          Réessayer
        </Button>
      )}
    </div>
  );
}
