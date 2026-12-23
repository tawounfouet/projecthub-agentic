import { Menu } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Breadcrumbs } from "@/components/common/PageHeader";
import { useCrumbs } from "./crumbs";
import { UserMenu } from "./UserMenu";

export function Topbar({ onOpenNav }: { onOpenNav: () => void }) {
  const crumbs = useCrumbs();
  return (
    <header className="sticky top-0 z-30 flex h-16 items-center gap-3 border-b border-border bg-card/95 px-3 backdrop-blur sm:px-6">
      <Button
        variant="ghost"
        size="icon"
        className="md:hidden"
        onClick={onOpenNav}
        aria-label="Ouvrir le menu de navigation"
      >
        <Menu aria-hidden="true" />
      </Button>
      <div className="min-w-0 flex-1">{crumbs.length > 0 && <Breadcrumbs items={crumbs} />}</div>
      <UserMenu />
    </header>
  );
}
