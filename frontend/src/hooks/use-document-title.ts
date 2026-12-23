import { useEffect } from "react";

/** Titre de l'onglet : « Page - ProjectHub ». */
export function useDocumentTitle(title: string) {
  useEffect(() => {
    document.title = title ? `${title} - ProjectHub` : "ProjectHub";
  }, [title]);
}
