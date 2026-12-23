import { Suspense, useState } from "react";
import { createBrowserRouter, RouterProvider } from "react-router";
import { FullPageSpinner } from "@/session/session";
import { AppProviders, createQueryClient } from "./providers";
import { routes } from "./routes";

const router = createBrowserRouter(routes);

export default function App() {
  const [queryClient] = useState(createQueryClient);
  return (
    <AppProviders queryClient={queryClient}>
      <Suspense fallback={<FullPageSpinner />}>
        <RouterProvider router={router} />
      </Suspense>
    </AppProviders>
  );
}
