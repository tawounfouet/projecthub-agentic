import { LayoutGrid } from "lucide-react";
import { cn } from "@/lib/utils";

export function Logo({ compact = false, className }: { compact?: boolean; className?: string }) {
  return (
    <span className={cn("flex items-center gap-2", className)}>
      <span
        className="gradient-primary flex h-8 w-8 items-center justify-center rounded-lg"
        aria-hidden="true"
      >
        <LayoutGrid className="h-5 w-5 text-white" />
      </span>
      <span className={cn("text-lg font-bold text-foreground", compact && "sr-only")}>ProjectHub</span>
    </span>
  );
}
