import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { AppRoutes } from "@/app/Router";
import { PRIMARY_NAV_ITEMS } from "@/components/layout/nav-config";

function renderRoute(initialEntry: string) {
  vi.spyOn(globalThis, "fetch").mockResolvedValue(
    new Response(
      JSON.stringify({
        status: "ready",
        checks: {
          database: { status: "ok", latency_ms: 1.5, detail: null },
          scheduler: { status: "ok", mode: "APSCHEDULER" },
          ai_provider: { status: "unavailable", provider: "DETERMINISTIC" },
        },
        timestamp: "2026-11-27T17:15:00Z",
      }),
      { status: 200, headers: { "Content-Type": "application/json" } }
    )
  );

  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });

  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={[initialEntry]}>
        <AppRoutes />
      </MemoryRouter>
    </QueryClientProvider>
  );
}

describe("Navigation and all frontend routes", () => {
  it("renders all 11 primary navigation items from MASTER_SPEC.md §21", () => {
    renderRoute("/");
    const nav = screen.getByRole("navigation", { name: "Primary navigation" });

    expect(PRIMARY_NAV_ITEMS).toHaveLength(11);
    for (const item of PRIMARY_NAV_ITEMS) {
      expect(within(nav).getByText(item.label)).toBeInTheDocument();
    }
  });

  it.each([
    ["/", "Overview"],
    ["/discover", "Discover Jobs"],
    ["/recommended", "Recommended Jobs"],
    ["/ppo", "PPO Opportunities"],
    ["/resume-studio", "Resume Studio"],
    ["/applications", "Application Center"],
    ["/tracker", "Applications Tracker"],
    ["/companies", "Company Explorer"],
    ["/skill-gap", "Skill Gap Analysis"],
    ["/analytics", "Analytics"],
    ["/settings", "Settings"],
    ["/profile", "Candidate Profile"],
    ["/calendar", "Jan–Apr 2027 Calendar"],
  ])("renders route %s cleanly (%s)", (path, expectedTitle) => {
    renderRoute(path);
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(
      expectedTitle
    );
    expect(screen.getByTestId("page-placeholder")).toBeInTheDocument();
  });

  it("renders 404 NotFoundPage for unknown routes", () => {
    renderRoute("/non-existent-route");
    expect(screen.getByText("Page not found")).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "Return to Overview" })
    ).toHaveAttribute("href", "/");
  });
});
