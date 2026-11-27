import { Link, useLocation } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Bell, Menu, User } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Tooltip } from "@/components/ui/tooltip";
import { getRouteMetadata } from "@/components/layout/nav-config";
import { fetchHealthReady, type HealthReadyResponse } from "@/lib/api-client";

export interface HeaderProps {
  onOpenMobileMenu?: () => void;
}

function getHealthBadgeProps(
  isLoading: boolean,
  isError: boolean,
  data: HealthReadyResponse | undefined
): {
  label: string;
  variant: "secondary" | "success" | "warning" | "destructive";
  tooltip: string;
} {
  if (isLoading) {
    return {
      label: "Checking API...",
      variant: "secondary",
      tooltip: "Checking /api/v1/health/ready readiness status.",
    };
  }

  if (isError || !data) {
    return {
      label: "Backend Offline",
      variant: "destructive",
      tooltip:
        "Cannot reach /api/v1/health/ready. Start local FastAPI or verify VITE_API_BASE_URL.",
    };
  }

  if (data.status === "ready") {
    const latency = data.checks.database.latency_ms;
    const latencyText =
      typeof latency === "number" ? `${latency.toFixed(1)} ms` : "ok";
    return {
      label: "API Ready",
      variant: "success",
      tooltip: `DB: ${data.checks.database.status} (${latencyText}) | Scheduler: ${data.checks.scheduler.mode} | AI: ${data.checks.ai_provider.provider}`,
    };
  }

  return {
    label: "API Degraded",
    variant: "warning",
    tooltip:
      data.checks.database.detail ??
      "Database readiness check reported a degraded state.",
  };
}

export function Header({ onOpenMobileMenu }: HeaderProps) {
  const location = useLocation();
  const routeMeta = getRouteMetadata(location.pathname);

  const healthQuery = useQuery({
    queryKey: ["health", "ready"],
    queryFn: fetchHealthReady,
    refetchInterval: 30_000,
    retry: 1,
  });

  const badge = getHealthBadgeProps(
    healthQuery.isLoading,
    healthQuery.isError,
    healthQuery.data
  );

  return (
    <header className="flex h-14 shrink-0 items-center justify-between border-b border-border bg-card px-4 lg:px-6">
      <div className="flex items-center gap-3">
        {onOpenMobileMenu ? (
          <Button
            variant="ghost"
            size="icon"
            onClick={onOpenMobileMenu}
            aria-label="Open navigation menu"
            className="lg:hidden"
          >
            <Menu className="h-4 w-4" aria-hidden="true" />
          </Button>
        ) : null}
        <h1 className="text-sm font-semibold tracking-tight text-foreground sm:text-base">
          {routeMeta?.label ?? "CareerPilot AI"}
        </h1>
      </div>

      <div className="flex items-center gap-2.5">
        <Tooltip content={badge.tooltip}>
          <Badge variant={badge.variant} data-testid="api-health-badge">
            <span
              className="h-1.5 w-1.5 rounded-full bg-current"
              aria-hidden="true"
            />
            <span>{badge.label}</span>
          </Badge>
        </Tooltip>

        <Tooltip content="Notifications inbox (wired in Phase 6)">
          <Button
            variant="ghost"
            size="icon"
            aria-label="Notifications"
            className="relative"
          >
            <Bell className="h-4 w-4" aria-hidden="true" />
          </Button>
        </Tooltip>

        <Tooltip content="Candidate Profile & Verification">
          <Link
            to="/profile"
            aria-label="Candidate Profile"
            className="inline-flex h-9 items-center gap-2 rounded-md border border-border bg-background px-2.5 text-xs font-medium text-foreground transition-colors hover:bg-accent"
          >
            <User className="h-3.5 w-3.5 text-muted-foreground" aria-hidden="true" />
            <span className="hidden sm:inline">Profile</span>
          </Link>
        </Tooltip>
      </div>
    </header>
  );
}
