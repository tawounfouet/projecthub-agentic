import { z } from "zod";
import { PASSWORD_MIN_LENGTH } from "./AuthLayout";

// Contrôles côté navigateur, alignés sur ceux de l'API (identity/domain) : ils évitent un aller-retour,
// mais l'API reste juge. Ses erreurs s'affichent aussi à côté du bon champ.
export const emailField = z
  .string()
  .trim()
  .min(1, "Indiquez votre adresse e-mail.")
  .max(320, "Au plus 320 caractères.")
  .email("Adresse e-mail invalide.");

export const newPasswordField = z
  .string()
  .min(PASSWORD_MIN_LENGTH, `Au moins ${PASSWORD_MIN_LENGTH} caractères.`)
  .max(256, "Au plus 256 caractères.")
  .refine((value) => value.trim() === value, "Pas d'espace au début ni à la fin.");

export const displayNameField = z
  .string()
  .trim()
  .min(1, "Indiquez votre nom.")
  .max(120, "Au plus 120 caractères.");
