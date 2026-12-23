/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Origine de l'API si elle diffère de celle du front (par défaut : même origine, `/v1`). */
  readonly VITE_API_URL?: string;
}
