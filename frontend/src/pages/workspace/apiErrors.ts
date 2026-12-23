import { toast } from "sonner";
import { ApiProblemError, errorMessage } from "@/lib/api";

/** Erreur d'une action ponctuelle (liste de rôles, bouton de ligne) : un message, et pour un conflit de
 * version, l'explication de ce qui s'est passé (écrans, section 9). */
export function toastApiError(error: unknown) {
  if (error instanceof ApiProblemError && error.code === "version_conflict") {
    toast.error("Modifié entre-temps par quelqu'un d'autre : les données ont été rechargées, réessayez.");
    return;
  }
  toast.error(errorMessage(error), {
    description:
      error instanceof ApiProblemError && error.requestId ? `Référence : ${error.requestId}` : undefined,
  });
}
