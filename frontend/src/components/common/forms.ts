import type { FieldValues, Path, UseFormSetError } from "react-hook-form";
import { ApiProblemError } from "@/lib/api";

/**
 * Reporte une erreur de l'API sur un formulaire : chaque champ nommé dans `errors` reçoit son
 * message, à côté du champ. Renvoie l'erreur à afficher en tête du formulaire, ou `null` si tout a
 * trouvé sa place. Repris de LearnHub.
 */
export function applyApiError<T extends FieldValues>(
  error: unknown,
  setError: UseFormSetError<T>,
  fields: readonly Path<T>[],
): unknown {
  if (error instanceof ApiProblemError && error.problem.errors?.length) {
    let placedAll = true;
    for (const problem of error.problem.errors) {
      const field = fields.find((f) => f === problem.field);
      if (field) setError(field, { message: problem.message });
      else placedAll = false;
    }
    if (placedAll) return null;
  }
  return error;
}
