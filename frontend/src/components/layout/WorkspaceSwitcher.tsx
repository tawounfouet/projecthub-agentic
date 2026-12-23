import { Link } from "react-router";
import { Check, ChevronsUpDown, LayoutList } from "lucide-react";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { roleLabel } from "@/lib/roles";
import { useCurrentUser } from "@/session/session";
import { useCurrentWorkspaceSlug } from "./nav";

/** Sélecteur d'espace (écrans, section 3) : espace courant, autres espaces, liste complète. */
export function WorkspaceSwitcher({ onNavigate }: { onNavigate?: () => void }) {
  const me = useCurrentUser();
  const slug = useCurrentWorkspaceSlug();
  const current = me.workspaces.find((w) => w.slug === slug);
  return (
    <DropdownMenu>
      <DropdownMenuTrigger
        className="flex w-full items-center gap-2 rounded-lg border border-sidebar-border px-3 py-2 text-left text-sm hover:bg-sidebar-accent focus-ring"
        aria-label={current ? `Espace courant : ${current.name}. Changer d'espace` : "Choisir un espace"}
      >
        <span className="min-w-0 flex-1">
          <span className="block truncate font-semibold text-foreground">
            {current?.name ?? "Choisir un espace"}
          </span>
          {current && <span className="block text-xs text-muted-foreground">{roleLabel(current.role)}</span>}
        </span>
        <ChevronsUpDown className="h-4 w-4 shrink-0 text-muted-foreground" aria-hidden="true" />
      </DropdownMenuTrigger>
      <DropdownMenuContent align="start" className="w-64">
        <DropdownMenuLabel className="text-xs font-medium text-muted-foreground">
          Vos espaces
        </DropdownMenuLabel>
        {me.workspaces.map((ws) => (
          <DropdownMenuItem key={ws.id} asChild>
            <Link to={`/w/${ws.slug}`} onClick={onNavigate}>
              <span className="min-w-0 flex-1 truncate">{ws.name}</span>
              {ws.slug === slug && <Check aria-label="espace courant" />}
            </Link>
          </DropdownMenuItem>
        ))}
        {me.workspaces.length > 0 && <DropdownMenuSeparator />}
        <DropdownMenuItem asChild>
          <Link to="/" onClick={onNavigate}>
            <LayoutList aria-hidden="true" />
            Tous les espaces et invitations
          </Link>
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
