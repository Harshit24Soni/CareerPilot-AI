import { useState } from "react";
import { Outlet } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, Lock } from "lucide-react";
import { Header } from "@/components/layout/Header";
import { Sidebar } from "@/components/layout/Sidebar";
import { fetchHealthReady } from "@/lib/api-client";
import { useUiStore } from "@/stores/ui-store";

export function AppShell() {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const isAuthRequired = useUiStore((s) => s.isAuthRequired);

  const healthQuery = useQuery({
    queryKey: ["health", "ready"],
    queryFn: fetchHealthReady,
    refetchInterval: 30_000,
    retry: 1,
  });

  const isDegraded =
    !healthQuery.isLoading &&
    (healthQuery.isError || healthQuery.data?.status === "degraded");

  return (
    <div className="flex min-h-screen bg-background text-foreground">
      <Sidebar
        mobileOpen={mobileMenuOpen}
        onCloseMobile={() => setMobileMenuOpen(false)}
      />

      <div className="flex min-w-0 flex-1 flex-col">
        <Header onOpenMobileMenu={() => setMobileMenuOpen(true)} />

        {isDegraded ? (
          <div
            role="status"
            data-testid="backend-degraded-banner"
            className="flex items-center gap-2.5 border-b border-amber-200 bg-amber-50 px-4 py-2 text-xs text-amber-900 lg:px-6"
          >
            <AlertTriangle className="h-4 w-4 shrink-0 text-amber-700" aria-hidden="true" />
            <span>
              {healthQuery.isError
                ? "Backend Unreachable — Start your local FastAPI server or configure VITE_API_BASE_URL to load live recruitment data."
                : `Backend Degraded — ${
                    healthQuery.data?.checks.database.detail ??
                    "Database readiness check failed."
                  }`}
            </span>
          </div>
        ) : null}

        {isAuthRequired ? (
          <div
            role="alert"
            data-testid="auth-required-banner"
            className="flex items-center gap-2.5 border-b border-red-200 bg-red-50 px-4 py-2 text-xs text-red-900 lg:px-6"
          >
            <Lock className="h-4 w-4 shrink-0 text-destructive" aria-hidden="true" />
            <span>
              Authentication required — Sign in via Settings or provide a valid session token to access protected candidate resources.
            </span>
          </div>
        ) : null}

        <main className="flex-1 p-4 lg:p-6">
          <div className="mx-auto w-full max-w-6xl">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
}
