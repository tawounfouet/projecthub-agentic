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
const Workspaces = lazy(() => import("@/pages/Workspaces"));
const AcceptInvitation = lazy(() => import("@/pages/AcceptInvitation"));
const WorkspaceLayout = lazy(() => import("@/pages/workspace/WorkspaceLayout"));
const WorkspaceHome = lazy(() => import("@/pages/workspace/WorkspaceHome"));
const WorkspaceSettings = lazy(() => import("@/pages/workspace/WorkspaceSettings"));

const handle = (crumb: RouteHandle["crumb"]): RouteHandle => ({ crumb });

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
            handle: handle({ label: "Espaces", to: "/" }),
            children: [
              // E02 - Choix ou création de l'espace
              { index: true, element: <Workspaces /> },
              {
                path: "invitations/accept",
                element: <AcceptInvitation />,
                handle: handle({ label: "Invitation" }),
              },
              {
                path: "w/:ws",
                element: <WorkspaceLayout />,
                handle: handle((params, ctx) => ({
                  label: ctx.workspaceName(params.ws ?? ""),
                  to: `/w/${params.ws}`,
                })),
                children: [
                  { index: true, element: <WorkspaceHome /> },
                  // E03 - Paramètres de l'espace
                  {
                    path: "settings",
                    element: <WorkspaceSettings />,
                    handle: handle({ label: "Paramètres" }),
                  },
                ],
              },
              { path: "*", element: <NotFound /> },
            ],
          },
        ],
      },
    ],
  },
];
