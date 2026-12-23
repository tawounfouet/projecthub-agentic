import type { ReactNode } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ThemeProvider } from "next-themes";
import { Toaster } from "@/components/ui/sonner";
import { TooltipProvider } from "@/components/ui/tooltip";
import { ApiProblemError } from "@/lib/api";
import { SessionWatcher } from "@/session/session";

export function createQueryClient() {
  return new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 30_000,
        refetchOnWindowFocus: false,
        // Une erreur du client (4xx) ne disparaîtra pas en réessayant.
        retry: (count, error) =>
          !(error instanceof ApiProblemError && error.status >= 400 && error.status < 500) && count < 1,
      },
    },
  });
}

export function AppProviders({ children, queryClient }: { children: ReactNode; queryClient: QueryClient }) {
  return (
    <ThemeProvider
      attribute="class"
      defaultTheme="system"
      enableSystem
      disableTransitionOnChange
      storageKey="projecthub:theme"
    >
      <QueryClientProvider client={queryClient}>
        <SessionWatcher>
          <TooltipProvider delayDuration={300}>
            {children}
            <Toaster richColors closeButton position="bottom-right" />
          </TooltipProvider>
        </SessionWatcher>
      </QueryClientProvider>
    </ThemeProvider>
  );
}
