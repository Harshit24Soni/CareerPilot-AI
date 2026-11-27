import * as React from "react";
import { cn } from "@/lib/utils";

export interface TooltipProps {
  content: string;
  children: React.ReactNode;
  className?: string;
}

/** Accessible lightweight Calm Tech hover/focus tooltip. */
export function Tooltip({ content, children, className }: TooltipProps) {
  const tooltipId = React.useId();

  return (
    <span className={cn("group relative inline-flex items-center", className)}>
      <span aria-describedby={tooltipId} className="inline-flex items-center">
        {children}
      </span>
      <span
        id={tooltipId}
        role="tooltip"
        className="pointer-events-none absolute left-1/2 top-full z-50 mt-2 hidden w-max max-w-xs -translate-x-1/2 rounded-md border border-border bg-foreground px-2.5 py-1.5 text-xs font-normal text-background shadow-md group-hover:block group-focus-within:block"
      >
        {content}
      </span>
    </span>
  );
}
