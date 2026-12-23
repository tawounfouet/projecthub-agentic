import type { ReactNode } from "react";
import { Link } from "react-router";
import { Logo } from "@/components/layout/Logo";
import { useDocumentTitle } from "@/hooks/use-document-title";

/** Écrans d'authentification (E01) : carte centrée, sans la barre latérale. Repris de LearnHub. */
export function AuthLayout({
  title,
  description,
  children,
  footer,
}: {
  title: string;
  description?: ReactNode;
  children: ReactNode;
  footer?: ReactNode;
}) {
  useDocumentTitle(title);
  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-background px-4 py-10">
      <Link to="/login" className="mb-8 rounded-lg focus-ring" aria-label="ProjectHub, connexion">
        <Logo />
      </Link>
      <main className="card-flat w-full max-w-md p-6 sm:p-8">
        <h1 className="text-xl font-semibold text-foreground">{title}</h1>
        {description && <div className="mt-1.5 text-sm text-muted-foreground">{description}</div>}
        <div className="mt-6">{children}</div>
      </main>
      {footer && <div className="mt-6 text-center text-sm text-muted-foreground">{footer}</div>}
    </div>
  );
}

export const PASSWORD_MIN_LENGTH = 10;
export const PASSWORD_HINT = `${PASSWORD_MIN_LENGTH} caractères minimum. Une courte phrase est plus sûre et plus facile à retenir.`;

export function TextLink({ to, children }: { to: string; children: ReactNode }) {
  return (
    <Link to={to} className="font-medium text-primary hover:underline focus-ring rounded">
      {children}
    </Link>
  );
}
