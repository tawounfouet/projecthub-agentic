import type { ReactNode } from "react";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";

/**
 * Action désactivée avec une info-bulle qui dit pourquoi, plutôt que masquée (écrans, principe 8).
 * Un bouton désactivé ne reçoit pas le focus : l'enveloppe le reçoit à sa place, et la raison est
 * aussi lue par les lecteurs d'écran.
 */
export function WithReason({ reason, children }: { reason?: string; children: ReactNode }) {
  if (!reason) return <>{children}</>;
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        {/* L'enveloppe doit recevoir le focus pour que l'info-bulle s'ouvre au clavier. */}
        {/* eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex */}
        <span tabIndex={0} className="inline-flex rounded-md focus-ring" aria-label={reason}>
          {children}
        </span>
      </TooltipTrigger>
      <TooltipContent className="max-w-xs">{reason}</TooltipContent>
    </Tooltip>
  );
}
