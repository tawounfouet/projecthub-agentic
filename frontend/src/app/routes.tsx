import { lazy } from "react";
import type { RouteObject } from "react-router";
import { AppShell } from "@/components/layout/AppShell";
import type { RouteHandle } from "@/components/layout/crumbs";
import NotFound from "@/pages/NotFound";
import { GuestOnly, RequireAuth } from "@/session/session";
import { RouteError } from "./RouteError";

// Pages chargées à la demande : le bundle initial ne contient que la coquille.
const Login = lazy(() => import("@/pages/auth/Login"));
const Signup = lazy(() => import("@/pages/auth/Signup"));
const ForgotPassword = lazy(() => import("@/pages/auth/ForgotPassword"));
const MagicLink = lazy(() => import("@/pages/auth/MagicLink"));
const VerifyEmail = lazy(() => import("@/pages/auth/VerifyEmail"));
const ResetPassword = lazy(() => import("@/pages/auth/ResetPassword"));
const Home = lazy(() => import("@/pages/Home"));

const crumb = (label: string, to?: string): RouteHandle => ({ crumb: { label, to } });

export const routes: RouteObject[] = [
  {
    errorElement: <RouteError />,
    children: [
      {
        // Écrans réservés aux visiteurs : un utilisateur connecté est renvoyé vers l'application.
        element: <GuestOnly />,
        children: [
          { path: "login", element: <Login /> },
          { path: "signup", element: <Signup /> },
          { path: "forgot-password", element: <ForgotPassword /> },
        ],
      },
      // Liens reçus par e-mail : accessibles connecté ou non.
      { path: "magic-link", element: <MagicLink /> },
      { path: "verify-email", element: <VerifyEmail /> },
      { path: "reset-password", element: <ResetPassword /> },
      {
        element: <RequireAuth />,
        children: [
          {
            element: <AppShell />,
            children: [
              { index: true, element: <Home />, handle: crumb("Accueil", "/") },
              { path: "*", element: <NotFound /> },
            ],
          },
        ],
      },
    ],
  },
];
