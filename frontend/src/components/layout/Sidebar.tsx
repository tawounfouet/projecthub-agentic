import { NavLink } from "react-router";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { cn } from "@/lib/utils";
import { Logo } from "./Logo";
import { MAIN_NAV, SECONDARY_NAV, type NavItem } from "./nav";

function NavEntry({ item, onNavigate }: { item: NavItem; onNavigate?: () => void }) {
  const Icon = item.icon;
  if (item.comingWith) {
    return (
      <li>
        <Tooltip>
          <TooltipTrigger asChild>
            <span
              role="link"
              aria-disabled="true"
              tabIndex={0}
              className="flex cursor-not-allowed items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium text-sidebar-foreground/60 focus-ring"
            >
              <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
              {item.label}
              <span className="sr-only"> ({item.comingWith})</span>
            </span>
          </TooltipTrigger>
          <TooltipContent side="right">{item.comingWith}</TooltipContent>
        </Tooltip>
      </li>
    );
  }
  return (
    <li>
      <NavLink
        to={item.to}
        end
        onClick={onNavigate}
        className={({ isActive }) =>
          cn(
            "flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium text-sidebar-foreground transition-colors hover:bg-sidebar-accent hover:text-sidebar-accent-foreground focus-ring",
            isActive && "bg-sidebar-accent font-semibold text-sidebar-primary",
          )
        }
      >
        <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
        {item.label}
      </NavLink>
    </li>
  );
}

/** Contenu de navigation partagé entre la barre latérale et le tiroir mobile. */
export function SidebarContent({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <nav
      aria-label="Navigation principale"
      className="flex min-h-0 flex-1 flex-col overflow-y-auto px-3 py-3"
    >
      <ul className="space-y-1">
        {MAIN_NAV.map((item) => (
          <NavEntry key={item.to} item={item} onNavigate={onNavigate} />
        ))}
      </ul>
      <div className="flex-1" />
      <div className="my-3 h-px bg-sidebar-border" aria-hidden="true" />
      <ul className="space-y-1">
        {SECONDARY_NAV.map((item) => (
          <NavEntry key={item.to} item={item} onNavigate={onNavigate} />
        ))}
      </ul>
    </nav>
  );
}

export function Sidebar() {
  return (
    <aside
      aria-label="Barre latérale"
      className="fixed inset-y-0 left-0 z-40 hidden w-60 flex-col border-r border-sidebar-border bg-sidebar md:flex"
    >
      <div className="flex h-16 shrink-0 items-center border-b border-sidebar-border px-4">
        <NavLink to="/" className="rounded-lg focus-ring" aria-label="ProjectHub, accueil">
          <Logo />
        </NavLink>
      </div>
      <SidebarContent />
    </aside>
  );
}
